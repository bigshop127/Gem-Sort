"""背景操控（adb_io.py）測試：假的 adb（不呼叫真的 adb.exe、不碰模擬器），拿 testdata 的真實盤面截圖當「模擬器畫面」，
確認 ① 引擎切到 adb 模式後擷取／點擊都走 adb ② 辨識、規劃跟前景模式一樣 ③ 點擊座標正確換算成模擬器解析度。

    python test_adb.py
"""

from __future__ import annotations

import os
import sys
import tempfile

_TMP = tempfile.mkdtemp(prefix="gemsort_adbtest_")
os.environ["GEMSORT_DATA_DIR"] = _TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import control as C  # noqa: E402


def _no_real_input(*a, **kw):
    raise RuntimeError("測試不准送出真的滑鼠／鍵盤輸入")


C._send = C.click = C.swipe = C.move_to = C.tap_key = _no_real_input

import adb_io as A  # noqa: E402
import engine as E  # noqa: E402
import vision as V  # noqa: E402

_passed = _failed = 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global _passed, _failed
    if cond:
        _passed += 1
        print(f"  PASS {name}")
    else:
        _failed += 1
        print(f"  FAIL {name}  {detail}")


class Clock:
    def __init__(self) -> None:
        self.t = 1000.0

    def now(self) -> float:
        return self.t

    def sleep(self, dt: float) -> None:
        self.t += dt


class Proc:
    def __init__(self, out=b"", rc=0):
        self.stdout, self.returncode, self.stderr = out, rc, b""


def raw(img: np.ndarray) -> bytes:
    h, w = img.shape[:2]
    px = np.concatenate([img, np.full((h, w, 1), 255, np.uint8)], axis=2)
    return np.array([w, h, 1, 0], dtype="<u4").tobytes() + px.tobytes()


