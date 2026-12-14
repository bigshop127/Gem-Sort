"""一鍵開啟 ADB（bluestacks.py）測試：只用暫存的假設定檔，絕不會真的關掉／打開 BlueStacks。

    python test_bluestacks.py
"""

from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import bluestacks  # noqa: E402


class _NoSubprocess:
    """保險：測試中絕對不能真的執行 taskkill／開模擬器。"""
    TimeoutExpired = Exception

    def run(self, *a, **k):
        raise RuntimeError(f"測試不准執行外部程式：{a}")

    Popen = run


bluestacks.subprocess = _NoSubprocess()

_passed = 0
_failed = 0


def check(name: str, ok: bool, detail: str = "") -> None:
    global _passed, _failed
    if ok:
        _passed += 1
        print(f"  ✓ {name}")
    else:
        _failed += 1
        print(f"  ✗ {name} {detail}")


SAMPLE = ('bst.enable_adb_access="0"\r\nbst.enable_adb_remote_access="0"\r\n'
          'bst.instance.Pie64.adb_port="5555"\r\nbst.instance.Pie64.display_name="1"\r\n'
          'bst.instance.Pie64.status.adb_port="5555"\r\n'
          'bst.instance.Pie64_1.adb_port="5565"\r\nbst.instance.Pie64_1.display_name="2"\r\n'
          'bst.instance.Pie64_1.custom_name="中文名字"\r\n')


def conf(text: str) -> str:
    p = os.path.join(tempfile.mkdtemp(prefix="gemsort_bstest_"), "bluestacks.conf")
    with open(p, "wb") as f:
        f.write(text.encode("utf-8"))
    return p


def main() -> int:
    print("[1] 讀設定檔")
    p = conf(SAMPLE)
    got = [(i.key, i.name, i.port) for i in bluestacks.instances(p)]
    check("列出多開與 ADB 埠", got == [("Pie64", "1", 5555), ("Pie64_1", "2", 5565)], str(got))
    check("ADB 關著", bluestacks.adb_enabled(p) is False)
    check("沒有設定檔＝None", bluestacks.adb_enabled(os.path.join(tempfile.mkdtemp(), "nope.conf")) is None)

    print("[2] 改設定檔只動那一行")
    backup = bluestacks.write_adb_enabled(p, now=0)
    with open(p, "rb") as f:
        new = f.read()
    with open(backup, "rb") as f:
        old = f.read()
    check("改完是開的", bluestacks.adb_enabled(p) is True)
    check("備份是原檔", old == SAMPLE.encode("utf-8"))
    check("其他行（含中文、CRLF）原封不動",
          new == old.replace(b'bst.enable_adb_access="0"', b'bst.enable_adb_access="1"'))

    print("[3] 一鍵流程")
    p = conf(SAMPLE)
    calls = []
    orig = (bluestacks.running, bluestacks.close_bluestacks, bluestacks.launch)
    try:
        bluestacks.running = lambda *a, **k: True
        bluestacks.close_bluestacks = lambda *a, **k: calls.append("close") or True
        bluestacks.launch = lambda key: calls.append(("launch", key)) or True
        ok = bluestacks.enable_adb("Pie64", log=lambda m: None, path=p)
        check("先關 → 改 → 重開原本那台", ok and calls == ["close", ("launch", "Pie64")], str(calls))
        p2 = conf(SAMPLE)
        bluestacks.close_bluestacks = lambda *a, **k: False
        check("關不掉就不改設定", not bluestacks.enable_adb("Pie64", log=lambda m: None, path=p2)
              and bluestacks.adb_enabled(p2) is False)
    finally:
        bluestacks.running, bluestacks.close_bluestacks, bluestacks.launch = orig

    print(f"\n{_passed} 項通過，{_failed} 項失敗")
    return 0 if _failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
