# 寶石排序輔助器 · 使用說明 / Gem Sort Assistant · User Guide

[中文](#中文) · [English](#english)

### ⬇️ 下載 / Download

目前提供原始碼版（需要先裝 Python）：按本頁上方綠色的 **「Code」→「Download ZIP」**。<br>
Source version for now (Python required): click the green **"Code" → "Download ZIP"** at the top of this page.

---

## 中文

### 這是什麼
一個 Windows 小程式：盯著電腦螢幕上「寶石排序」（寶石歸位）小遊戲的畫面，自動認出每根管子裡有哪些寶石，
算出解法。可以只看它的建議，也可以讓它**自己點**，過關後還會自動按「下一關」連闖。

### ⚠️ 一定要在電腦上用模擬器玩
輔助器是靠**截取電腦螢幕畫面**來看盤面的，所以遊戲必須開在**同一台電腦**的 Android 模擬器裡
（例如 BlueStacks、雷電模擬器 LDPlayer、MuMu 模擬器），模擬器視窗要**看得到、不能被擋住**。

**在手機上直接玩的話，輔助器看不到畫面。**

### 需要什麼
- Windows 10 / 11 電腦
- 一個 Android 模擬器，裡面裝好寶石排序遊戲
- [Python 3.9 以上](https://www.python.org/downloads/)（安裝時一定要勾選「**Add Python to PATH**」）

### 安裝與啟動
1. 下載 ZIP 後**整個解壓縮**到一個資料夾（例如桌面或 `D:\寶石排序`）。
   不要放在 `C:\Program Files`（程式要在同一個資料夾存設定）。
2. 雙擊 **`啟動輔助器.bat`**。第一次會自動安裝需要的套件（numpy、pillow、mss），要等一下。
3. 輔助器的面板會停在螢幕**右邊**，請把模擬器放在**左邊**。

### 使用步驟
先開模擬器、進到遊戲的關卡畫面，再操作輔助器：

1. **按「① 框選畫面範圍」**：畫面會變暗，用滑鼠拖一個框，把整個寶石盤面框進去
   （多框一點邊沒關係）。框好會自動記住是哪個模擬器視窗，之後**搬動視窗不用重框**；
   **改變視窗大小就要重框**。
2. **先別開自動，看預覽圖**：面板上會顯示程式看到的畫面，每顆寶石上的**色點**是程式讀到的顏色，
   **紅圈**＝要點的管子、**綠圈**＝要放過去的管子。確認色點跟遊戲裡的寶石對得上。
3. **按「▶ 開始自動」**：會先跳出確認視窗，按「是」後輔助器就自己一步一步點。過關後會自動點掉獎勵畫面、按「下一關」繼續。
4. **隨時按鍵盤 `F8` 緊急停止**（不用切回面板）。也可以按「暫停／繼續」或「■ 停止自動」。

每次打開輔助器，自動模式一律是**關閉**的，不會一開就搶你的滑鼠。

### 連闖上限（控制鑽石花費）
遊戲裡每按一次「下一關」會花 **1 顆鑽石**。「連闖上限」填 `0` 代表不限；
想控制花費就填數字，例如填 `5` 就是闖 5 關後停下來等你。

### 它不會做的事
- **不使用任何道具**（撤銷、重置關卡、一鍵通關、解鎖空匣）。
- 遇到看不懂的畫面、找不到解、點擊位置被別的視窗擋住時，會**停手並在面板上寫原因**，不會亂點。

### 常見問題
- **「顏色數量對不上」**：有寶石顏色認錯了，通常是框選時剛好在轉場畫面。重新框選一次。
  如果還是一樣，打開同資料夾的 `palette.json`，刪掉名字像 `h123` 這種不認識的顏色那一項。
- **「別的程式的視窗……蓋在遊戲畫面上，自動操控已停止」**：把擋在模擬器前面的視窗（瀏覽器、全螢幕遊戲等）移開或縮小，再按一次「▶ 開始自動」。
- **改了模擬器視窗大小後就認不得**：重新按「① 框選畫面範圍」。
- **注意**：開自動時，輔助器會**真的移動你的滑鼠去點**，這段時間請不要同時用電腦做別的事。
- 設定存在同資料夾的 `config.json`、`palette.json`；停手時的截圖存在 `debug\` 資料夾，回報問題時可以附上。

---

## English

### What is this
A small Windows program that watches the **Gem Sort** puzzle game on your PC screen, recognises the gems in every
tube and works out a solution. You can just follow its suggestions, or let it **click for you** — after each level
it can also press "Next level" automatically and keep going.

### ⚠️ You must play in an emulator on your PC
The assistant reads the board by **capturing your PC screen**, so the game has to run in an Android emulator on the
**same PC** (e.g. BlueStacks, LDPlayer, MuMu), and the emulator window must be **visible and not covered**.

**If you play on your phone, the assistant cannot see the game.**

### Requirements
- A Windows 10 / 11 PC
- An Android emulator with the Gem Sort game installed
- [Python 3.9+](https://www.python.org/downloads/) (tick "**Add Python to PATH**" during installation)

### Install & start
1. Download the ZIP and **extract the whole thing** into a folder (e.g. Desktop or `D:\GemSort`).
   Don't put it under `C:\Program Files` — the app saves its settings in its own folder.
2. Double-click **`啟動輔助器.bat`** ("start assistant"). The first run installs the required packages
   (numpy, pillow, mss) automatically, which takes a moment.
3. The assistant's panel docks on the **right** side of the screen; keep the emulator on the **left**.

### The interface is in Chinese
The panel is currently Chinese only. Here is what the buttons mean:

| On screen | Meaning |
|---|---|
| ① 框選畫面範圍 | Select the game area |
| ▶ 開始自動 / ■ 停止自動 | Start / stop auto-play |
| 暫停 / 繼續 | Pause / resume |
| 連闖上限 | Max levels in a row (`0` = unlimited) |
| 最近動作 | Recent actions log |
| 尚未框選範圍 | No game area selected yet |

### How to use
Open the emulator and go into a level first, then:

1. **Click "① 框選畫面範圍"** (select area): the screen dims — drag a box around the whole gem board
   (a bit of extra margin is fine). The assistant remembers which emulator window it is, so **moving the window is
   fine**, but **after resizing the window you must select again**.
2. **Don't turn on auto-play yet — check the preview**: the panel shows what the program sees. The **coloured dot**
   on each gem is the colour it read; the **red circle** is the tube to pick from and the **green circle** is the
   tube to drop into. Make sure the dots match the gems in the game.
3. **Click "▶ 開始自動"** (start auto-play) and answer **"是" (Yes)** in the confirmation box: it then clicks step by step. After a level it dismisses the reward screen and
   presses "Next level".
4. **Press `F8` at any time for an emergency stop** (no need to switch to the panel). You can also use
   "暫停 / 繼續" (pause / resume) or "■ 停止自動" (stop auto-play).

Auto-play is always **off** when the app starts, so it never grabs your mouse unexpectedly.

### Max levels in a row (diamond spending)
Each "Next level" in the game costs **1 diamond**. Set "連闖上限" to `0` for no limit, or to a number — e.g. `5`
stops after 5 levels and waits for you.

### What it never does
- It **never uses items** (undo, restart level, auto-complete, unlock slot).
- When it sees a screen it doesn't understand, can't find a solution, or its click target is covered by another
  window, it **stops and explains why on the panel** instead of clicking blindly.

### FAQ
- **"顏色數量對不上" (colour counts don't add up)**: a gem colour was misread, usually because the area was selected
  during a transition. Select the area again. If it keeps happening, open `palette.json` in the same folder and
  delete any unknown colour entry named like `h123`.
- **"別的程式的視窗……蓋在遊戲畫面上，自動操控已停止" (another window is covering the game, auto-play stopped)**: move or
  minimise whatever window is in front of the emulator (browser, full-screen game, …), then click "▶ 開始自動" again.
- **Stops recognising after you resized the emulator**: click "① 框選畫面範圍" again.
- **Note**: while auto-play is on, the assistant **really moves your mouse and clicks**, so don't use the PC for
  anything else at the same time.
- Settings are saved in `config.json` and `palette.json` next to the program; screenshots taken when it stops are
  saved in the `debug\` folder — attach them if you report a problem.

---

<sub>開發用技術文件見 [`DEVELOPMENT.md`](DEVELOPMENT.md)。<br>
Developer docs (Chinese): [`DEVELOPMENT.md`](DEVELOPMENT.md).</sub>
