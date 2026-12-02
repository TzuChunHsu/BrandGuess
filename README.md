# 眼熟能詳 · 看招牌猜品牌

看招牌、店面、logo、配色和廣告詞，打字猜出品牌。收錄 191 個品牌、13 個主題，台灣人熟悉的品牌為主。可以自己闖關、每天挑戰同一份題目，也能開房間跟朋友比誰眼力好。

《耳熟能詳》用耳朵猜歌，這款是它的姊妹作，用眼睛猜品牌。由 **codegi** 製作（small games, big fun.）。遊戲永遠免費，喜歡的話可以到 [codegi 的贊助頁](https://portaly.cc/codegi/support) 自由贊助。意見回饋：[hello@codegi.org](mailto:hello@codegi.org)

## 玩法

| 模式 | 內容 |
| --- | --- |
| 🧩 主題闖關 | 每個主題 10 題，答對 5 題 ⭐、8 題 ⭐⭐、全對 ⭐⭐⭐。星星越多，解鎖的主題越多（隱藏主題「回憶殺」要 20 顆） |
| 📅 每日一招 | 台灣時間每天換 5 題，全台同一份。有排行榜、連續天數，可以把 🟩🟨🟥 成績分享出去 |
| ❤️ 生存模式 | 3 條命，越後面越難，看能撐幾題 |
| ⏱️ 60 秒衝刺 | 60 秒內能答對幾題 |
| ⚔️ 好友對戰 | 開房間後用 4 碼房號、邀請連結或 QR code 加入，最多 16 人。房主的裝置可以當大螢幕（投到電視），大家用手機作答 |
| 📖 品牌圖鑑 | 答對過的品牌會收進圖鑑，點開看冷知識和廣告詞 |

### 題型

| 題型 | 怎麼揭露 | 素材 |
| --- | --- | --- |
| 🔍 特寫拉遠 | 從招牌某個角落放大開始，慢慢拉遠 | 店面照片或 logo |
| 🧩 九宮格翻牌 | 9 格蓋住，每隔一段時間翻開一格 | 店面照片或 logo |
| 🌫️ 馬賽克 | 從很粗的馬賽克慢慢變清楚 | 店面照片或 logo |
| 👤 Logo 剪影 | 先只看到黑色輪廓，後來才上色 | 透明背景 logo |
| 🎨 色票 | 只看品牌配色 | 不用圖（程式畫） |
| 📺 廣告詞 | 「＿＿＿就是你家」 | 不用圖 |
| 😂 Emoji 謎題 | 🍔👑 → 漢堡王 | 不用圖 |
| 🕵️ 線索 | 類別、國家、招牌商品、配色、字數，一條一條出現 | 不用圖 |

找不到圖片時會自動改出文字題，不會卡住。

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
- 英文拼錯一兩個字母算對（`Mcdonals`、`lawsen`）
- 多打幾個字也算對（`全家便利商店`）
- 打成「另一個品牌」不會被當成很接近（打 `全聯` 不會說你差一點就是全家）
- 中文輸入法選字時按 Enter 不會誤送出
- 設定裡的「輕鬆模式」會在打字時跳出品牌候選（分數 ×0.8）

## 圖片從哪來

1. **`data/custom.js` 裡自己挑好的圖**（會優先出現）：用 `editor.html` 產生
2. **Wikimedia Commons**：遊戲在玩家的瀏覽器裡即時搜尋自由授權的店面照片和 logo，揭曉時顯示作者和授權，結果在本機快取 7 天。只請求 Commons 規定的標準縮圖寬度（照片 960px、logo 500px）

玩家看到有問題的圖片可以按「🚩 圖片怪怪的」：那台裝置以後不會再出現；全站被回報 2 次以上的圖片也不會再出。

> 不要從 Google 圖片抓圖：那些照片屬於拍攝者，不能隨意放進遊戲。最好的素材是**自己上街拍的招牌**。商標屬於各品牌所有；如果有權利人要求下架，`hello@codegi.org` 收到後請立即處理（我不是律師，以上是務實做法，不是法律意見）。

### 題目編輯器（`editor.html`）

1. 左邊選品牌，按「🔍 Commons 店面照片」或「logo」搜尋，挑一張好的
2. 或貼上自己的圖片網址：照片放進 repo 的 `img/` 資料夾，寫 `img/檔名.jpg`
3. 點圖片設定「特寫拉遠」的焦點（點在招牌上最好），按預覽看效果
4. 「＋ 加入題目」；也可以「＋ 新增品牌」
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

**流量**：單人模式不會建立長連線，只在每題結束時送一個小請求更新答對率。對戰時每台裝置只監聽自己的房間；網路擋住即時串流時會改成每秒查詢一次。

## 上線（GitHub Pages）

repo 的 Settings → Pages → Source 選 `main` 分支、根目錄。純靜態網站，不用建置。想用 `brand.codegi.org` 這種子網域，就在 Pages 設定填自訂網域，DNS 加一筆 CNAME 指到 `tzuchunhsu.github.io`。

## 檔案

| 路徑 | 內容 |
| --- | --- |
| `index.html`、`css/style.css` | 遊戲畫面 |
| `js/app.js` | 畫面切換、單人模式、結算、圖鑑、設定 |
| `js/mp.js` | 好友對戰（房間、同步倒數、聊天式作答、計分、頒獎、房主交接） |
| `js/stage.js` | 每種題型怎麼慢慢揭露 |
| `js/questions.js`、`js/img.js` | 出題、找圖（自訂圖 → Commons）、預先載入、壞圖名單 |
| `js/match.js` | 答案判定（同音字、簡繁、拼錯、別的品牌） |
| `js/data.js` | 品牌、主題、出題規劃（優先出還沒收進圖鑑的品牌，由簡單到難，中間插一題喘口氣） |
| `js/fx.js` | 音效（Web Audio 即時合成）、震動、彩帶、跳分數 |
| `js/fb.js`、`js/stats.js` | Firebase REST、伺服器時鐘、答對率、排行、投稿 |
| `data/brands.js` | 品牌資料庫（別名、配色、廣告詞、Emoji、冷知識、Commons 搜尋字串） |
| `data/themes.js` | 主題格和解鎖條件 |
| `data/custom.js` | 自訂題目和品牌（editor.html 匯出） |
| `editor.html`、`js/editor.js` | 題目編輯器 |
| `tools/` | 產生拼音表和簡繁對照表的小工具 |
| `tests/` | 自動測試 |

### 新增品牌

直接編輯 `data/brands.js`（每個欄位的意思寫在檔案最上面），或用編輯器的「＋ 新增品牌」。別名不用列同音錯字和簡體，系統會自己處理。

## 測試

用 Playwright 開 Chrome，搭配假的 Firebase（`tests/fake_firebase.py`，規則和真的一樣）和假的 Commons 圖庫：

```bash
pip install playwright pillow
python3 tests/run_single.py   # 單人：所有題型、提示、跳過、星星、解鎖、每日一招、生存、衝刺、輕鬆模式
python3 tests/run_mp.py       # 對戰：三人開房、加入、同步、計分、聊天防洩題、頒獎、大螢幕、房主交接
python3 tests/run_editor.py   # 編輯器：搜尋、設焦點、匯出，遊戲優先用自訂題目
```
