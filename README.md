# 健身紀錄

健身完拍下器材和配重片的照片，用 AI（Claude）自動讀出「什麼器材、多少重量」，記成一筆訓練紀錄。
手機用 Safari 開網址、加入主畫面就能用；之後再考慮包成正式 App。

- 網址：https://kencode16.github.io/fitness-log/
- 原始碼：https://github.com/kencode16/fitness-log（公開；裡面只有程式，沒有任何個人紀錄或照片）

## 功能（v1.7.0）

- 新增重訓：拍照或從相簿選，一筆最多 4 張（例如一張拍器材名稱、一張拍配重片插銷）
- AI 辨識照片：自動填器材、部位、重量（kg／lb），並說明它怎麼判斷；結果一定要自己確認再存
- 手動填寫：部位、器材（內建清單＋自己新增）、重量、組數、日期時間、備註
- 先點部位，器材選單就只列那個部位的器材；點「全部」列回全部（v1.1.0）
- 內建 127 台器材：HOIST、Matrix、Hammer Strength 三個品牌＋通用名稱，名稱寫成「中文（品牌 機台英文名）」，選單按品牌分組（v1.2.0）
- 選了器材會顯示「怎麼操作」：示意圖（原創線條圖，30 種動作）、4 點操作要點、YouTube 搜尋連結；常用的 5 台可以直接在 App 裡播挑好的教學影片（要網路）（v1.3.0）
- 示意圖做成動畫（照節奏：用力 2 秒、停 1 秒、慢慢放回 3 秒，可暫停），加「⚠ 常見錯誤」：每種動作 2 個錯誤示範（最容易受傷、效果最差）和出處；v1.4.0 做 30 種動作，v1.7.0 補到重訓 50 種（內建的器材每一台都有，一機兩用的 6 台可以切換兩種動作）、有氧 11 種（另有每種自己的「練多久、阻力怎麼調」）（連續動作，放慢播放）
- 選器材用有縮圖的全螢幕清單：動作縮圖、人體小圖（練到的肌肉塗黃）、「練：…」（v1.5.0 先做 4 種動作，v1.6.0 補到全部 30 種）
- 主畫面三顆大按鈕：「＋ 新增重訓」「＋ 新增有氧」「查看過往紀錄」（v1.7.0；v1.6.0 是兩顆）
- 有氧紀錄（v1.7.0）：跑步機、室外跑步、健走／爬山、飛輪、健身車、室外騎車、划船機、橢圓機、登階機、游泳、跳繩、其他；記時間（必填）、距離、檔位（坡度、速度、阻力）、平均心率、熱量，自動算配速；中途換檔位可以「加一段」
- 查看過往紀錄（v1.6.0）：照項目（重訓：最重紀錄、重量變化折線圖；有氧：最遠、最快、配速／距離／時間／檔位／心率／熱量折線圖、只看同檔位）、月曆（有練的日子標黃）、照日期（全部紀錄一長串）
- 選器材時會顯示「上次同器材的重量和組數」（v1.3.1 起是黃框大字，出現時閃 2 下）
- 修改、刪除（刪除前會確認）
- 備份匯出／匯入（一個 JSON 檔，含照片；不含 API 金鑰）
- 沒網路也能打開、記錄（AI 辨識要網路）

## 第一次使用（iPhone）

1. 用 **Safari** 開上面的網址。
2. 按下方「分享」→「加入主畫面」→「新增」。
3. **之後一律從主畫面的圖示打開。** Safari 和主畫面 App 的資料是分開存的。
4. 要用 AI 辨識：到 App 的「設定」貼上 Claude API 金鑰（見下一節）。不設定也能手動記錄。

## Claude API 金鑰

1. 到 Claude Console（https://platform.claude.com）登入，在帳務頁儲值，建立一把 API 金鑰（`sk-ant-` 開頭）。
2. **建議在 Console 設定每月花費上限**，並為這個工具建立專用的金鑰，不要跟其他用途共用。
3. 在 App 的「設定」貼上金鑰 →「儲存金鑰」→「檢查金鑰」（檢查不收費）。

費用：模型是 Claude Opus 5.5（輸入每百萬 token 4 美元、輸出 20 美元）。每張照片約 2,500 token，加上 AI 思考和回答，估計 1 張照片一次約 0.02～0.04 美元、2 張約 0.03～0.07 美元（約台幣 1～2 元）。App 每次辨識完會依實際用量顯示這次的估算。以上是推算，還沒用真的 API 量過。

金鑰只存在手機上這個 App 裡，不會進備份檔，也不會上傳到 GitHub。

## 備份與還原

- 資料（紀錄、照片）**只存在手機**。刪掉主畫面圖示、換手機、清除 Safari 網站資料，資料都會不見。
- 「設定」→「匯出備份」會跳出分享選單，選「儲存到檔案」或雲端硬碟。超過 7 天沒備份、而且有新紀錄時，首頁會提醒。
- 還原：「設定」→「匯入備份」選那個 JSON 檔。同一筆紀錄以備份檔為準，其他紀錄保留。格式不對的檔案整批不匯入，現有資料不變。
- 匯入後要重新輸入 API 金鑰。

## 開發

### 檔案結構

