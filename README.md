# 寶石排序輔助器 · 使用說明 / Gem Sort Assistant · User Guide

[中文](#中文) · [English](#english)

### ⬇️ 下載 / Download

目前提供原始碼版（需要先裝 Python）：按本頁上方綠色的 **「Code」→「Download ZIP」**。<br>
Source version for now (Python required): click the green **"Code" → "Download ZIP"** at the top of this page.

> ⚠️ **在 BlueStacks 5 上測試過；雷電模擬器（LDPlayer 14）中英文版遊戲都實際闖關過。 / Tested on BlueStacks 5; LDPlayer 14 tested with real levels in both the English and Chinese game.**

---

## 中文

### 這是什麼
一個 Windows 小程式：盯著電腦螢幕上「寶石排序」（寶石歸位）小遊戲的畫面，自動認出每根管子裡有哪些寶石，
算出解法。可以只看它的建議，也可以讓它**自己點**，過關後還會自動按「下一關」連闖。

### ⚠️ 一定要在電腦上用模擬器玩
遊戲必須開在**同一台電腦**的 Android 模擬器裡。**在 BlueStacks 5 上測試過；雷電模擬器（LDPlayer 9／14）也支援**（見下面「用雷電模擬器」）；MuMu 等其他模擬器沒有測試。
**在手機上直接玩的話，輔助器看不到畫面。**

面板右上角的「English」可以切成英文介面（會記住；再按「中文」切回來）。

輔助器有兩種操控方式（面板最下面的「操控」按鈕切換）：
- **背景 adb（預設）**：透過模擬器的 ADB 截圖和點擊，**不搶你的滑鼠**；模擬器被別的視窗蓋住、甚至縮到最小都照跑。需要先在模擬器打開 ADB（見下一段；雷電見「用雷電模擬器」）。
  *背景模式已在雷電 14 上實際跑過：中文版遊戲第 1～20 關、英文版遊戲第 1～3 關都自動過關（2026-12-17）。*
- **前景滑鼠**：截取電腦螢幕、用滑鼠點。要先「① 框選畫面範圍」，模擬器視窗要**看得到、不能被擋住**。

### 在 BlueStacks 打開 ADB（背景模式需要，只要做一次）
兩種方法擇一：

**方法 A：按面板最下面的「開啟 ADB」（最簡單）**
- 已經是開的會直接告訴你。
- 還沒開的話：BlueStacks 開著時會先問你（**模擬器裡正在玩的東西會被關掉**），確定後輔助器會
  關閉 BlueStacks → 把 `C:\ProgramData\BlueStacks_nxt\bluestacks.conf` 裡的 `bst.enable_adb_access` 改成 `"1"`（改之前自動備份成 `bluestacks.conf.bak-時間`）→ 重新開啟模擬器。
- 只改那一行，其他設定都不動；想還原就在 BlueStacks 關著時把備份檔改回 `bluestacks.conf`。

**方法 B：自己在 BlueStacks 裡開**
1. 打開 BlueStacks，點右側工具列的**齒輪「設定」**。
2. 左邊選 **「進階」**。
3. 打開 **「Android 偵錯橋（ADB）」** 開關。下面會顯示位址，例如 `127.0.0.1:5555`。
4. 按 **「儲存變更」**，照提示重新啟動 BlueStacks。
5. ADB 開關是**所有多開共用**的（打開一次，每個實例都有）；每個實例有自己的位址（「1」＝`5555`、「2」＝`5565`…），輔助器預設連 `127.0.0.1:5555`。

不用另外安裝 adb：輔助器會自動使用 BlueStacks 附的 `HD-Adb.exe`。預設連 `127.0.0.1:5555`，連不上時會自動找開著 ADB 的那一台。

### 用雷電模擬器（LDPlayer 9／14）
雷電也可以用，ADB 的開法跟 BlueStacks 不一樣，二選一：
- **按面板的「開啟 ADB」**（BlueStacks 沒開、只開雷電時，按下去就是處理雷電）：輔助器會關掉那台雷電 → 把 `vms\config\leidian<編號>.config` 裡的 `basicSettings.adbDebug` 改成 `1`（改之前自動備份成 `.bak-時間`）→ 重新開啟。**那台雷電裡正在玩的東西會被關掉**，其他雷電多開不受影響。
- **自己開**：雷電右邊工具列 **⚙ 設定 → 其他設定 → ADB 調試**，選 **「開啟本地連接」** → 儲存 → 重開雷電。

位址：第 1 台是 **`127.0.0.2:5555`**（多開的第 2 台 `127.0.0.2:5557`、第 3 台 `5559`…）。故意用 `127.0.0.2`，是為了跟 BlueStacks「1」的 `127.0.0.1:5555` 錯開——兩個模擬器同時開也不會連錯台；只開雷電時，預設的 `127.0.0.1:5555` 也連得到它。解析度用 16:9（1280×720 或 1600×900）。沒裝 Platform-Tools／BlueStacks 也不用另外裝 adb，會用雷電附的 `adb.exe`。
> 雷電 14 上已實測：打開 ADB、連線、截圖、觸控格式，中文版、英文版遊戲都實際自動闖關過。雷電打開「本地連接」後 ADB 埠會開在整台電腦上，在公共 Wi-Fi 等不信任的網路上，用完可以把 ADB 調試關掉。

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

1. **背景 adb 模式（預設）不用框選**，直接看第 2 步。
   用**前景滑鼠**模式時，按「① 框選畫面範圍」：畫面會變暗，用滑鼠拖一個框，把整個寶石盤面框進去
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

### 更新
按面板上的 **「檢查更新」**：有新版會列出更新內容，按「是」就自動下載、安裝並重新開啟。你的設定（`config.json`）和紀錄都會保留；新版開好後，舊版（被換掉的舊檔、新版已經不用的檔）會自動刪除；萬一更新沒做完，舊檔會留在 `backup\update_…\` 裡不刪。輔助器執行中不能更新，要先停止。
- 用 `git clone` 下載的：用 git 更新到 GitHub 最新版（本機改過程式檔就不會自動更新，會告訴你原因）
- 用 **Download ZIP** 下載的：GitHub 上版本號比較新時，下載最新的原始碼蓋過去
- 需要網路連到 GitHub。

### 它不會做的事
- **不使用任何道具**（撤銷、重置關卡、一鍵通關、解鎖空匣）。
- 遇到看不懂的畫面、找不到解、點擊位置被別的視窗擋住時，會**停手並在面板上寫原因**，不會亂點。

### 常見問題
- **「顏色數量對不上」**：有寶石顏色認錯了，通常是框選時剛好在轉場畫面。重新框選一次。
  如果還是一樣，打開同資料夾的 `palette.json`，刪掉名字像 `h123` 這種不認識的顏色那一項。
- **「別的程式的視窗……蓋在遊戲畫面上，自動操控已停止」**：把擋在模擬器前面的視窗（瀏覽器、全螢幕遊戲等）移開或縮小，再按一次「▶ 開始自動」。
- **改了模擬器視窗大小後就認不得**：重新按「① 框選畫面範圍」。
- **注意**：用**前景滑鼠**模式開自動時，輔助器會**真的移動你的滑鼠去點**，這段時間請不要同時用電腦做別的事。背景 adb 模式不會動到滑鼠。
- **背景模式說連不到模擬器**：確認模擬器（BlueStacks 或雷電）有開，而且照上面的步驟打開了 ADB。
- **其他模擬器（MuMu、夜神）可以嗎？** 沒有測試過（雷電可以，見上面）。輔助器會試著連這些模擬器常用的 ADB 位址；有些模擬器縮到最小時會暫停畫面，背景模式就看不到東西。
- 設定存在同資料夾的 `config.json`、`palette.json`；停手時的截圖存在 `debug\` 資料夾，回報問題時可以附上。

---

## English

### What is this
A small Windows program that watches the **Gem Sort** puzzle game on your PC screen, recognises the gems in every
tube and works out a solution. You can just follow its suggestions, or let it **click for you** — after each level
it can also press "Next level" automatically and keep going.

### ⚠️ You must play in an emulator on your PC
The game has to run in an Android emulator on the **same PC**. **Tested on BlueStacks 5; LDPlayer (9 / 14) is supported too** (see “Using LDPlayer” below); MuMu and others are untested.
**If you play on your phone, the assistant cannot see the game.**

**First, switch the panel to English:** press the **“English”** button at the top-right of the panel. It remembers your choice (press “中文” to switch back).

There are two control modes (switch with the **“Mode”** button at the bottom of the panel):
- **Background ADB (default, “Mode: ADB”)**: screenshots and taps go through the emulator's ADB, so it **never touches your mouse**
  and keeps working when the emulator is covered or even minimised. Enable ADB in the emulator first (next section; for LDPlayer see “Using LDPlayer”).
  *Background mode has been run in the live game on LDPlayer 14: levels 1–20 of the Chinese game and 1–3 of the English game all cleared automatically (2026-12-17).*
- **Foreground mouse (“Mode: mouse”)**: captures your PC screen and clicks with the mouse. Select the area with “① Select area” first, and keep the emulator window **visible and not covered**.

### Enable ADB in BlueStacks (needed for background mode, once)
Pick one:

**Option A: press “Turn on ADB” at the bottom of the panel (easiest)**
- If ADB is already on, it just tells you.
- Otherwise, if BlueStacks is running it asks first (**whatever is running in the emulator will be closed**), then it
  closes BlueStacks → sets `bst.enable_adb_access` to `"1"` in `C:\ProgramData\BlueStacks_nxt\bluestacks.conf` (backed up first as `bluestacks.conf.bak-<time>`) → starts the emulator again.
- Only that one line changes. To undo, close BlueStacks and rename the backup back to `bluestacks.conf`.

**Option B: turn it on in BlueStacks yourself**
1. Open BlueStacks and click the **gear icon (Settings)** on the right-hand toolbar.
2. Choose **Advanced** on the left.
3. Turn on **Android Debug Bridge (ADB)**. An address is shown below it, e.g. `127.0.0.1:5555`.
4. Click **Save changes** and restart BlueStacks when asked.
5. The ADB switch is **shared by all instances** (turn it on once). Each instance has its own address (“1” = `5555`, “2” = `5565`, …); the assistant connects to `127.0.0.1:5555` by default.

No separate adb install is needed: the assistant uses the `HD-Adb.exe` that comes with BlueStacks. It connects to `127.0.0.1:5555` by default and falls back to whichever emulator has ADB running.

### Using LDPlayer (LDPlayer 9 / 14)
LDPlayer works too. Its ADB switch is different from BlueStacks'; pick one:
- **Press “Turn on ADB” on the panel** (with BlueStacks closed and only LDPlayer running, the button works on LDPlayer): the app closes that LDPlayer instance → sets `basicSettings.adbDebug` to `1` in `vms\config\leidian<number>.config` (backed up first as `.bak-<time>`) → starts it again. **Whatever is running in that instance will be closed**; other LDPlayer instances are not touched.
- **Do it yourself**: LDPlayer right toolbar **⚙ Settings → Other settings → ADB debugging**, choose **“Open local connection”** → save → restart LDPlayer.

Address: the first instance is **`127.0.0.2:5555`** (second `127.0.0.2:5557`, third `5559`, …). `127.0.0.2` is used on purpose so it never collides with BlueStacks “1” at `127.0.0.1:5555` – both emulators can run at the same time; with only LDPlayer running, the default `127.0.0.1:5555` reaches it too. Use a 16:9 resolution (1280×720 or 1600×900). No separate adb install needed: without Platform-Tools/BlueStacks it uses LDPlayer's own `adb.exe`.
> Tested on LDPlayer 14: turning ADB on, connecting, screenshots and the touch format, plus real auto-played levels in both the English and Chinese game. With “local connection” on, LDPlayer opens its ADB port on the whole PC; on untrusted networks (public Wi-Fi) you can turn ADB debugging off when you're done.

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

### English interface
The panel opens in Chinese the first time. Press **“English”** at its top-right to switch; it remembers the choice.
The buttons, in case you need them before switching:

| Chinese | English | Meaning |
|---|---|---|
| English / 中文 | | Switch the interface language |
| 操控：背景 adb / 操控：前景滑鼠 | Mode: ADB / Mode: mouse | Control mode: background ADB / foreground mouse (click to switch) |
| 開啟 ADB | Turn on ADB | Turn on ADB in BlueStacks or LDPlayer (see “Enable ADB” above) |
| ① 框選畫面範圍 | ① Select area | Select the game area (foreground mode only) |
| ▶ 開始自動 / ■ 停止自動 | ▶ Start auto / ■ Stop auto | Start / stop auto-play |
| 暫停 / 繼續 | Pause / Resume | Pause / resume |
| 連闖上限 | Level limit | Max levels in a row (`0` = unlimited) |

### How to use
Open the emulator and go into a level first, then:

1. **Background ADB mode (default) needs no area selection** — go to step 2.
   In **foreground mouse** mode, click “① Select area”: the screen dims — drag a box around the whole gem board
   (a bit of extra margin is fine). The assistant remembers which emulator window it is, so **moving the window is
   fine**, but **after resizing the window you must select again**.
2. **Don't turn on auto-play yet — check the preview**: the panel shows what the program sees. The **coloured dot**
   on each gem is the colour it read; the **red circle** is the tube to pick from and the **green circle** is the
   tube to drop into. Make sure the dots match the gems in the game.
3. **Click “▶ Start auto”** and answer **Yes** in the confirmation box: it then clicks step by step. After a level it dismisses the reward screen and
   presses "Next level".
4. **Press `F8` at any time for an emergency stop** (no need to switch to the panel). You can also use
   “Pause / Resume” or “■ Stop auto”.

Auto-play is always **off** when the app starts, so it never grabs your mouse unexpectedly.

### Max levels in a row (diamond spending)
Each "Next level" in the game costs **1 diamond**. Set “Level limit” to `0` for no limit, or to a number — e.g. `5`
stops after 5 levels and waits for you.

### Updating
Press **“Check for updates”** on the panel. If there is a new version it shows what's new; answer Yes and it downloads, installs and restarts by itself. Your settings (`config.json`) and logs are kept; Once the new version is running, the old version (replaced files and files the new version no longer uses) is deleted automatically; if an update doesn't finish, the old files stay in `backup\update_…\`. Stop the assistant before updating.
- Downloaded with `git clone`: updates with git to the latest GitHub version (if you changed program files it won't, and tells you why)
- Downloaded with **Download ZIP**: when GitHub has a newer version number, it downloads the latest source over it
- Needs an internet connection to GitHub.

### What it never does
- It **never uses items** (undo, restart level, auto-complete, unlock slot).
- When it sees a screen it doesn't understand, can't find a solution, or its click target is covered by another
  window, it **stops and explains why on the panel** instead of clicking blindly.

### FAQ
- **“Colour counts don't add up”**: a gem colour was misread, usually because the area was selected
  during a transition. Select the area again. If it keeps happening, open `palette.json` in the same folder and
  delete any unknown colour entry named like `h123`.
- **“Another program's window … is covering the game screen, auto-play stopped”**: move or
  minimise whatever window is in front of the emulator (browser, full-screen game, …), then click “▶ Start auto” again.
- **Stops recognising after you resized the emulator**: click “① Select area” again.
- **Note**: in **foreground mouse** mode the assistant **really moves your mouse and clicks**, so don't use the PC for
  anything else at the same time. Background ADB mode never touches the mouse.
- **Background mode can't connect to the emulator**: make sure the emulator (BlueStacks or LDPlayer) is running and ADB is enabled (steps above).
- **Other emulators (MuMu, Nox)?** Not tested (LDPlayer works, see above). The assistant tries their usual ADB addresses; some emulators pause rendering when minimised, which breaks background mode.
- Settings are saved in `config.json` and `palette.json` next to the program; screenshots taken when it stops are
  saved in the `debug\` folder — attach them if you report a problem.

---

<sub>開發用技術文件見 [`DEVELOPMENT.md`](DEVELOPMENT.md)。<br>
Developer docs (Chinese): [`DEVELOPMENT.md`](DEVELOPMENT.md).</sub>
