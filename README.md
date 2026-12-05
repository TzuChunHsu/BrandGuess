# 眼熟能詳 · 看招牌猜品牌

看店面招牌、品牌配色、廣告詞和 Emoji，打字猜出品牌。分成 **🇹🇼 台灣** 和 **🇺🇸 美國** 兩個地區，品牌完全分開（台灣 511 個、美國 444 個，在兩邊都常見的國際品牌兩邊都有）。可以自己闖關、每天挑戰同一份題目，也能開房間跟朋友對戰。

《耳熟能詳》用耳朵猜歌，這款是它的姊妹作，用眼睛猜品牌。由 **codegi** 製作（small games, big fun.）。遊戲永遠免費，喜歡的話可以到 [codegi 的贊助頁](https://portaly.cc/codegi/support) 自由贊助。意見回饋：[hello@codegi.org](mailto:hello@codegi.org)

## 怎麼玩

**① 選地區 → ② 選模式 → ③ 選玩法**

### 8 種模式

| 模式 | 玩法 |
| --- | --- |
| 🏪 招牌猜猜 | 真的店面照片，**招牌上的字被抹掉、補成招牌底色**（招牌的形狀、光影都還在），照片裁到招牌夠大，一開始就看得清楚。提示照時間出現，揭曉時原圖淡入，字才出現 |
| 🧩 九宮格翻牌 | 同一批去字照片蓋成 9 格，一格一格翻開 |
| 🌫️ 馬賽克招牌 | 去字照片從超粗的馬賽克慢慢變清楚 |
| 🎨 品牌配色 | 只看品牌的顏色組合 |
| 📺 廣告台詞 | 「＿＿＿就是你家」；美國模式用英文廣告詞 |
| 😂 Emoji 謎題 | 用名字的字面意思或諧音出題：✅❌✅🍵 → 可不可、🔝🐸🐸🍗 → 頂呱呱、🙈🍣 → 藏壽司；美國：⭐🦌☕ → Starbucks（Star＋bucks 公鹿）。揭曉時會拆解給你看（題庫在 `tools/emoji-bank.py`） |
| 🕵️ 線索推理 | 類別、國家、招牌商品、配色、字數，一條一條出現 |
| 🎲 綜合挑戰 | 全部混在一起 |

### 每個模式都有三種玩法

| 玩法 | 內容 |
| --- | --- |
| 🧩 主題闖關 | 每關 10 題，答對一半 ⭐、八成 ⭐⭐、全對 ⭐⭐⭐。同一個地區的星星越多，解鎖越多主題（隱藏主題「回憶殺」要 15 顆） |
| ❤️ 生存模式 | 3 條命，越後面越難 |
| ⏱️ 60 秒衝刺 | 60 秒內能答對幾題 |

### 自選難度

模式頁上方可以選難度，三種玩法都適用（每日一招除外），會記住上次的選擇：

| 難度 | 出哪些品牌 | 分數 |
| --- | --- | --- |
| 🎲 不限 | 全部 | ×1 |
| 🌱 入門 | 難度 1–2（最常見的） | ×0.8 |
| 🙂 一般 | 難度 1–3 | ×1 |
| 🔥 進階 | 難度 3–5（冷門一點的） | ×1.25 |

**盡量不重複**：每出一題都會記在玩家自己的瀏覽器（台灣、美國分開記），挑題時先出還沒出過的品牌，整個題庫都出過一輪了，才從最久以前出過的開始再出。生存和衝刺也一樣（在該出的難度裡挑）。同一個品牌有好幾張照片時會輪流出，綜合挑戰也會盡量換一種題型。好友對戰出過的題目也會記下來；每日一招例外，大家同一天都是同一份題目。

每個品牌的難度（`d`，1 最常見～5 最冷門）在 `data/brands.js`。有足夠作答紀錄時，出題順序會再參考全站答對率。主題在某個難度題目不到 5 題時會變淡、不能點。生存和衝刺的最佳紀錄依難度分開記。好友對戰的房主也可以選難度。

另外還有：

- **📅 每日一招**：台灣版、美國版各一份，台灣時間每天換 5 題。有排行榜、連續天數，可以分享 🟩🟨🟥 成績
- **⚔️ 好友對戰**：用 4 碼房號、連結或 QR code 加入，最多 16 人。房主選地區、模式、主題、難度、題數、秒數；可以把一台裝置當大螢幕投到電視
- **📖 品牌圖鑑**：答對過的品牌會收進圖鑑，台灣、美國分開收集

### 計分和讓人停不下來的設計

- **越快越高分**：`1000 × (1 − 已用時間 ÷ 總時間 ÷ 2)`，最後一秒答對也有 500 分
- **連對加成**：連 3 題 ×1.2、連 5 題 ×1.5、連 8 題 ×2，音效一題比一題高
- **黃金題**：不定時出現，分數 ×2（每日一招沒有）
- **提示**：先給字數「□□□」，再給第一個字，每用一次這題分數 −20%
- **差一點！**：答案很接近時會私下提醒，不算錯
- **稀有度**：揭曉時顯示「只有 12% 的人答對這題」
- **對戰**：每題最快答對的人 +200；每題結束有排名升降動畫；最後頒獎台和趣味獎項（⚡閃電手、🔥連擊王、🎯神準、🤡最離譜答案）

### 打字判定

- 全形半形、大小寫、空白標點都不影響：`７－１１`、`seven eleven`、`小七` 都算 7-ELEVEN
- **同音字也算對**：注音打錯字很常見，`全佳`、`清新福全`、`鼎泰風` 都算對（`js/pinyin-map.js`）
- **簡體也算對**：`华硕` = 華碩（`js/s2t-map.js`）
- 英文拼錯一兩個字母算對（`Mcdonals`、`Walmrt`）；美國品牌也接受常見中文名（`沃爾瑪`、`塔可鐘`）
- 多打幾個字也算對（`全家便利商店`）
- 打成「另一個品牌」不會被當成很接近（打 `全聯` 不會說你差一點就是全家）
- 中文輸入法選字時按 Enter 不會誤送出
- 設定裡的「輕鬆模式」會在打字時跳出品牌候選（分數 ×0.8）

### 語音作答

- 輸入框旁邊的 🎤：按一下開始收音，念出品牌名稱就直接判斷，不用打字。單人和對戰都能用（`js/voice.js`）
- 用瀏覽器內建的語音辨識：Android 的 Chrome、iPhone／iPad 的 Safari 可以用（iPhone 要在「設定」打開「聽寫」）；不支援的瀏覽器（例如 Firefox）不會出現按鈕。辨識由瀏覽器交給 Google 或 Apple 處理，遊戲本身不錄音、不存聲音
- 字一出來（還沒講完）就先比對，對了立刻算答對；整句講完還是不對，才算猜錯一次。辨識器給的前 5 個候選都會試，再加上上面的同音字、多講幾個字也算對
- 台灣題目用中文辨識、美國題目用英文辨識；設定裡可以改成美國題目也用中文
- 一題結束就停止收音，下一題開始自動再聽；Chrome 安靜幾秒會自己停，會自動重開。一開就斷、連續三次的話先停下來，按一下 🎤 再繼續
- 開著語音作答時，新題目不會自動彈出鍵盤；要打字還是可以點輸入框

## 招牌照片

- 照片有兩種來源：**Wikimedia Commons** 的自由授權照片（CC BY／CC BY-SA／CC0／公有領域，允許商用和改作），和作者提供、已取得授權的照片（2026-12 分兩批加入 437 張，揭曉時標「授權使用」和來源網站）。沒有授權的網路照片不收，每一張都人工挑過：只要**路邊的店面**，排除百貨公司、商場裡面的專櫃、室內、商品、收據、路人特寫、跟品牌無關的照片
- 招牌上的字先用文字辨識（EasyOCR）找出位置，再一張一張人工修正（`tools/mask-review.json`）。`tools/build-photos.py` 決定要抹的範圍：只挑「字」的像素（和招牌底色差很多的），或整塊文字框；再用 [LaMa](https://github.com/advimman/lama)（Apache-2.0 的補圖模型）照招牌的底色、紋理、光影補起來，所以招牌的形狀還在、字不見了。**不會塗到招牌外面**
- 出題圖會**裁到招牌夠大**（4:3，以主招牌為中心、往下帶一點店面）
- 每張照片有兩個檔：`<key>-q.jpg` 出題用（字已抹掉）、`<key>.jpg` 原圖（揭曉時淡入）。抹不乾淨的照片寧可不用（目前台灣 399 張（334 個品牌）、美國 390 張（344 個品牌），合計 628 個品牌有招牌照）
- 照片放在 `img/tw/`、`img/us/`（最寬 1100px），揭曉時標出作者（或來源網站）、授權和來源頁。這是改作（遮蓋文字），畫面上也有註明
- 玩家看到有問題的照片可以按「🚩 照片怪怪的」：那台裝置以後不會再出現；全站被回報 2 次以上也不會再出

> 不要從 Google 圖片抓圖：那些照片屬於拍攝者，不能隨意放進遊戲。最好的素材是**自己上街拍的招牌**。商標屬於各品牌所有；如果有權利人要求下架，`hello@codegi.org` 收到後請立即處理（我不是律師，以上是務實做法，不是法律意見）。

[2026 年 12 月缺圖核對表](tools/photo-audit-2026-12.csv)記錄每筆附件編號、上架狀態和已採用照片的來源。

### 照片流程（`pipeline` 分支）

找照片和辨識文字是在 GitHub Actions 上跑的（`pipeline` 分支的 `.github/workflows/pipeline.yml` 和 `pipeline/run.py`）：

1. `pipeline/request.json` 寫 `"phase": "candidates"` 和品牌清單 → 推上去就會搜尋 Commons，產生編號的縮圖總表（`pipeline/out/sheets/`）
2. 看總表挑照片，寫成 `"phase": "select"` 和挑中的檔名 → 推上去就會下載 1600px 原圖並做文字辨識（`pipeline/out/full/`）；`"hires"` 清單可以把舊照片換成高解析度
3. 已授權的照片檔也可以直接放進分支（`pipeline/user2/orig/`，來源寫在旁邊的 `sources.csv`），挑選時寫 `"src": "file"` 和 `"path"`，就不用下載
4. 人工修正寫在 `tools/mask-review.json`，再跑 `python3 tools/build-photos.py <pipeline/out> tools/mask-review.json`，產生 `img/` 和 `data/photos.js`。需要 `torch` 和 LaMa 模型檔（說明在 `tools/lama_inpaint.py` 開頭）；沒有的話會退回 OpenCV 補圖，效果差很多
5. LaMa 也可以在 Actions 上跑（CPU 比較多）：`"phase": "lama"`、`"mode": "var"` 做「只抹字」和「整塊補」兩種給人挑（`pipeline/out/var/`）；`"mode": "build"` 照 `mask-review.json`（放在 `pipeline/lama/tools/`）做出最後的照片（`pipeline/out/build/`）

> Openverse（另一個自由授權圖庫）從 GitHub Actions 匿名搜尋會被擋（HTTP 429），要註冊 API key 才能用，所以目前只用 Commons。

### 題目編輯器（`editor.html`）

自己拍的照片用這個加：

1. 左邊選品牌，選照片的地區（台灣／美國）
2. 搜尋 Commons，或貼上自己的照片網址（照片放進 repo 的 `img/` 資料夾，寫 `img/檔名.jpg`）
3. **在照片上拖曳，框住招牌上的字**，會自動塗成旁邊的底色；切到「🎯 焦點」點一下招牌位置
4. 按預覽看三種照片模式的效果，再「＋ 加入題庫」；也可以「＋ 新增品牌」
5. 「玩家投稿」分頁可以看玩家從圖鑑送來的照片
6. 到「匯出」複製內容，取代 `data/custom.js`，commit 後網站就更新

## 線上資料庫（Firebase Realtime Database）

好友對戰、每日排行、答對率、壞圖回報和投稿，用的是免費的 Firebase Realtime Database，只走 REST API（不用 SDK、不用登入）。網址寫在 `js/fb.js` 的 `FB_DEFAULT`，目前先跟《耳熟能詳》共用同一個資料庫，所有資料都放在 `bg/` 底下，不會碰到猜歌的 `rooms` 和 `board`。

**要做的事：到 Firebase 主控台 → Realtime Database → 規則，換成下面這份再按「發布」**（前面兩段是猜歌原本的規則，保留不動）：

```json
{
  "rules": {
    "rooms": {
      "$code": {
        ".read": "$code.matches(/^[A-Z2-9]{4}$/)",
        ".write": "$code.matches(/^[A-Z2-9]{4}$/)"
      }
    },
    "board": {
      ".read": true,
      "$id": {
        ".write": "!data.exists()",
        ".validate": "newData.hasChildren(['n','s','ts']) && newData.child('n').isString() && newData.child('n').val().length <= 20 && newData.child('s').isNumber()"
      }
    },
    "bg": {
      "rooms": {
        "$code": {
          ".read": "$code.matches(/^[A-Z2-9]{4}$/)",
          ".write": "$code.matches(/^[A-Z2-9]{4}$/)"
        }
      },
      "board": {
        ".read": true,
        "$id": {
          ".write": "!data.exists()",
          ".validate": "newData.hasChildren(['n','s','ts']) && newData.child('n').isString() && newData.child('n').val().length <= 20 && newData.child('s').isNumber()"
        }
      },
      "stats": {
        ".read": true,
        "$k": {
          "$f": {
            ".write": "$f === 'n' || $f === 'c'",
            ".validate": "newData.isNumber() && newData.val() === (data.exists() ? data.val() : 0) + 1"
          }
        }
      },
      "bad": {
        ".read": true,
        "$k": {
          ".write": true,
          ".validate": "newData.isNumber() && newData.val() === (data.exists() ? data.val() : 0) + 1"
        }
      },
      "sub": {
        ".read": true,
        "$id": {
          ".write": "!data.exists()",
          ".validate": "newData.hasChildren(['b','u','ts']) && newData.child('u').isString() && newData.child('u').val().length < 500"
        }
      }
    }
  }
}
```

規則沒設好時，對戰頁面會直接提示。

**之後想分開**：免費方案同時連線上限是 100 條，兩款遊戲共用。人多了以後，開一個新的 Firebase 專案、貼上面 `bg` 那段規則（放在最外層 `rules` 底下的 `bg` 裡），再把 `js/fb.js` 的 `FB_DEFAULT` 改成新網址就好。測試時也可以在網址後面加 `?fb=https://你的資料庫網址`。

**流量**：單人模式不會建立長連線，只在每題結束時送一個小請求更新答對率。每日排行的 key 是 `日期_地區_玩家`，只讀當天、當地區的部分。對戰時每台裝置只監聽自己的房間；網路擋住即時串流時會改成每秒查詢一次。

## 上線（GitHub Pages）

repo 的 Settings → Pages → Source 選 `main` 分支、根目錄。純靜態網站，不用建置。想用 `brand.codegi.org` 這種子網域，就在 Pages 設定填自訂網域，DNS 加一筆 CNAME 指到 `tzuchunhsu.github.io`。

## 檔案

| 路徑 | 內容 |
| --- | --- |
| `index.html`、`css/style.css` | 遊戲畫面 |
| `js/app.js` | 畫面切換、單人模式、結算、圖鑑、設定 |
| `js/mp.js` | 好友對戰（房間、同步倒數、聊天式作答、計分、頒獎、房主交接） |
| `js/stage.js` | 每種模式怎麼慢慢揭露（照片＋塗字遮罩、九宮格、馬賽克、文字題） |
| `js/questions.js`、`js/img.js` | 出題、預先載入照片、壞圖名單 |
| `js/match.js` | 答案判定（同音字、簡繁、拼錯、別的品牌） |
| `js/voice.js` | 語音作答（瀏覽器語音辨識、自動開關收音） |
| `js/data.js` | 品牌、地區、主題、模式、出題規劃（先出沒出過的品牌、再出最久以前出過的，由簡單到難，中間插一題喘口氣） |
| `js/fx.js` | 音效（Web Audio 即時合成）、震動、彩帶、跳分數 |
| `js/fb.js`、`js/stats.js` | Firebase REST、伺服器時鐘、答對率、排行、投稿 |
| `data/brands.js` | 品牌資料庫（地區、別名、配色、台灣版／美國版廣告詞、Emoji、冷知識） |
| `data/themes.js` | 地區、主題（解鎖條件）、8 種模式 |
| `data/photos.js`、`img/` | 招牌照片和塗字範圍（tools/build-photos.py 產生） |
| `data/custom.js` | 自訂照片和品牌（editor.html 匯出） |
| `editor.html`、`js/editor.js` | 題目編輯器 |
| `tools/` | 產生拼音表、簡繁對照表、招牌照片資料的小工具 |
| `tests/` | 自動測試 |

### 新增品牌

直接編輯 `data/brands.js`（每個欄位的意思寫在檔案最上面），或用編輯器的「＋ 新增品牌」。別名不用列同音錯字和簡體，系統會自己處理。

還沒進遊戲、等照片的品牌放在 `tools/new-brands.json`（2026-12 的擴充清單在 `tools/brands-2026-12.txt`）。有照片後用 `python3 tools/add-brands.py <id …>` 加進 `data/brands.js`。

## 測試

用 Playwright 開 Chrome，搭配假的 Firebase（`tests/fake_firebase.py`，規則和真的一樣）和假的 Commons 圖庫：

```bash
pip install playwright pillow
python3 tests/run_single.py   # 單人：地區切換、8 種模式、塗字照片、提示、跳過、星星、解鎖、每日一招、生存、衝刺
python3 tests/run_mp.py       # 對戰：三人開房、地區和模式設定、同步、計分、聊天防洩題、頒獎、大螢幕、房主交接
python3 tests/run_editor.py   # 編輯器：載入照片、拖曳塗字、取色、匯出，遊戲讀得到自訂照片
python3 tests/run_voice.py    # 語音作答：按鈕只在支援的瀏覽器出現、中英文辨識、講到一半就判對、候選結果、題目之間自動停和重開、權限被拒、對戰
python3 tests/run_repeat.py   # 不重複：整個題庫出完一輪才重複、同主題下一局不重複、生存先出沒看過的、照片輪流、題型輪流、對戰也記錄、每日一招不受影響
python3 tests/run_levels.py   # 難度：四種難度的題庫大小、主題闖關和生存只出該難度、分數倍率、紀錄分開、每日一招不受影響
```