```
index.html              畫面骨架（含 CSP 安全設定：只能連自己和 api.anthropic.com；影片框只能嵌 youtube-nocookie.com）
css/style.css           樣式（手機優先、深色）
js/app.js               畫面流程（清單、新增／修改、單筆內容、設定）
js/db.js                手機本機資料庫（IndexedDB），寫入都用單一交易
js/ai.js                AI 辨識（Claude API）：提示詞、回傳格式、錯誤訊息
js/image.js             照片縮圖、轉檔
js/backup.js            備份匯出／匯入與檢查
js/equipment.js         內建器材清單、部位、每台的動作類型
js/cardio.js            有氧：項目、欄位檢查、總計、配速、同檔位比較（只計算）
js/history.js           過往紀錄的計算和折線圖（只讀紀錄，不寫）
js/guides.js            操作說明：動作類型→示意圖、操作要點；常用器材的教學影片
illus/                  器材示意圖（SVG，Claude 畫的原創線條圖，一種動作一張）
illus/anim/             動畫示意圖：<動作>.svg 正確動作、<動作>-1／-2.svg 錯誤示範（tools/make_anim.py 產生，不要手改）
illus/thumb/            器材清單的縮圖：靜態示意圖拿掉文字、紅點、箭頭，裁切、加粗（tools/make_thumbs.py 產生，不要手改）
illus/body/             器材清單的人體小圖：正面＋背面，練到的肌肉塗黃（tools/make_body.py 產生，不要手改）
sw.js                   離線快取（Service Worker）
manifest.webmanifest    加入主畫面的設定
icons/                  App 圖示（tools/make_icons.py 產生）
vendor/anthropic-sdk.mjs  Anthropic 官方 SDK 打包檔（npm run build:vendor 產生）＋授權檔
tools/                  打包 SDK、產生圖示、產生動畫示意圖（make_anim.py）的小工具
tools/animkit/          動畫示意圖的程式：core.py 共用核心（節奏、樣式、Scene），其他檔各畫幾種動作（對照表在 make_anim.py 的 OWNERS）
tests/                  自動測試（假的 AI 伺服器＋headless Chrome）
```

### 本機測試

需要：Google Chrome、Anaconda base 的 `python3`（內建 websocket-client、Pillow）。

```bash
python3 -I tests/make_fixtures.py   # 第一次：產生假照片
python3 -I tests/e2e_check.py       # 跑整套，全部 ✓ 才算過
# 比較快：四段分三條同時跑（同時最多 3 個 Chrome），四段都過才算過
python3 -I tests/e2e_check.py --part main --port 9441 &
python3 -I tests/e2e_check.py --part anim --port 9442 &
(python3 -I tests/e2e_check.py --part history --port 9443; python3 -I tests/e2e_check.py --part cardio --port 9444) &
wait
```

看示意圖：`python3 -I tests/illus_sheet.py --port 9471 --out tests/output/illus.png [動作名稱…]`（不給名稱＝全部排成一張圖）。

改動畫：改 `tools/animkit/` 裡那種動作的檔後跑 `python3 -I tools/make_anim.py [動作…]`（例如 `chest_press`，不給＝全部 61 種；會重寫 illus/anim/ 和那幾種動作的靜態圖），再跑 `python3 -I tools/make_thumbs.py [動作…]` 重產縮圖。
人體小圖：要塗黃的部位寫在 `tools/make_body.py` 的 FIGURES，跑 `python3 -I tools/make_body.py`；哪個動作用哪張、練哪裡、出處寫在 js/guides.js 的 `muscles`。新增或刪除圖之後跑 `python3 -I tools/make_sw_assets.py`，把圖列進 sw.js 的離線快取清單（e2e 測試會檢查）。
看各時間點的畫面：`python3 -I tests/anim_frames.py --port 9472 --out tests/output/anim_frames.png [檔名…]`（例如 `seated_row seated_row-1`，不給＝全部）；檢查字有沒有超出畫面或疊在一起：`python3 -I tests/anim_layout.py --port 9473 [檔名…]`（e2e 測試也會跑）。改 core.py 會影響全部 61 種（有氧共用的小工具在 cardio_core.py），要重產全部、逐張看。

手動看畫面：`python3 -I tests/mock_server.py 9431`，瀏覽器開 `http://127.0.0.1:9431/index.html?devapi=/mock-api`（AI 會打到假伺服器，不花錢）。控制假 AI 的回答見 `tests/mock_server.py` 開頭說明。

### 更新 SDK

```bash
npm install --save-dev --save-exact @anthropic-ai/sdk@<版本>
npm run build:vendor
python3 -I tests/e2e_check.py
```

### 改版、上線

1. 改 `js/app.js` 的 `APP_VERSION` 和 `sw.js` 的 `VERSION`（兩個要一樣；測試會檢查）。
2. 跑 `python3 -I tests/e2e_check.py` 全過。
3. commit、打標籤（例如 `git tag -a release-v1.4.0-2026-12-20`，命名照全域規則「版本更新命名規則」），**問過使用者後**再 `git push origin main --tags`。
4. GitHub Pages 約 1～2 分鐘更新；手機打開 App 會出現「有新版本」→「更新」。
5. 舊版：用 git 標籤保留，另外在本機留一份備份資料夾（`../健身工具_備份/<版本>`）。

部署方式：GitHub Pages，main 分支根目錄。

## 文件

- [設計說明.md](設計說明.md)：架構、重要決定與原因、需要理解的關鍵邏輯
- [已知問題.md](已知問題.md)：限制與還沒測的部分
- [未細讀清單.md](未細讀清單.md)
- [進度.md](進度.md)：驗收清單與進度
