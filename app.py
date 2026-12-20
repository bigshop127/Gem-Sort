"""寶石排序輔助器 —— 主程式。

跟水果2048／永夜迷城輔助器同一種用法：一個永遠置頂的小面板，停靠在螢幕右邊，模擬器留在左邊。

    python app.py

流程：
  ① 框選畫面範圍  在桌面上拖曳，框出模擬器裡的遊戲畫面（整個盤面在裡面就好，多包一點邊不影響）。
                   之後所有辨識與點擊都只發生在這個範圍裡，範圍外的東西程式完全看不到。
  ▶ 開始自動      程式讀懂盤面、規劃好就自己一步一步點；過關後自動點完「獎勵 → 下一關」連闖。
                   F8 隨時停止。**預設關閉**——第一次請先不開自動，看預覽圖上程式讀的盤面（每格
                   一個色點）跟建議的這一步（紅圈＝來源、綠圈＝目標）對不對，再開自動。
"""

from __future__ import annotations

import ctypes
import gc
import os
import queue
import sys
import threading
import time
import traceback
from ctypes import wintypes
from typing import List, Optional, Tuple

HEADLESS = bool(os.environ.get("GEMSORT_HEADLESS"))   # 測試用：視窗建立後立刻隱藏，不會出現在桌面上


def enable_dpi_awareness() -> None:
    """必須在建立任何 Tk 視窗之前呼叫。

    Windows 顯示縮放不是 100% 時，tkinter 回報的是邏輯座標、螢幕擷取拿到的是實體像素，
    兩者對不起來會讓框選出來的範圍整個歪掉。宣告 per-monitor DPI aware 之後兩邊就一致了。
    """
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PER_MONITOR_AWARE
        return
    except (AttributeError, OSError):
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass


enable_dpi_awareness()

import numpy as np  # noqa: E402
from PIL import ImageTk  # noqa: E402

import tkinter as tk  # noqa: E402
from tkinter import messagebox  # noqa: E402

import control as C  # noqa: E402
import i18n  # noqa: E402
import updater  # noqa: E402
from i18n import tr  # noqa: E402
import engine as E  # noqa: E402
import render as R  # noqa: E402
import vision as V  # noqa: E402

# ---------------------------------------------------------------- 外觀（跟前兩個輔助器同一套）

VERSION = "1.2.5"
UI_FONT = "Microsoft JhengHei UI"
BG = "#1c1f24"
BG_PANEL = "#262a31"
FG = "#e8eaed"
FG_DIM = "#9aa0a8"
ACCENT = "#5ac36a"
WARN = "#e0a33e"
ERROR = "#e05c5c"

PREVIEW_W, PREVIEW_H = 372, 224    # 面板裡的即時預覽框；範圍等比例縮進去
LOG_LINES = 6                      # 「最近動作」一次看得到幾行
LOG_KEEP = 300                     # 最多保留幾則（可以往上捲回去看）
ACTION_LOG_FILE = "action_log.txt"  # 「最近動作」的檔案版（面板重開就沒了，這個留著事後查）
ACTION_LOG_MAX = 512 * 1024        # 超過就只留最後 ACTION_LOG_KEEP 位元組
ACTION_LOG_KEEP = 200 * 1024
GC_EVERY = 3.0                     # 主執行緒多久手動回收一次垃圾（秒），原因見 AssistApp.__init__


def btn_style(bg: str = BG_PANEL, fg: str = FG) -> dict:
    return dict(bg=bg, fg=fg, font=(UI_FONT, 10), relief="flat", bd=0,
                padx=12, pady=6, activebackground="#39404a", activeforeground=FG,
                cursor="hand2", highlightthickness=0)


def work_area() -> Tuple[int, int, int, int]:
    """主螢幕扣掉工作列之後的可用範圍 (left, top, right, bottom)。"""
    rect = wintypes.RECT()
    if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):   # SPI_GETWORKAREA
        return rect.left, rect.top, rect.right, rect.bottom
    return 0, 0, ctypes.windll.user32.GetSystemMetrics(0), ctypes.windll.user32.GetSystemMetrics(1)


class _Tee:
    """輸出同時寫到原本的 stream 跟 log 檔並立刻 flush。

    用 pythonw 啟動時沒有主控台，錯誤訊息會直接消失；出事只能靠這個檔案事後對照。"""

    def __init__(self, *streams) -> None:
        self._streams = [s for s in streams if s is not None]

    def write(self, data: str) -> int:
        for s in self._streams:
            try:
                s.write(data)
                s.flush()
            except Exception:
                pass
        return len(data)

    def flush(self) -> None:
        for s in self._streams:
            try:
                s.flush()
            except Exception:
                pass


def setup_log() -> None:
    path = os.path.join(E.APP_DIR, "app_log.txt")
    try:
        if os.path.exists(path) and os.path.getsize(path) > 300_000:
            os.remove(path)     # 純診斷用，太大就砍掉重來
        f = open(path, "a", encoding="utf-8", buffering=1)
    except OSError:
        return
    f.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} 啟動 =====\n")
    sys.stdout = _Tee(sys.stdout, f)
    sys.stderr = _Tee(sys.stderr, f)


# ---------------------------------------------------------------- 框選範圍

