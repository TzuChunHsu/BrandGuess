"""Emoji 題庫：每題都要「看得出來」— 用品牌名字的字面意思、諧音、或大家都認得的招牌特徵。
    python3 tools/emoji-bank.py     → 改寫 data/brands.js 的 e / ex（台灣版）、eu / exu（美國版）
e  = 題目，ex = 揭曉時的解說（拆字／諧音）
在美國區出題時用 eu / exu；中文諧音題在美國區不出（eu 設成空字串）
不在這份清單裡的品牌不出 Emoji 題（之前那些看不出來的題目都拿掉了）
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 台灣（中文）版：(題目, 解說)
TW = {
    # 超商・量販
    '711': ('🕖➡️🕚', '早上 7 點開到晚上 11 點＝7-ELEVEN 名字的由來'),
    'fami': ('💯👨‍👩‍👧‍👦🏠', '全（💯）家（一家人 🏠）'),
    'hilife': ('👋❤️', 'Hi（👋）＋Life，招牌上就是一顆大紅心'),
    'okmart': ('👌🏪', 'OK（👌）＋超商'),
    'px': ('💯🔗🛒', '全（💯）聯（連在一起 🔗）＋超市'),
    'carrefour': ('🏠😄🍀', '家（🏠）樂（😄）福（🍀）'),
    'costco': ('👍🏙️➕', '好（👍）市（🏙️）多（➕）'),
    'xiaobei': ('🤏🧭💯📦', '小（🤏）北（🧭）百（💯）貨（📦）'),
    'songqing': ('🌲💚🛒', '松（🌲）青（💚）超市'),
    'aimai': ('❤️🛒', '愛（❤️）買（🛒）'),
    # 手搖飲
    '50lan': ('5️⃣0️⃣⛰️🌫️', '50＋嵐（山裡的霧氣 ⛰️🌫️）'),
    'qingxin': ('💧❤️🍀💯', '清（💧）心（❤️）福（🍀）全（💯）'),
    'milksha': ('🥛☀️', 'Milk（迷客 🥛）＋夏（☀️）＝Milksha'),
    'kebuke': ('✅❌✅🍵', '可（✅）不（❌）可（✅）＋紅茶'),
    'coco': ('🥥🥥✅', 'CoCo（椰子 🥥🥥）＋都可（✅）'),
    'dayungs': ('🔝🏡👦', '大（🔝）苑（院子 🏡）子（👦）'),
    'truedan': ('⚪🔥💊', '珍（珍珠 ⚪）煮（🔥）丹（仙丹 💊）'),
    'tptea': ('🍵🍲👥', '茶＋湯（🍲）＋會（聚會 👥）'),
    'chunshui': ('🌸💧🏛️', '春（🌸）水（💧）堂（🏛️）'),
    'gongcha': ('👑🍵', '貢茶＝進貢給皇帝（👑）的茶'),
    'chatime': ('🌅🍵', '日出（🌅）＋茶'),
    'yifang': ('1️⃣🌸🍍', '一（1️⃣）芳（花香 🌸）＋水果茶'),
    'guiji': ('🐢📝', '龜（🐢）記（📝）'),
    'wootea': ('5️⃣🌳🏷️', '五（5️⃣）桐（梧桐樹 🌳）號（🏷️）'),
    'nap5': ('😴5️⃣⏰', '再睡（😴）5 分鐘（5️⃣⏰）'),
    'molam': ('🍵🪄✋', '茶之魔（🪄）手（✋）'),
    'xianchadao': ('🍃🍵🛣️', '鮮（🍃）茶＋道（🛣️）'),
    'dontyell': ('🙅😱🫵', '不要（🙅）尖叫（😱）對我（🫵）'),
    'manbull': ('💪🐂😩', '蠻（💪）牛（🐂）＋「你累了嗎？」（😩）'),
    # 速食・餐廳
    'mcd': ('🤡🍟', '麥當勞叔叔（🤡）＋薯條'),
    'kfc': ('👴🏻🍗', '上校爺爺（👴🏻）＋炸雞'),
    'mos': ('🍙🍔', '用米飯做的「米漢堡」是招牌'),
    'bk': ('🍔👑', '漢堡（🍔）王（👑）'),
    'tkk': ('🔝🐸🐸🍗', '頂（🔝）呱呱（青蛙叫 🐸🐸）＋炸雞'),
    'pizzahut': ('💯🏆🍕', '必（💯）勝（🏆）客＋披薩'),
    'dominos': ('🎲🍕🛵', '骨牌（🎲）Logo＋外送披薩'),
    'subway': ('🚇🥪', 'Subway＝地鐵（🚇）＋潛艇堡'),
    'dtf': ('🥟1️⃣8️⃣', '小籠包每顆捏 18 摺'),
    'bafang': ('8️⃣🧭☁️', '八方（8 個方向 🧭）雲（☁️）集'),
    'sihai': ('4️⃣🌊🏊🐉', '四（4️⃣）海（🌊）遊（🏊）龍（🐉）'),
    'sushiexp': ('🏁🐟🍣', '爭（搶第一 🏁）鮮（🐟）＋迴轉壽司'),
    'thaitown': ('🇹🇭🧱🏯', '泰式料理＋瓦（🧱）城（🏯）'),
    'saizeriya': ('🇮🇹🍝💲', '超平價的義大利（🇮🇹）麵（🍝）'),
    'yoshinoya': ('🍀🌾🏠🐮', '吉（🍀）野（🌾）家（🏠）＋牛丼'),
    'sukiya': ('❤️🏠🐮🍚', 'すき（好き＝喜歡 ❤️）家（🏠）＋牛丼'),
    'ichiran': ('1️⃣🌺🍜', '一（1️⃣）蘭（🌺）拉麵'),
    'meiermei': ('😍➕😍🍳', '美而美（兩個美 😍）＋早餐'),
    'mwd': ('🌾😋⛰️', '麥（🌾）味（😋）登（⛰️）'),
    'huxuzhang': ('🧔🍚', '鬍鬚（🧔）張＋滷肉飯'),
    'dandan': ('💊💊🍔', '丹丹（兩顆仙丹 💊💊）漢堡'),
    'jiguang': ('👃👃🐔', '香香（👃👃）雞（🐔）'),
    'eatogether': ('😋🍽️👼☁️', '饗食（吃到飽 🍽️）＋天堂（👼☁️）'),
    'haidilao': ('🌊⬇️🥢', '海（🌊）底（⬇️）撈（用筷子撈 🥢）'),
    'shiergo': ('🪨2️⃣🍲', '石（🪨）二（2️⃣）鍋（🍲）'),
    'kurasushi': ('🙈🍣', '藏（躲起來 🙈）壽司（🍣）'),
    'tenhoyun': ('➕👍🍀', '添（➕）好（👍）運（🍀）'),
    # 咖啡・甜點
    'starbucks': ('⭐🧜‍♀️☕', '星（⭐）＋美人魚 Logo（🧜‍♀️）'),
    '85c': ('8️⃣5️⃣🌡️☕', '85 度（🌡️）是咖啡最好喝的溫度'),
    'mrbrown': ('🟤👨☕', 'Mr.（👨）Brown（棕色 🟤）＝伯朗'),
    'misterdonut': ('👨🍩', 'Mister（👨）＋Donut（🍩）'),
    'citycafe': ('🏙️☕', 'City（🏙️）＋Café（☕）'),
    # 藥妝・生活
    'cosmed': ('💪✅💄', '康（健康 💪）是（✅）美（💄）'),
    'muji': ('❌🖨️👍📦', '無（❌）印（🖨️）良（👍）品（📦）'),
    'ikea': ('👁️🔑🅰️', 'Eye（👁️）＋Key（🔑）＋A＝IKEA'),
    'testrite': ('💪🏠🔨', '特力（💪）屋（🏠）＋居家修繕'),
    'greattree': ('🌳💊', '大樹（🌳）藥局（💊）'),
    'formosaopt': ('🏝️👓', '寶島（🏝️）眼鏡（👓）'),
    'kobayashi': ('🤏🌳🌳👓', '小（🤏）林（兩棵樹 🌳🌳）眼鏡（👓）'),
    'guaiguai': ('😇😇🌽', '乖乖（😇😇）＋玉米點心'),
    'paolyta': ('🛡️💪🅱️', '保（🛡️）力（💪）達 B（🅱️）'),
    'sisi': ('🤧💊✌️', '感冒用斯斯，「斯斯有兩種」（✌️）'),
    'duoheshui': ('➕🥤💧', '多（➕）喝（🥤）水（💧）'),
    'donki': ('🐧🛒', '藍色企鵝吉祥物（🐧）＋購物'),
    'wantwant': ('🐶🐶', '狗叫聲「汪汪」＝旺旺'),
    'heysong': ('⚫🌲🥤', '黑（⚫）松（🌲）汽水'),
    # 3C・App
    'apple': ('🍎💻', '蘋果（🍎）＋電腦'),
    'samsung': ('3️⃣⭐', '三（3️⃣）星（⭐）— Samsung 在韓文就是「三星」'),
    'xiaomi': ('🤏🍚', '小（🤏）米（🍚）'),
    'microsoft': ('🪟💻', 'Windows（視窗 🪟）'),
    'line': ('🐻🐰💬', '熊大（🐻）和兔兔（🐰）＋聊天'),
    'youtube': ('🫵📺▶️', 'You（🫵）＋Tube（舊電視 📺）'),
    'facebook': ('🙂📖', 'Face（🙂）＋Book（📖）'),
    'instagram': ('📷📨', 'Insta（拍立得相機 📷）＋gram（電報 📨）'),
    'netflix': ('🥅🎞️🍿', 'Net（網 🥅）＋Flix（電影 🎞️）'),
    'foodpanda': ('🐼🛵', '熊貓（🐼）外送（🛵）'),
    'shopee': ('🦐🛒', '蝦（🦐）皮＋購物'),
    'pchome': ('💻🏠', 'PC（💻）＋Home（🏠）'),
    'nintendo': ('🍄🎮', '瑪利歐的蘑菇（🍄）＋遊戲機'),
    'dyson': ('🌀🧹', '氣旋（🌀）吸塵器'),
    # 銀行・電信・郵務
    'cathay': ('🌳🏦', '大樹 Logo（🌳）＋銀行'),
    'esun': ('💎⛰️🏦', '玉（💎）山（⛰️）銀行'),
    'bot': ('🇹🇼🏦', '臺灣（🇹🇼）銀行（🏦）'),
    'tcb': ('🤝💰🏦', '合作（🤝）金庫（💰）'),
    'post': ('📮🏤', '郵筒（📮）＋郵局'),
    'twm': ('🇹🇼🧔📱', '台灣＋大哥（🧔）大（以前把手機叫「大哥大」📱）'),
    'fet': ('🔭📡', '遠（🔭）傳（📡）'),
    'easycard': ('🏊💳', '悠遊（🏊）卡（💳）'),
    'jkopay': ('🛣️👄📱', '街（🛣️）口（👄）支付'),
    'mastercard': ('🔴🟠💳', '紅、橘兩個圓圈的 Logo'),
    # 交通・加油
    'gogoro': ('🛵🔋', '換電池（🔋）的電動機車'),
    'kymco': ('🌞🛵', '光陽（陽光 🌞）機車'),
    'sym': ('3️⃣🌞🛵', '三（3️⃣）陽（🌞）機車'),
    'yamaha': ('🎹🏍️', '又做樂器（🎹）又做機車（🏍️）'),
    'cpc': ('🇹🇼🛢️⛽', '台灣中油（🛢️）加油站'),
    'thsr': ('🔝🚄', '高（🔝）鐵（🚄）'),
    'tra': ('🇹🇼🚂', '台灣（🇹🇼）鐵路（🚂）'),
    'youbike': ('🫵🚲', 'You（🫵）＋Bike（🚲）'),
    'ci': ('🌸✈️', '梅花 Logo（🌸）＋飛機'),
    'starlux': ('⭐🌌✈️', '星（⭐）宇（宇宙 🌌）航空'),
    'giant': ('🧌🚲', 'Giant（巨人 🧌）腳踏車'),
    'taxi': ('🇹🇼🚕🚕🚕', '台灣＋一大隊計程車'),
    # 國際名牌
    'nike': ('✔️👟', '勾勾 Logo（✔️）＋球鞋'),
    'adidas': ('3️⃣➖👟', '三條線（3️⃣➖）＋球鞋'),
    'puma': ('🐆👟', '美洲獅（🐆）＋球鞋'),
    'converse': ('⭐👟', '星星 Logo（⭐）帆布鞋'),
    'nb': ('🆕⚖️👟', 'New（🆕）＋Balance（⚖️）'),
    'lacoste': ('🐊👕', '鱷魚（🐊）Polo 衫'),
    'ferrari': ('🐎🏎️', '躍馬 Logo（🐎）＋跑車'),
    'lambo': ('🐂🏎️', '蠻牛 Logo（🐂）＋跑車'),
    'coke': ('👄😋😄🥤', '可口（😋）可樂（快樂 😄）'),
    'redbull': ('🔴🐂', '紅（🔴）牛（🐂）'),
    'lego': ('🧱🧒', '積木（🧱）'),
    'rolex': ('👑⌚', '皇冠 Logo（👑）＋手錶'),
    'mms': ('Ⓜ️Ⓜ️🍫', 'M＆M（Ⓜ️Ⓜ️）巧克力'),
    'kitkat': ('⏸️🍫', 'Have a break（休息一下 ⏸️）'),
    'gillette': ('🪒🧔', '刮鬍刀（🪒）'),
    'dove': ('🕊️🧼', 'Dove（鴿子 🕊️）＋香皂'),
    'darlie': ('🎩😁🪥', 'Logo 上戴禮帽（🎩）笑出白牙的紳士＋牙膏'),
    # 回憶殺
    'wretch': ('❌📛🏠', '無（❌）名（📛）小站（🏠）'),
    'msn': ('🦋💬', '蝴蝶 Logo（🦋）＋聊天'),
    'blockbuster': ('📼🎟️', '租錄影帶（📼）的店'),
    'nokia': ('🧱📱🐍', '摔不壞的磚頭機（🧱📱）＋貪食蛇（🐍）'),
    'blackberry': ('⚫🍓', 'Black（⚫）＋Berry（🍓）'),
    'twitter': ('🐦💬', '藍色小鳥（🐦）'),
}

# 美國版（在美國區出題用）：(題目, 解說)；'' = 美國區不出這題
US = {
    '711': ('🕖➡️🕚', 'Open 7am to 11pm — the original store hours'),
    'costco': ('🌭1️⃣.5️⃣0️⃣', '$1.50 hot dog combo（價格幾十年沒漲）'),
    'pizzahut': ('🍕🛖', 'Pizza＋Hut（小屋 🛖）'),
    'starbucks': ('⭐🦌☕', 'Star（⭐）＋bucks（公鹿 🦌）'),
    'dominos': ('🎲🍕🛵', 'Domino（骨牌 🎲）＋外送披薩'),
    'mcd': ('🤡🍟', 'Ronald McDonald（🤡）＋fries'),
    'kfc': ('👴🏻🍗', 'Colonel Sanders（👴🏻）＋fried chicken'),
    'coke': ('🔴🥤🐻‍❄️', '紅色（🔴）汽水＋北極熊廣告（🐻‍❄️）'),
    'ikea': ('👁️🔑🅰️', 'Eye（👁️）＋Key（🔑）＋A＝IKEA'),
    'walmart': ('🧱🛒', 'Wal（Wall 牆 🧱）＋Mart（🛒）'),
    'target': ('🎯🛒', '靶心 Logo（🎯）'),
    'wholefoods': ('🕳️🥦', 'Whole（Hole 洞 🕳️）＋Foods（🥦）'),
    'traderjoes': ('🌺👕🛒', '店員都穿夏威夷花襯衫（🌺👕）'),
    'safeway': ('🔒🛣️', 'Safe（🔒）＋Way（🛣️）'),
    'dollartree': ('💵🌳', 'Dollar（💵）＋Tree（🌳）'),
    'dollargeneral': ('💵🎖️', 'Dollar（💵）＋General（將軍 🎖️）'),
    'wendys': ('👧🏻🔴🍔', '紅髮雙馬尾小女孩 Wendy（👧🏻）'),
    'tacobell': ('🌮🔔', 'Taco（🌮）＋Bell（🔔）'),
    'chickfila': ('🐄🪧🐔', '乳牛舉牌「Eat Mor Chikin」（🐄🪧）'),
    'chipotle': ('🌶️🌯', '辣椒（🌶️）＋墨西哥捲餅（🌯）'),
    'popeyes': ('💥👀🍗', 'Pop（💥）＋Eyes（👀）'),
    'papajohns': ('👨‍👦🍕', 'Papa（爸爸 👨‍👦）John 的披薩'),
    'innout': ('➡️🍔⬅️', 'In（➡️）-N-Out（⬅️）'),
    'shakeshack': ('🥤🛖', 'Shake（奶昔 🥤）＋Shack（小屋 🛖）'),
    'fiveguys': ('5️⃣👨🍔', 'Five（5️⃣）Guys（👨）'),
    'arbys': ('🤠🥩', '牛仔帽 Logo（🤠）＋烤牛肉'),
    'sonic': ('🛼🍔', '服務生穿溜冰鞋（🛼）送餐到車上'),
    'pandaexpress': ('🐼🚄', 'Panda（🐼）＋Express（快車 🚄）'),
    'jackinthebox': ('🃏📦', 'Jack（撲克牌 J 🃏）in the Box（📦）'),
    'ihop': ('👁️🐇🥞', 'I（Eye 👁️）＋Hop（兔子跳 🐇）＋鬆餅'),
    'dennys': ('🌙🍳', '24 小時都吃得到早餐（🌙🍳）'),
    'applebees': ('🍎🐝', 'Apple（🍎）＋bee（🐝）'),
    'olivegarden': ('🫒🪴', 'Olive（🫒）＋Garden（🪴）'),
    'dunkin': ('🏀🍩', 'Dunk（灌籃 🏀）＋甜甜圈'),
    'krispy': ('🔴💡🍩', '「Hot Now」紅燈亮（🔴💡）＝剛出爐'),
    'panera': ('🍞🥣', '麵包（🍞）＋湯碗（🥣）'),
    'dq': ('🥛👑🍦', 'Dairy（🥛）＋Queen（👑）'),
    'walgreens': ('🧱🥬', 'Wal（Wall 🧱）＋greens（🥬）'),
    'homedepot': ('🏠🧡🔨', 'Home（🏠）＋橘色招牌（🧡）＋五金'),
    'lowes': ('⬇️🏠🔨', 'Low（⬇️）＋居家修繕'),
    'macys': ('⭐🛍️🦃', '紅星 Logo（⭐）＋感恩節大遊行（🦃）'),
    'bestbuy': ('🥇🛍️', 'Best（🥇）＋Buy（🛍️）'),
    'gamestop': ('🎮🛑', 'Game（🎮）＋Stop（🛑）'),
    'amazon': ('🌳🏞️📦', '亞馬遜雨林（🌳🏞️）＋包裹（📦）'),
    'chase': ('🏃💨🏦', 'Chase（追 🏃💨）＋銀行'),
    'boa': ('🏦🇺🇸', 'Bank of（🏦）America（🇺🇸）'),
    'wellsfargo': ('🐎🐎🛞', '驛馬車 Logo（🐎🐎🛞）'),
    'citi': ('🏙️🏦', 'Citi（City 🏙️）＋銀行'),
    'usps': ('🦅✉️', '老鷹 Logo（🦅）＋郵件'),
    'ups': ('🟤🚚', '棕色（🟤）貨車'),
    'fedex': ('📦➡️', 'Logo 的 E 和 x 中間藏了一個箭頭（➡️）'),
    'statefarm': ('🇺🇸🌾🚜', 'State（州）＋Farm（農場 🌾🚜）'),
    'geico': ('🦎', '壁虎吉祥物（🦎）'),
    'shell': ('🐚⛽', 'Shell（貝殼 🐚）＋加油站'),
    'exxon': ('❌❌⛽', '名字裡兩個 X（❌❌）'),
}

# 中文諧音題，在美國區不出
US_NONE = {'muji', 'xiaomi'}   # 只有懂中文才猜得到的

NEW = [
    {"id": "aimai", "n": "愛買", "en": "a.mart", "a": ["愛買量販", "amart", "a.mart"], "rg": ["tw"], "th": ["cvs"], "d": 2, "cat": "量販店", "cty": "台灣", "k": "遠東集團的量販店"},
    {"id": "dontyell", "n": "不要對我尖叫", "en": "Don't Yell At Me", "a": ["不要對我尖叫", "dont yell at me", "dontyellatme", "不要尖叫"], "rg": ["tw"], "th": ["drink"], "d": 3, "cat": "手搖飲", "cty": "台灣", "k": "店名超長的手搖飲"},
    {"id": "haidilao", "n": "海底撈", "en": "Haidilao", "a": ["海底捞", "haidilao", "海底撈火鍋"], "rg": ["tw", "us"], "th": ["food"], "d": 1, "cat": "火鍋", "cty": "中國", "k": "等位時有免費小點心和美甲", "f": "候位時會發猜 Logo 小遊戲，全部答對可以換飲料或小菜，常有人到 Dcard 求解答。"},
    {"id": "shiergo", "n": "石二鍋", "en": "Shi Er Guo", "a": ["石2鍋", "石二"], "rg": ["tw"], "th": ["food"], "d": 2, "cat": "小火鍋", "cty": "台灣", "k": "王品集團的平價小火鍋"},
    {"id": "kurasushi", "n": "藏壽司", "en": "Kura Sushi", "a": ["くら寿司", "kura sushi", "kura", "藏寿司"], "rg": ["tw", "us"], "th": ["food"], "d": 2, "cat": "迴轉壽司", "cty": "日本", "k": "吃完的盤子投進桌邊回收口可以抽扭蛋"},
    {"id": "tenhoyun", "n": "添好運", "en": "Tim Ho Wan", "a": ["tim ho wan", "添好運點心"], "rg": ["tw", "us"], "th": ["food"], "d": 3, "cat": "港式點心", "cty": "香港", "k": "招牌是酥皮焗叉燒包", "f": "以「最平價的米其林星級餐廳」聞名。"},
    {"id": "wantwant", "n": "旺旺", "en": "Want Want", "a": ["旺仔", "旺旺仙貝", "want want", "wantwant"], "rg": ["tw"], "th": ["retro"], "d": 1, "cat": "零食", "cty": "台灣", "k": "仙貝、旺仔小饅頭，吉祥物是大眼睛的旺仔"},
    {"id": "heysong", "n": "黑松", "en": "HeySong", "a": ["黑松汽水", "黑松沙士", "heysong"], "rg": ["tw"], "th": ["retro"], "d": 1, "cat": "飲料", "cty": "台灣", "k": "汽水、沙士，台灣老牌飲料"},
    {"id": "kobayashi", "n": "小林眼鏡", "en": "Kobayashi Optical", "a": ["小林", "kobayashi"], "rg": ["tw"], "th": ["life"], "d": 2, "cat": "眼鏡行", "cty": "台灣", "k": "連鎖眼鏡行"},
    {"id": "tcb", "n": "合作金庫", "en": "Taiwan Cooperative Bank", "a": ["合庫", "合作金庫銀行", "tcb"], "rg": ["tw"], "th": ["bank"], "d": 2, "cat": "銀行", "cty": "台灣", "k": "公股銀行，簡稱「合庫」"},
    {"id": "taxi", "n": "台灣大車隊", "en": "Taiwan Taxi", "a": ["大車隊", "55688", "taiwan taxi", "臺灣大車隊"], "rg": ["tw"], "th": ["move"], "d": 2, "cat": "計程車", "cty": "台灣", "k": "叫車專線 55688"},
]
SECTION = {'cvs': '・超商・量販', 'drink': '・手搖飲', 'food': '・速食・餐廳', 'life': '・藥妝・生活', 'bank': '・銀行・電信・郵務', 'move': '・交通・加油', 'retro': '・回憶殺'}


def main():
    p = os.path.join(ROOT, 'data', 'brands.js')
    lines = open(p, encoding='utf-8').read().split('\n')
    have = set()
    for l in lines:
        m = re.match(r'\s*\{"id": "([^"]+)"', l)
        if m:
            have.add(m.group(1))
    # 新品牌：插在對應段落的最後
    for nb in NEW:
        if nb['id'] in have:
            continue
        tag = '台灣常見（含在台灣也很常見的國際品牌）' + SECTION[nb['th'][0]]
        i = next(k for k, l in enumerate(lines) if tag in l)
        j = i + 1
        while j < len(lines) and lines[j].strip().startswith('{'):
            j += 1
        if not lines[j - 1].rstrip().endswith(','):
            lines[j - 1] = lines[j - 1].rstrip() + ','
        lines.insert(j, '  ' + json.dumps(nb, ensure_ascii=False) + ',')
    out, n_tw, n_us = [], 0, 0
    for l in lines:
        s = l.strip()
        if not s.startswith('{"id"'):
            out.append(l)
            continue
        comma = s.endswith(',')
        b = json.loads(s.rstrip(','))
        for k in ('e', 'ex', 'eu', 'exu'):
            b.pop(k, None)
        bid = b['id']
        tw_first = b['rg'][0] == 'tw'
        if tw_first and bid in TW:
            b['e'], b['ex'] = TW[bid]
            n_tw += 1
            if 'us' in b['rg']:
                if bid in US:
                    b['eu'], b['exu'] = US[bid]
                elif bid in US_NONE or bid in ('haidilao', 'kurasushi', 'tenhoyun'):
                    b['eu'] = ''                     # 中文諧音題，美國區不出
        elif not tw_first and bid in US:
            b['e'], b['ex'] = US[bid]
            n_us += 1
        # 欄位順序：e/ex 放在 k 前面
        keys = list(b.keys())
        order = [k for k in keys if k not in ('e', 'ex', 'eu', 'exu', 'k', 'f')] + [k for k in ('e', 'ex', 'eu', 'exu', 'k', 'f') if k in b]
        b = {k: b[k] for k in order}
        out.append('  ' + json.dumps(b, ensure_ascii=False) + (',' if comma else ''))
    open(p, 'w', encoding='utf-8').write('\n'.join(out))
    miss = [k for k in list(TW) if k not in have and k not in [n['id'] for n in NEW]]
    print('tw emoji', n_tw, 'us emoji', n_us, 'unknown ids', miss)


main()