def main() -> int:
    data = os.path.join(os.path.dirname(os.path.abspath(__file__)), "testdata")
    shot = Image.open(os.path.join(data, "lvl1-2_0_start.png")).convert("RGB")
    device = np.asarray(shot.resize((1280, 720), Image.BILINEAR))        # 模擬器 1280×720 的畫面
    taps = []

    def fake_run(path, *args, timeout=10.0):
        if args[-1] == "screencap":
            return Proc(raw(device))
        if "tap" in args:
            taps.append((int(args[-2]), int(args[-1])))
        return Proc()

    A.run = fake_run
    A.find_adb = lambda: "adb"
    A.try_connect = lambda path, serial: serial == "127.0.0.1:5555"

    print("[1] 設定是 adb：引擎的擷取／點擊換成 adb，範圍是虛擬的、不用框選")
    clock = Clock()
    cfg = E.Config()
    check("預設操控方式是背景 adb", cfg.control_mode == "adb")
    cfg.region = {"left": 73, "top": 44, "width": 1129, "height": 636}
    eng = E.Engine(cfg, guard=None, sleep=clock.sleep, clock=clock.now, palette=V.Palette())
    check("背景模式：擷取＝adb、範圍＝(0,0,1129,636)、使用者按著滑鼠也不影響",
          eng.background and eng.grabber is eng.adb and eng.tracker.current()[0] == (0, 0, 1129, 636) and eng._busy() is False)

    print("[2] 真實盤面經 adb 截圖：辨識、規劃、點擊都正常，點擊座標換算到模擬器解析度")
    eng.start_autoplay()
    st = None
    for _ in range(30):
        st = eng.step()
        clock.t += 0.2
        if len(taps) >= 2:
            break
    check("讀到盤面並點了來源管、目標管（兩下 adb tap）", len(taps) >= 2, f"{st.kind if st else None}: {st.message if st else ''} taps={taps}")

    # 對照：同一張畫面（縮成工作大小）用前景模式跑，點的位置換算後要一樣
    work = np.asarray(Image.fromarray(device).resize((1129, 636), Image.BILINEAR))
    clicks = []

    class G:
        backend = "fake"

        def grab(self, region):
            return work

    clock2 = Clock()
    cfg2 = E.Config()
    cfg2.control_mode = "screen"
    cfg2.region = {"left": 0, "top": 0, "width": 1129, "height": 636}
    eng2 = E.Engine(cfg2, grabber=G(), clicker=lambda x, y, hold=0.06: clicks.append((x, y)), guard=None,
                    busy=lambda: False, sleep=clock2.sleep, clock=clock2.now, palette=V.Palette())
    eng2.start_autoplay()
    for _ in range(30):
        eng2.step()
        clock2.t += 0.2
        if len(clicks) >= 2:
            break
    want = [(round(x * 1279 / 1128), round(y * 719 / 635)) for x, y in clicks[:2]]
    check("背景模式點的兩下＝前景模式點的位置（換算成 1280×720）",
          len(taps) >= 2 and all(abs(a - c) <= 1 and abs(b - d) <= 1 for (a, b), (c, d) in zip(taps[:2], want)),
          f"adb {taps[:2]} vs screen→device {want}")
    check("點擊都落在模擬器畫面內", all(0 <= x < 1280 and 0 <= y < 720 for x, y in taps))

    print("[3] 存的是雷電位址（127.0.0.2:5555）但開的是 BlueStacks（127.0.0.1:5555）也找得到")
    tried = []
    A.try_connect = lambda path, serial: tried.append(serial) or serial == "127.0.0.1:5555"
    b = A.AdbBackend("127.0.0.2:5555")
    check("自動改連 127.0.0.1:5555（12/20 實機：只掃 127.0.0.2 永遠找不到 BlueStacks）",
          b._resolve() == "127.0.0.1:5555", f"tried={tried[:6]}")
    A.try_connect = lambda path, serial: serial == "127.0.0.1:5555"

    print("[4] adb 服務被別的程式重啟（12/20 實機：開第二台 BlueStacks → 連線斷掉 → 舊版截圖失敗一次就停手）")
    A.try_connect = lambda path, serial: serial in ("127.0.0.1:5555", "127.0.0.1:5565")
    fails = {"n": 1}
    used = []

    def flaky_run(path, *args, timeout=10.0):
        if args[-1] == "screencap":
            used.append(args[1])
            if fails["n"] > 0:
                fails["n"] -= 1
                p = Proc(rc=1)
                p.stderr = b"error: device '127.0.0.1:5555' not found"
                return p
            return Proc(raw(device))
        return Proc()

    A.run = flaky_run
    b = A.AdbBackend("127.0.0.1:5565")
    b._last_good = "127.0.0.1:5555"          # 上次成功的是 5555（使用者後來才開了 5565）
    b.grab()
    check("截圖失敗一次 → 自動重連再截，成功", True)
    check("重連時先試上次成功的那台", used and used[-1] == "127.0.0.1:5555", str(used))

    # 點擊：只有「連線斷了」才重送（指令根本沒送到）；其他錯誤不重送，避免點兩下
    A.time.sleep, orig_sleep = (lambda s: None), A.time.sleep
    taps_sent = []

    def tap_run(err):
        st = {"n": 1}

        def run(path, *args, timeout=10.0):
            if "tap" in args:
                taps_sent.append(args)
                if st["n"] > 0:
                    st["n"] -= 1
                    p = Proc(rc=1)
                    p.stderr = err
                    return p
            return flaky_run(path, *args, timeout=timeout)
        return run

    b._run = tap_run(b"error: closed")
    b.click(100, 100)
    check("點擊遇到「連線斷了」→ 重連後重送一次", len(taps_sent) == 2, str(taps_sent))
    taps_sent.clear()
    b._run = tap_run(b"some other failure")
    try:
        b.click(100, 100)
        ok = False
    except A.AdbError:
        ok = True
    check("其他錯誤 → 不重送", ok and len(taps_sent) == 1, str(taps_sent))
    A.time.sleep = orig_sleep

    # 引擎：自動操控中短暫抓不到 → 等著；一直抓不到 → problem_timeout 後才停手
    class FlakyGrab:
        backend = "fake"

        def __init__(self):
            self.fail = True

        def grab(self, region):
            if self.fail:
                raise A.AdbError("screencap 失敗")
            return np.asarray(Image.fromarray(device).resize((1129, 636), Image.BILINEAR))

    clock3 = Clock()
    cfg3 = E.Config()
    cfg3.control_mode = "screen"
    cfg3.region = {"left": 0, "top": 0, "width": 1129, "height": 636}
    g = FlakyGrab()
    eng3 = E.Engine(cfg3, grabber=g, clicker=lambda x, y, hold=0.06: None, guard=None,
                    busy=lambda: False, sleep=clock3.sleep, clock=clock3.now, palette=V.Palette())
    eng3.start_autoplay()
    st = eng3.step()
    clock3.t += 5
    st2 = eng3.step()
    check("抓不到 5 秒內 → 等著、自動操控沒關", st.kind == "waiting" and st2.kind == "waiting" and eng3.autoplay, f"{st.kind}/{st2.kind}")
    g.fail = False
    eng3.step()
    check("恢復後繼續跑", eng3.autoplay)
    g.fail = True
    eng3.step()
    clock3.t += cfg3.problem_timeout + 1
    st3 = eng3.step()
    check("一直抓不到超過 problem_timeout → 停手並說明", st3.kind == "error" and not eng3.autoplay, f"{st3.kind}: {st3.message}")
    A.run = fake_run
    A.try_connect = lambda path, serial: serial == "127.0.0.1:5555"

    print("[5] 切回前景")
    cfg.control_mode = "screen"
    eng.apply_backend()
    check("切回 screen → 螢幕擷取＋滑鼠", not eng.background and isinstance(eng.tracker, E.RegionTracker))

    print(f"\n{_passed} 項通過，{_failed} 項失敗")
    return 0 if _failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