class RegionOverlay(tk.Toplevel):
    """蓋滿整個桌面的半透明遮罩，讓使用者拖曳框出「模擬器裡的遊戲畫面」。

    拖出框之後不會馬上結束：框還留著，可以用方向鍵微調（Shift＝改大小、Ctrl＝一次 10px），
    按 Enter 確定，或直接重新拖曳重框。面板（AssistApp）刻意浮在遮罩上面，讓使用者全程看得到它。
    """

    MIN_SIZE = 40

    def __init__(self, master: tk.Misc, screen: V.Region, on_done) -> None:
        super().__init__(master)
        self.screen = screen
        self.on_done = on_done
        self.drag_start: Optional[Tuple[int, int]] = None
        self.sel: Optional[List[int]] = None       # 畫布座標 [x0, y0, x1, y1]

        self.overrideredirect(True)
        self.geometry(f"{screen.width}x{screen.height}+{screen.left}+{screen.top}")
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.4)
        self.configure(bg="#000000")

        self.canvas = tk.Canvas(self, bg="#000000", highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True)
        mid = screen.width // 2
        self.canvas.create_text(mid, 54, fill="#ffffff", font=(UI_FONT, 24, "bold"),
                                text=tr("拖曳框出「模擬器裡的遊戲畫面」", "Drag a box around the game screen in the emulator"))
        self.hint_id = self.canvas.create_text(mid, 96, fill="#c8ccd2", font=(UI_FONT, 14), text="")
        self.error_id = self.canvas.create_text(mid, 132, fill="#ff8a8a", font=(UI_FONT, 14, "bold"), text="")
        self._hint()

        self.canvas.bind("<ButtonPress-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self.bind("<Key>", self._key)
        self.bind("<Escape>", lambda _e: self.cancel())
        self.bind("<Return>", lambda _e: self.confirm())
        try:
            self.focus_force()
        except tk.TclError:
            pass

    def _hint(self, error: str = "") -> None:
        if self.sel is None:
            text = tr("整個寶石盤面（所有管子）要在框裡，多包一點邊沒關係　　Esc 取消",
                      "The whole board (all tubes) must be inside; a bit of extra margin is fine.    Esc = cancel")
        else:
            text = tr("方向鍵微調位置（Shift＝改大小，Ctrl＝一次 10px）　Enter 確定　重新拖曳可重框　Esc 取消",
                      "Arrow keys nudge (Shift = resize, Ctrl = 10 px)   Enter = OK   drag again to redo   Esc = cancel")
        self.canvas.itemconfig(self.hint_id, text=text)
        self.canvas.itemconfig(self.error_id, text=error)

    def _redraw(self) -> None:
        self.canvas.delete("sel")
        if self.sel is None:
            return
        x0, y0, x1, y1 = self.sel
        self.canvas.create_rectangle(x0, y0, x1, y1, outline="#5ac36a", width=2, tags="sel")
        label = f"{x1 - x0} × {y1 - y0}"
        ty = y1 + 16 if y1 + 34 < self.screen.height else y0 - 16
        self.canvas.create_text((x0 + x1) // 2, ty, text=label, fill="#5ac36a",
                                font=(UI_FONT, 13, "bold"), tags="sel")

    def _press(self, ev) -> None:
        self.focus_force()
        self.drag_start = (ev.x, ev.y)
        self.sel = None
        self._redraw()
        self._hint()

    def _drag(self, ev) -> None:
        if self.drag_start is None:
            return
        x0, y0 = self.drag_start
        self.sel = [min(x0, ev.x), min(y0, ev.y), max(x0, ev.x), max(y0, ev.y)]
        self._redraw()

    def _release(self, ev) -> None:
        if self.drag_start is None:
            return
        self.drag_start = None
        if self.sel is None or (self.sel[2] - self.sel[0] < self.MIN_SIZE
                                or self.sel[3] - self.sel[1] < self.MIN_SIZE):
            self.sel = None
            self._redraw()
            self._hint(tr("框太小了，請沿著遊戲畫面的邊緣重新拖一次", "Too small. Drag again along the edges of the game screen"))
            return
        self._hint()

    def _key(self, ev) -> None:
        if self.sel is None:
            return
        step = 10 if ev.state & 0x4 else 1
        dx = {"Left": -step, "Right": step}.get(ev.keysym, 0)
        dy = {"Up": -step, "Down": step}.get(ev.keysym, 0)
        if not (dx or dy):
            return
        x0, y0, x1, y1 = self.sel
        if ev.state & 0x1:      # Shift：動右下角＝改大小，左上角固定
            x1 = max(x0 + self.MIN_SIZE, x1 + dx)
            y1 = max(y0 + self.MIN_SIZE, y1 + dy)
        else:
            x0, x1, y0, y1 = x0 + dx, x1 + dx, y0 + dy, y1 + dy
        self.sel = [x0, y0, x1, y1]
        self._redraw()

    def confirm(self) -> None:
        if self.sel is None:
            self._hint(tr("還沒框出範圍——請先拖曳", "No box yet. Drag one first"))
            return
        x0, y0, x1, y1 = self.sel
        region = V.Region(self.screen.left + x0, self.screen.top + y0, x1 - x0, y1 - y0)
        self.destroy()
        self.on_done(region)

    def cancel(self) -> None:
        self.destroy()
        self.on_done(None)


# ---------------------------------------------------------------- 主面板

class AssistApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        if HEADLESS:
            self.withdraw()
        self.cfg = E.Config.load()
        self.engine = E.Engine(self.cfg, guard=self._guard_click_target)
        self.lock = threading.Lock()
        self.queue: "queue.Queue[E.Status]" = queue.Queue()
        self.worker = E.Worker(self.engine, self.lock, self.queue)
        self.overlay: Optional[RegionOverlay] = None
        self.last_status: Optional[E.Status] = None
        self._flash_until = 0.0
        self._photo: Optional[ImageTk.PhotoImage] = None
        self._last_note = ""             # 上一則狀態訊息（同一句連續重複只記一次）
        self._action_log_path = os.path.join(E.APP_DIR, ACTION_LOG_FILE)
        self._open_action_log()

        # 垃圾回收只准在主執行緒做。對話框、遮罩關掉後留下的 Tk 物件（StringVar、PhotoImage）
        # 會互相參照成循環垃圾，等循環 GC 來收；而循環 GC 是「誰剛好配置記憶體就在誰的執行緒
        # 觸發」——背景偵測執行緒每輪都在配置畫面陣列，常常就是它。這樣 Variable.__del__ 會在
        # 背景執行緒裡呼叫 Tcl：輕則卡住等主執行緒回應，重則死結（永夜迷城端到端測試實際抓到）。
        # 所以關掉自動 GC，改由 _pump 每 GC_EVERY 秒在主執行緒手動 gc.collect()。
        gc.disable()
        self._next_gc = time.monotonic() + GC_EVERY

        self.title(tr("寶石排序輔助器", "Gem Sort Assistant") + f" v{VERSION}")
        self.configure(bg=BG)
        if not HEADLESS:
            self.attributes("-topmost", True)
        self.attributes("-alpha", self.cfg.opacity)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Escape>", lambda _e: self.overlay.cancel() if self.overlay else None)
        icon = os.path.join(E.APP_DIR, "icon.ico")
        if os.path.exists(icon):
            try:
                self.iconbitmap(icon)
            except tk.TclError:
                pass

        self._build_ui()
        if not HEADLESS:
            self._force_normal_window()
            self.update()      # 先讓視窗真的顯示出來，dock() 才量得到標題列與邊框的寬度
            self.dock()
        else:
            self.update_idletasks()
        self.worker.start()
        self._pump_job = self.after(80, self._pump)
        if "--autostart" in sys.argv:
            # 啟動就直接開自動（不跳確認框）：給排程／遠端啟動用，例如 `pythonw app.py --autostart`
            self.after(2500, self._autostart)

    def _autostart(self) -> None:
        region, err = self.engine.tracker.current()
        if region is None or (not self.engine.background and self._overlaps_region()):
            self._push_log(tr(f"--autostart 沒有開成：{err or '畫面範圍還沒準備好'}",
                              f"--autostart didn't start: {err or 'the game area is not ready'}"))
            return
        self.engine.start_autoplay()           # 跟按「開始自動」一樣，只是不跳確認框
        self.worker.resume()
        self._sync_pause_btn()
        self._sync_auto_note()
        self._push_log(tr("自動操控開始（--autostart）", "Auto-play started (--autostart)"))
        self.flash(tr(f"自動操控開始 —— 按 {self.cfg.panic_key} 可隨時停止", f"Auto-play started. Press {self.cfg.panic_key} to stop any time"), 6)

    # -- 視窗 --
    def _force_normal_window(self) -> None:
        """不管是被什麼方式啟動的，都確保視窗是正常大小、看得到。

        桌面捷徑本身是「最小化」啟動（用來壓掉 PowerShell 黑視窗），這個顯示狀態會經由
        STARTUPINFO 一路繼承到這裡；被壓成最小化的話 Tk 不會完成初始版面計算，還原之後會變成
        一個小殘塊。所以這裡明確還原狀態，再把 geometry 清掉讓 Tk 依內容重新量一次尺寸。
        """
        try:
            self.update_idletasks()
            if self.state() != "normal":
                self.state("normal")
            self.deiconify()
            self.geometry("")
            self.update_idletasks()
        except tk.TclError:
            pass

    def _panel_rect(self, x: int, y: int) -> Tuple[int, int, int, int]:
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        return x, y, x + w, y + h + 40      # 標題列不算在 reqheight 裡，多算一點

    def dock(self) -> None:
        """停靠在螢幕右邊、貼著工作區頂端。範圍剛好被右邊的面板蓋到才改停左邊。"""
        self.update_idletasks()
        left, top, right, bottom = work_area()
        w = self.winfo_reqwidth()
        border = max(0, self.winfo_rootx() - self.winfo_x())
        x_right = right - w - border
        x_left = left - border
        y = top
        x = x_right
        region, _ = self.engine.tracker.current()
        if region is not None and not self.engine.background:
            def hits(px: int) -> bool:
                l, t, r, b = self._panel_rect(px, y)
                return not (r <= region.left or l >= region.right or b <= region.top or t >= region.bottom)
            if hits(x_right) and not hits(x_left):
                x = x_left
        self.geometry(f"+{x}+{y}")

    def _overlaps_region(self) -> bool:
        """面板（含標題列）有沒有蓋在遊戲畫面範圍上。蓋住的話不只點擊會點到自己，
        擷取到的畫面也會被面板本身汙染，辨識就全歪了。背景操控（adb）不看桌面，怎麼蓋都沒關係。"""
        if self.engine.background:
            return False
        region, _ = self.engine.tracker.current()
        if region is None:
            return False
        self.update_idletasks()
        l, r = self.winfo_rootx(), self.winfo_rootx() + self.winfo_width()
        t, b = self.winfo_rooty() - 40, self.winfo_rooty() + self.winfo_height()
        return not (r <= region.left or l >= region.right or b <= region.top or t >= region.bottom)

    def _guard_click_target(self, x: int, y: int) -> Optional[str]:
        """點擊前最後一道檢查（在背景執行緒跑，只用 ctypes，不碰 Tk）：目標點最上層必須是
        遊戲，不能是自己的視窗，也不能是別的程式壓在模擬器上面的視窗。"""
        who = self.engine.tracker.blocker(x, y)
        if who is None:
            return None
        return tr(f"{who}蓋在遊戲畫面上，自動操控已停止。請把它移開（或把模擬器拉到最上層）再開始。",
                  f"{who} is covering the game screen, auto-play stopped. Move it away (or bring the emulator to the front) and start again.")

    # -- 版面 --
    def _build_ui(self) -> None:
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=16, pady=(14, 0))
        self.dot = tk.Label(head, text="●", bg=BG, fg=FG_DIM, font=(UI_FONT, 14))
        self.dot.pack(side="left")
        self.state_name = tk.Label(head, text=tr("尚未框選範圍", "No area selected"), bg=BG, fg=FG_DIM,
                                   font=(UI_FONT, 20, "bold"), anchor="w")
        self.state_name.pack(side="left", padx=(8, 0))
        # 中／English 切換（按鈕上寫的是「要切過去的語言」）
        self.lang_btn = tk.Button(head, text="", command=self.toggle_lang,
                                  **dict(btn_style(), font=(UI_FONT, 9), padx=8, pady=2))
        self.lang_btn.pack(side="right")
        self.update_btn = tk.Button(head, text="", command=lambda: self.updater.start(),
                                    **dict(btn_style(), font=(UI_FONT, 9), padx=8, pady=2))
        self.update_btn.pack(side="right", padx=(0, 4))
        self.updater = updater.UpdateUI(
            self, updater.Config(repo="bigshop127/Gem-Sort", version=VERSION, program_dir=updater.program_dir(__file__),
                                 lang=lambda: i18n.LANG, keep=("config.json", "palette.json")),
            is_busy=lambda: self.engine.autoplay, quit_app=self._on_close, log=self._push_log, button=self.update_btn)
        updater.cleanup_old(updater.program_dir(__file__))
        self.state_hint = tk.Label(self, text="", bg=BG, fg=FG_DIM, font=(UI_FONT, 10), anchor="w",
                                   wraplength=PREVIEW_W, justify="left")
        self.state_hint.pack(fill="x", padx=16, pady=(0, 6))

        self.preview = tk.Canvas(self, width=PREVIEW_W, height=PREVIEW_H, bg="#12141a",
                                 highlightthickness=0)
        self.preview.pack(padx=14)
        self.region_info = tk.Label(self, text="", bg=BG, fg=FG_DIM, font=(UI_FONT, 9), anchor="w",
                                    wraplength=PREVIEW_W, justify="left")
        self.region_info.pack(fill="x", padx=16, pady=(4, 0))

        self.status = tk.Label(self, text="", bg=BG, fg=FG_DIM, font=(UI_FONT, 9),
                               wraplength=PREVIEW_W, justify="left", anchor="w")
        self.status.pack(fill="x", padx=16, pady=(6, 0))

        auto = tk.Frame(self, bg=BG)
        auto.pack(fill="x", padx=16, pady=(10, 0))
        self.auto_btn = tk.Button(auto, text=tr("▶ 開始自動", "▶ Start auto"), command=self.toggle_autoplay,
                                  **btn_style(bg="#2f6b38", fg="#dff5e2"))
        self.auto_btn.pack(side="left")
        self.auto_note = tk.Label(auto, text="", bg=BG, fg=FG_DIM, font=(UI_FONT, 9))
        self.auto_note.pack(side="left", padx=(10, 0))

        lim = tk.Frame(self, bg=BG)
        lim.pack(fill="x", padx=16, pady=(6, 0))
        self.lim_lbl = tk.Label(lim, text="", bg=BG, fg=FG_DIM, font=(UI_FONT, 9))
        self.lim_lbl.pack(side="left")
        self.max_var = tk.StringVar(value=str(self.cfg.max_levels))
        self.max_spin = tk.Spinbox(lim, from_=0, to=999, width=4, textvariable=self.max_var,
                                   command=self._on_max_levels, bg=BG_PANEL, fg=FG,
                                   buttonbackground=BG_PANEL, relief="flat", font=(UI_FONT, 9),
                                   insertbackground=FG, highlightthickness=0)
        self.max_spin.pack(side="left", padx=(6, 0))
        self.max_spin.bind("<Return>", lambda _e: self._on_max_levels())
        self.max_spin.bind("<FocusOut>", lambda _e: self._on_max_levels())
        self.lim_unit = tk.Label(lim, text="", bg=BG, fg=FG_DIM, font=(UI_FONT, 9))
        self.lim_unit.pack(side="left", padx=(6, 0))

        self.recent_lbl = tk.Label(self, text="", bg=BG, fg=FG_DIM, font=(UI_FONT, 9), anchor="w")
        self.recent_lbl.pack(fill="x", padx=16, pady=(10, 0))
        # 可捲動的 Text（滑鼠滾輪／右邊捲軸），新訊息進來若本來就停在最底下就自動捲到最新。
        # 舊版是固定高度的 Label：長訊息一折行就把最新的擠出畫面、又沒辦法捲。
        log_wrap = tk.Frame(self, bg="#15181d")
        log_wrap.pack(fill="x", padx=16, pady=(2, 0))
        self.log_text = tk.Text(log_wrap, height=LOG_LINES, bg="#15181d", fg=FG_DIM, font=("Consolas", 9),
                                wrap="char", relief="flat", bd=0, padx=8, pady=4, highlightthickness=0,
                                state="disabled", cursor="arrow", takefocus=0)
        log_bar = tk.Scrollbar(log_wrap, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_bar.set)
        log_bar.pack(side="right", fill="y")
        self.log_text.pack(side="left", fill="x", expand=True)

        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=12, pady=12)
        self.mode_btn = tk.Button(bar, text="", command=self.toggle_mode, **btn_style())
        self.mode_btn.pack(side="left", padx=2)
        self.adb_btn = tk.Button(bar, text="", command=self.enable_adb, **btn_style())
        self.adb_btn.pack(side="left", padx=2)
        self.select_btn = tk.Button(bar, text="", command=self.start_select, **btn_style())
        self.select_btn.pack(side="left", padx=2)
        self.pause_btn = tk.Button(bar, text="", command=self.toggle_pause, **btn_style())
        self.pause_btn.pack(side="left", padx=2)

        self.footer = tk.Label(self, text="", bg=BG, fg="#5c626b", font=("Consolas", 8))
        self.footer.pack(fill="x", padx=16, pady=(0, 8))

        self._apply_texts()

    def _apply_texts(self) -> None:
        """把面板上固定的字換成目前的語言（啟動時、切換語言時）。會變的字由各 _sync_* 處理。"""
        self.title(tr("寶石排序輔助器", "Gem Sort Assistant") + f" v{VERSION}")
        self.lang_btn.config(text="English" if i18n.LANG == "zh" else "中文")
        self.update_btn.config(text=tr("檢查更新", "Update"))
        self.lim_lbl.config(text=tr("連闖上限", "Level limit"))
        self.lim_unit.config(text=tr("關（0＝不限；「下一關」每關花 1 顆鑽石）", "(0 = no limit; each “Next level” costs 1 diamond)"))
        self.recent_lbl.config(text=tr("最近動作", "Recent actions"))
        self.adb_btn.config(text=tr("開啟 ADB", "Turn on ADB"))
        self.select_btn.config(text=tr("① 框選畫面範圍", "① Select area"))
        if self.last_status is None or self.last_status.kind == "waiting":
            self.state_name.config(text=tr("等待中", "Waiting") if self.cfg.region or self.engine.background
                                   else tr("尚未框選範圍", "No area selected"))
        if self._photo is None:
            self._draw_preview(None, None, None)
        self._sync_region_info()
        self._sync_auto_note()
        self._sync_mode_btn()
        self._sync_pause_btn()

    def toggle_lang(self) -> None:
        lang = "en" if i18n.LANG == "zh" else "zh"
        i18n.set_lang(lang)
        with self.lock:
            self.cfg.language = lang
            self.cfg.save()
        self._apply_texts()
        self.flash(tr("介面改成中文了（新訊息會用中文）。", "Switched to English (new messages will be in English)."), 6)

    # -- 事件迴圈 --
    def _pump(self) -> None:
        # 緊急停止在 UI 執行緒也檢查一次：背景執行緒點擊的那一瞬間不會回頭看，
        # 這裡每 60ms 檢查一次，按下去的反應快得多。
        if C.panic_pressed(self.cfg.panic_key) and self.engine.autoplay:
            self.engine.stop_autoplay()
            self._sync_auto_note()
            self.flash(tr(f"已按下 {self.cfg.panic_key}，自動操控已停止", f"{self.cfg.panic_key} pressed, auto-play stopped"))

        self._sync_pause_btn()
        if time.monotonic() >= self._next_gc:
            gc.collect()
            self._next_gc = time.monotonic() + GC_EVERY

        latest: Optional[E.Status] = None
        try:
            while True:
                latest = self.queue.get_nowait()
        except queue.Empty:
            pass
        if latest is not None:
            self._render(latest)
        self._pump_job = self.after(60, self._pump)

    def _sync_pause_btn(self) -> None:
        want = tr("繼續", "Resume") if self.worker.paused else tr("暫停", "Pause")
        if self.pause_btn.cget("text") != want:
            self.pause_btn.config(text=want)

    def _sync_auto_note(self) -> None:
        on = self.engine.autoplay
        self.auto_btn.config(text=tr("■ 停止自動", "■ Stop auto") if on else tr("▶ 開始自動", "▶ Start auto"),
                             bg="#7a3030" if on else "#2f6b38",
                             fg="#f7dede" if on else "#dff5e2")
        moves, levels = self.engine.moves_done, self.engine.levels_done
        if on:
            self.auto_note.config(text=tr(f"執行中 · 已走 {moves} 步 · 連闖 {levels} 關 · 按 {self.cfg.panic_key} 停止",
                                          f"Running · {moves} moves · {levels} levels · {self.cfg.panic_key} to stop"),
                                  fg=ACCENT)
        else:
            what = (tr("背景操控，不會動到滑鼠", "Background mode, your mouse stays free") if self.engine.background
                    else tr("開啟後程式會自己點滑鼠", "When on, it clicks the mouse by itself"))
            self.auto_note.config(
                text=tr(f"{what}（已走 {moves} 步 · 連闖 {levels} 關）", f"{what} ({moves} moves · {levels} levels)")
                if moves or levels else what, fg=FG_DIM)

    def _on_max_levels(self) -> None:
        try:
            n = max(0, min(999, int(self.max_var.get())))
        except ValueError:
            n = self.cfg.max_levels
        self.max_var.set(str(n))
        if n != self.cfg.max_levels:
            with self.lock:
                self.cfg.max_levels = n
                self.cfg.save()
            self.flash(tr("連闖不設上限", "No level limit") if n == 0
                       else tr(f"連闖上限 {n} 關（到了會停手等你）", f"Level limit {n} (it stops and waits for you there)"), 5)

    def enable_adb(self) -> None:
        """一鍵打開模擬器（BlueStacks／雷電）的 ADB（背景模式需要）：關模擬器 → 改設定檔（先備份）→ 重開。"""
        import emulators
        emu = emulators.pick(self.cfg.adb_serial)
        on = emulators.adb_enabled(emu)
        if emu is None or on is None:
            messagebox.showinfo(tr("開啟 ADB", "Turn on ADB"),
                                emulators.adb_status_text(emu) + "\n\n" + emulators.manual_hint(emu.kind if emu else None),
                                parent=self)
            return
        if on:
            self.flash(tr(f"{emu.label} 的 ADB 已經是開的，背景模式可以直接用。",
                          f"ADB is already on for {emu.label}. Background mode is ready."), 6)
            return
        if getattr(self, "_adb_job", None):
            return
        if emulators.needs_close(emu) and not messagebox.askyesno(
                tr("開啟 ADB", "Turn on ADB"), emulators.close_warning(emu), parent=self):
            return
        with self.lock:
            self.engine.stop_autoplay()
            if self.cfg.adb_serial != emu.serial:          # 之後背景模式就連這一台
                self.cfg.adb_serial = emu.serial
                self.cfg.save()
                if self.engine.adb is not None:
                    self.engine.adb.serial_wanted = emu.serial
                    self.engine.adb.forget()
        msgs: "queue.Queue[str]" = queue.Queue()

        def job() -> None:
            try:
                ok = emulators.enable_adb(emu, log=msgs.put)
            except Exception as e:  # noqa: BLE001 — 什麼錯都要讓使用者看到
                msgs.put(tr(f"開啟 ADB 失敗：{e}", f"Turning on ADB failed: {e}"))
                ok = False
            msgs.put(tr("完成：等模擬器開好、進到遊戲後就能用背景模式。", "Done. Once the emulator is up and the game is open, background mode works.") if ok
                     else tr("沒有完成，請改用手動方式（見說明）。", "Didn't finish. Please do it by hand (see the guide)."))
            msgs.put("")                       # 結束記號

        def poll() -> None:
            try:
                while True:
                    m = msgs.get_nowait()
                    if m == "":
                        self._adb_job = None
                        return
                    self.flash(m, 10)
            except queue.Empty:
                pass
            self.after(200, poll)

        self._adb_job = threading.Thread(target=job, daemon=True)
        self._adb_job.start()
        self.after(200, poll)

    def _sync_mode_btn(self) -> None:
        text = tr("操控：背景 adb", "Mode: ADB") if self.engine.background else tr("操控：前景滑鼠", "Mode: mouse")
        if self.mode_btn.cget("text") != text:
            self.mode_btn.config(text=text)

    def toggle_mode(self) -> None:
        """切換操控方式：背景（adb，不碰滑鼠、模擬器縮小也能跑）↔ 前景（框選範圍＋點滑鼠，原本的方式）。"""
        to_adb = not self.engine.background
        with self.lock:
            self.engine.stop_autoplay()
            self.cfg.control_mode = "adb" if to_adb else "screen"
            self.cfg.save()
            self.engine.apply_backend()
            self.engine.rebuild()
        self._sync_auto_note()
        self._sync_mode_btn()
        self._sync_region_info()
        self.dock()
        if to_adb:
            self.flash(tr("已切到背景操控：畫面跟點擊都走 adb，模擬器被蓋住或縮到最小都照跑，滑鼠可以拿去做別的事。",
                          "Background mode: screen and taps go through ADB. Works even if the emulator is covered or minimized; your mouse is free."), 10)
        else:
            self.flash(tr("已切回前景操控：照框選的範圍擷取、用滑鼠點（模擬器要在最上層）。",
                          "Mouse mode: captures the selected area and clicks with the mouse (keep the emulator on top)."), 10)

    def _sync_region_info(self) -> None:
        if self.engine.background:
            a = self.engine.adb
            text = tr(f"背景操控（adb）· 模擬器 {a.serial or a.serial_wanted} · 不用框選，模擬器縮到最小也能跑",
                      f"Background (ADB) · emulator {a.serial or a.serial_wanted} · no area needed, works minimized")
            if self.region_info.cget("text") != text:
                self.region_info.config(text=text)
            return
        region = self.engine.region
        if region is None and self.cfg.region:
            region = V.Region.from_dict(self.cfg.region)
        if region is None:
            self.region_info.config(text=tr("範圍：尚未框選", "Area: not selected"))
            return
        lock = ""
        if self.cfg.window_anchor:
            lock = tr(f" · 已鎖定視窗「{self.cfg.window_anchor['title']}」", f" · locked to window “{self.cfg.window_anchor['title']}”")
        self.region_info.config(
            text=tr(f"範圍 {region.width}×{region.height}　左上 ({region.left}, {region.top}){lock}",
                    f"Area {region.width}×{region.height}  top-left ({region.left}, {region.top}){lock}"))

    def _draw_preview(self, image: Optional[np.ndarray], board: Optional[V.Board],
                      move: Optional[Tuple[int, int]]) -> None:
        c = self.preview
        c.delete("all")
        if image is None:
            self._photo = None
            c.create_text(PREVIEW_W // 2, PREVIEW_H // 2, fill=FG_DIM, font=(UI_FONT, 11), justify="center",
                          text=tr("程式看到的畫面會顯示在這裡\n（只有你框選的範圍）\n\n"
                                  "色點＝程式讀到的每顆寶石\n紅圈＝要點的來源管、綠圈＝目標管",
                                  "What the program sees shows up here\n\n"
                                  "Coloured dots = each gem it read\nRed ring = tube to take from, green ring = target"))
            return
        pil = R.draw_preview(image, board, move, self.engine.palette, PREVIEW_W, PREVIEW_H)
        self._photo = ImageTk.PhotoImage(pil)
        c.create_image(PREVIEW_W // 2, PREVIEW_H // 2, image=self._photo)

    def _push_log(self, text: str, dedupe: bool = False) -> None:
        """加一則到「最近動作」。dedupe＝跟上一則狀態訊息一模一樣就不重複記
        （停手後引擎每輪都會回報同一句，會把真正的動作洗掉）。"""
        if dedupe:
            if text == self._last_note:
                return
            self._last_note = text
        t = self.log_text
        t.update_idletasks()                        # 上一則的行高要先算完，yview 才準（連續幾則進來時會讀到舊值）
        at_bottom = t.yview()[1] >= 0.999          # 使用者正往上翻舊訊息時，不要硬把畫面拉走
        first = t.index("end-1c") == "1.0"
        t.config(state="normal")
        t.insert("end", ("" if first else "\n") + f"{time.strftime('%H:%M:%S')} {text}")
        lines = int(t.index("end-1c").split(".")[0])
        if lines > LOG_KEEP:
            t.delete("1.0", f"{lines - LOG_KEEP + 1}.0")
        t.config(state="disabled")
        if at_bottom:
            t.yview_moveto(1.0)                     # 比 see("end") 可靠（行高還沒算完時 see 會偏）
        self._append_action_log(f"{time.strftime('%H:%M:%S')} {text}")

    def _open_action_log(self) -> None:
        """「最近動作」也寫進檔案（action_log.txt）：面板只留最近 300 則、重開就沒了，
        9/20 實機 2-5 停手時「點了沒反應」那行早就捲走，事後沒法查。太大就只留後面一段。"""
        path = self._action_log_path
        try:
            if os.path.exists(path) and os.path.getsize(path) > ACTION_LOG_MAX:
                with open(path, "rb") as f:
                    f.seek(-ACTION_LOG_KEEP, os.SEEK_END)
                    tail = f.read()
                tail = tail.split(b"\n", 1)[-1]            # 丟掉被切到一半的第一行
                with open(path, "wb") as f:
                    f.write(tail)
        except OSError:
            pass
        self._append_action_log(f"===== {time.strftime('%Y-%m-%d %H:%M:%S')} 啟動 =====")

    def _append_action_log(self, line: str) -> None:
        try:
            with open(self._action_log_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass

    def log_contents(self) -> str:
        return self.log_text.get("1.0", "end-1c")

    def _render(self, st: E.Status) -> None:
        self.last_status = st
        self._sync_auto_note()
        self._sync_region_info()
        if st.image is not None:
            self._draw_preview(st.image, st.board, st.move)
        elif st.kind == "waiting":
            self._draw_preview(None, None, None)
        if st.acted:
            self._push_log(st.acted)

        if st.screen == "level" and st.kind in ("ok", "settling"):
            self.dot.config(fg=ACCENT if st.kind == "ok" else FG_DIM)
            self.state_name.config(text=(tr("關卡中", "In a level") if st.kind == "ok" else tr("畫面變動中…", "Screen changing…")),
                                   fg=FG if st.kind == "ok" else FG_DIM)
            self.state_hint.config(text=st.message, fg=ACCENT if st.kind == "ok" and st.move else FG_DIM)
        else:
            text, color = {
                "solved": (tr("這關完成了", "Level solved"), ACCENT),
                "overlay": (tr("獎勵畫面", "Reward screen") if st.screen == "reward" else tr("結算畫面", "Result screen"), ACCENT),
                "settling": (tr("畫面變動中…", "Screen changing…"), FG_DIM),
                "stuck": (tr("找不到解", "No solution"), WARN),
                "unknown": (tr("認不得這個畫面", "Unknown screen"), WARN),
                "waiting": (tr("等待中", "Waiting") if self.cfg.region or self.engine.background
                            else tr("尚未框選範圍", "No area selected"), FG_DIM),
                "stopped": (tr("已停止", "Stopped"), WARN),
                "error": (tr("出錯了", "Error"), ERROR),
            }.get(st.kind, (tr("等待中", "Waiting"), FG_DIM))
            self.dot.config(fg=color)
            self.state_name.config(text=text, fg=color if st.kind != "waiting" else FG_DIM)
            self.state_hint.config(text=st.message if st.kind in ("solved", "overlay", "settling") else "",
                                   fg=FG_DIM)

        if st.kind in ("stopped", "error", "stuck"):
            self._push_log(st.message, dedupe=True)
        else:
            self._last_note = ""                # 狀態恢復了，下次再出現同一句就是新事件
        if time.time() >= self._flash_until:
            color = {"error": ERROR, "stopped": WARN, "unknown": WARN, "stuck": WARN}.get(st.kind, FG_DIM)
            self.status.config(text=st.message if st.kind not in ("ok",) else "", fg=color)
        pal = self.engine.palette
        self.footer.config(text=tr(f"顏色 {len(pal.hues)} 種　擷取 {self.engine.grabber.backend}"
                                   f"　本關已走 {st.level_moves} 步",
                                   f"{len(pal.hues)} colours  capture {self.engine.grabber.backend}"
                                   f"  {st.level_moves} moves this level"))

    def flash(self, text: str, seconds: float = 4.0, color: str = ACCENT) -> None:
        self.status.config(text=text, fg=color)
        self._flash_until = time.time() + seconds

    def report_callback_exception(self, exc, val, tb) -> None:
        traceback.print_exception(exc, val, tb)     # 有 tee，會進 app_log.txt
        try:
            self.flash(tr(f"內部錯誤：{exc.__name__}: {val}", f"Internal error: {exc.__name__}: {val}"), 20, ERROR)
        except Exception:
            pass

    # -- ① 框選 --
    def start_select(self) -> None:
        if self.engine.background:
            self.flash(tr("背景操控不用框選範圍（畫面直接從模擬器裡面抓）。要改回框選＋點滑鼠，按「操控」切換。",
                          "Background mode doesn't need an area (it reads the screen straight from the emulator). For area + mouse, press “Mode”."), 10)
            return
        if self.overlay is not None:
            return
        self.engine.stop_autoplay()
        self._sync_auto_note()
        self.worker.pause()
        screen = V.Region(*C.virtual_screen())
        self.flash(tr("在桌面上拖曳，框出模擬器裡的遊戲畫面（Esc 取消）", "Drag on the desktop around the game screen in the emulator (Esc = cancel)"), 999)

        def done(region: Optional[V.Region]) -> None:
            self.overlay = None
            if region is None:
                self.worker.resume()
                self.flash(tr("已取消框選", "Selection cancelled"))
                return
            self.apply_region(region)

        self.overlay = RegionOverlay(self, screen, done)
        self.after(60, self.lift)      # 面板浮在遮罩上面，全程看得到

    def apply_region(self, region: V.Region) -> None:
        anchor = E.RegionTracker.make_anchor(region)
        with self.lock:
            self.cfg.region = region.to_dict()
            self.cfg.window_anchor = anchor
            self.cfg.save()
            self.engine.rebuild()
        self.dock()      # 範圍剛好落在面板底下的話，面板會自己讓開
        self.worker.resume()
        self._sync_region_info()

        note = (tr(f" 順便鎖定了視窗「{anchor['title']}」，搬動它不用重框（改變視窗大小要重框）。",
                   f" Also locked to the window “{anchor['title']}”: moving it is fine, resizing needs a new selection.")
                if anchor else "")
        head = tr(f"範圍存好了（{region.width}×{region.height}）。", f"Area saved ({region.width}×{region.height}). ")
        if self._overlaps_region():
            self.flash(head + tr(f"但右邊的面板蓋到這個範圍了。請把模擬器視窗縮小、擺到螢幕左邊"
                                 f"（右邊留約 {self.winfo_width()}px 給面板），再按一次「① 框選畫面範圍」重框。",
                                 f"But this panel covers the area. Make the emulator smaller and move it to the left "
                                 f"(leave about {self.winfo_width()} px on the right for the panel), then press “① Select area” again."), 20, WARN)
        else:
            self.flash(head + tr("先別開自動，看預覽圖上的色點跟建議的這一步對不對。", "Before auto-play, check the dots and the suggested move in the preview.") + note, 12)

    # -- 自動操控 --
    def toggle_autoplay(self) -> None:
        if self.engine.autoplay:
            self.engine.stop_autoplay()
            self._sync_auto_note()
            self.flash(tr("自動操控已停止", "Auto-play stopped"))
            return
        region, err = self.engine.tracker.current()
        if region is None:
            self.flash(err or tr("請先框選畫面範圍", "Select the game area first"), 8, WARN)
            return
        if self._overlaps_region():
            messagebox.showwarning(
                tr("面板擋住畫面了", "The panel is in the way"),
                tr("這個面板正蓋在遊戲畫面範圍上。\n\n點擊會點到面板自己，而且擷取到的畫面也會被面板汙染。\n\n"
                   "請把模擬器視窗縮小、擺到螢幕左邊（右邊留給面板），再重新框選範圍。",
                   "This panel is covering the game area.\n\nClicks would hit the panel, and the captured image would include it.\n\n"
                   "Make the emulator smaller, move it to the left (leave the right side for the panel), then select the area again."), parent=self)
            return
        lim = self.cfg.max_levels
        cost = tr("過關後會自動連闖，「下一關」每關花 1 顆鑽石"
                  + (f"（這次最多連闖 {lim} 關）" if lim else "（目前不設上限，直到鑽石用完或遇到認不得的畫面）") + "。",
                  "After each level it goes straight on; each “Next level” costs 1 diamond"
                  + (f" (this time at most {lim} levels)." if lim else " (no limit: until diamonds run out or an unknown screen shows up)."))
        if self.engine.background:
            msg = tr(f"接下來程式會在背景透過 adb 自己操作模擬器（不會動到你的滑鼠，模擬器縮到最小也照跑）。\n\n{cost}\n\n"
                     f"隨時要停止：\n　• 按 {self.cfg.panic_key}（在任何程式裡按都有效）\n　• 或再按一次「■ 停止自動」\n\n要開始嗎？",
                     f"The program will now play in the emulator through ADB in the background (your mouse stays free, works even minimized).\n\n{cost}\n\n"
                     f"To stop any time:\n  • press {self.cfg.panic_key} (works in any program)\n  • or press “■ Stop auto” again\n\nStart?")
        else:
            msg = tr(f"接下來程式會自己在框選的範圍內點擊滑鼠。\n\n{cost}\n\n"
                     f"隨時要停止：\n　• 按 {self.cfg.panic_key}（不用切回面板也有效）\n　• 或再按一次「■ 停止自動」\n\n"
                     f"開始前請確認模擬器視窗在最上層、沒有被其他視窗擋住。\n\n要開始嗎？",
                     f"The program will now click the mouse inside the selected area by itself.\n\n{cost}\n\n"
                     f"To stop any time:\n  • press {self.cfg.panic_key} (works without switching to the panel)\n  • or press “■ Stop auto” again\n\n"
                     f"Make sure the emulator window is on top and not covered.\n\nStart?")
        if not messagebox.askyesno(tr("開始自動操控", "Start auto-play"), msg, parent=self):
            return
        self.engine.start_autoplay()
        self.worker.resume()
        self._sync_pause_btn()
        self._sync_auto_note()
        self.flash(tr(f"自動操控開始 —— 按 {self.cfg.panic_key} 可隨時停止", f"Auto-play started. Press {self.cfg.panic_key} to stop any time"), 6)

    # -- 暫停／關閉 --
    def toggle_pause(self) -> None:
        if self.worker.paused:
            self.worker.resume()
            self._sync_pause_btn()
            self.flash(tr("繼續偵測", "Watching again"))
        else:
            # 暫停時一併關掉自動操控，不然按「繼續」會冷不防又開始搶滑鼠
            self.engine.stop_autoplay()
            self._sync_auto_note()
            self.worker.pause()
            self._sync_pause_btn()
            self.flash(tr("已暫停（畫面不會再更新）", "Paused (the preview won't update)"), 999)

    def _on_close(self) -> None:
        self.engine.stop_autoplay()
        self.worker.stop()
        self.worker.join(timeout=1.5)     # 等背景執行緒收工，之後 Tk 物件才會全在主執行緒清掉
        try:
            self.after_cancel(self._pump_job)
        except (tk.TclError, AttributeError):
            pass
        self.destroy()
        gc.collect()
        gc.enable()


def main() -> int:
    setup_log()
    app = AssistApp()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
