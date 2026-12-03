"""Emoji 題庫：每題都要「看得出來」— 用品牌名字的字面意思、諧音、或大家都認得的招牌特徵。
    python3 tools/emoji-bank.py     → 改寫 data/brands.js 的 e / ex（台灣版）、eu / exu（美國版）
e  = 題目，ex = 揭曉時的解說（拆字／諧音）
在美國區出題時用 eu / exu；中文諧音題在美國區不出（eu 設成空字串）
不在這份清單裡的品牌不出 Emoji 題（之前那些看不出來的題目都拿掉了）
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 出題方式參考網路上常見的 emoji 謎題：一個字對一個 emoji，用「諧音」或「字義」（例：變形金剛 → 🦇🌠🧣🛁），
# 英文用音節拼（例：Porsche → 🐾🤫 paw-shhh）。不放「類別」的 emoji（例如飲料店就不放 🍵），才不會一眼看穿。
# 台灣（中文）版：(題目, 解說)
TW = {
    # 超商・量販
    '711': ('🕖🕚', '早上 7 點（🕖）開到晚上 11 點（🕚）＝7-ELEVEN 名字的由來'),
    'fami': ('🐕🏠', '全（犬 quǎn 🐕）家（🏠）'),
    'hilife': ('🍋‍🟩👂💰', '萊（萊姆 🍋‍🟩）爾（耳 ěr 👂）富（💰）'),
    'okmart': ('👌🦸', 'OK（👌）超（超人 🦸）商'),
    'px': ('🐕🔗', '全（犬 quǎn 🐕）聯（連起來 🔗）'),
    'carrefour': ('🏠🎵🍀', '家（🏠）樂（音樂的「樂」🎵）福（🍀）'),
    'costco': ('👍🏙️➕', '好（👍）市（城市 🏙️）多（➕）'),
    'rtmart': ('🐘💧💇', '大（大象 🐘）潤（滋潤 💧）發（髮 fà 💇）'),
    'simple': ('🇺🇸🪷🐍', '美（美國 🇺🇸）廉（蓮 lián 🪷）社（蛇 shé 🐍）'),
    'xiaobei': ('🤏🥤💯📦', '小（🤏）北（杯 bēi 🥤）百（💯）貨（📦）'),
    'songqing': ('🌲🐸', '松（松樹 🌲）青（青蛙 🐸）'),
    'aimai': ('❤️🌾', '愛（❤️）買（麥 mài 🌾）'),
    # 手搖飲
    '50lan': ('5️⃣0️⃣⛰️🌬️', '50＋嵐（嵐＝山 ⛰️＋風 🌬️）'),
    'qingxin': ('🐸❤️🍀🐕', '清（青蛙 🐸）心（❤️）福（🍀）全（犬 quǎn 🐕）'),
    'milksha': ('😵‍💫🧳☀️', '迷（迷路 😵‍💫）客（旅客 🧳）夏（夏天 ☀️）'),
    'kebuke': ('✅❌✅', '可（✅）不（❌）可（✅）'),
    'coco': ('🥥🥥🏙️✅', 'CoCo（椰子 🥥🥥）都（首都 🏙️）可（✅）'),
    'dayungs': ('🐘🏡👦', '大（大象 🐘）苑（院子 🏡）子（兒子 👦）'),
    'truedan': ('⚪🐷💊', '珍（珍珠 ⚪）煮（豬 zhū 🐷）丹（仙丹 💊）'),
    'tptea': ('🍵🍲🎨', '茶（🍵）湯（🍲）會（繪 huì 🎨）'),
    'chunshui': ('🌸💧🍬', '春（🌸）水（💧）堂（糖 táng 🍬）'),
    'gongcha': ('👑🫖', '貢茶＝進貢給皇帝（👑）的茶（🫖）'),
    'chatime': ('🌅🍵👵', '日出（🌅）茶（🍵）太（太太 👵）'),
    'yifang': ('☝️🌸', '一（☝️）芳（芬芳的花 🌸）'),
    'guiji': ('🐢🐔', '龜（🐢）記（雞 jī 🐔）'),
    'wootea': ('🖐️🧒📯', '五（🖐️）桐（童 tóng 🧒）號（號角 📯）'),
    'nap5': ('🔁😴5️⃣⏰', '再（🔁）睡（😴）5 分鐘（5️⃣⏰）'),
    'molam': ('🕷️🧙✋', '茶之（蜘蛛 zhī 🕷️）魔（魔法師 🧙）手（✋）'),
    'xianchadao': ('🐟🐑🛣️', '鮮（魚 🐟＋羊 🐑）茶道（🛣️）'),
    'dontyell': ('🙅😱🫵', '不要（🙅）尖叫（😱）對我（🫵）'),
    'manbull': ('😤🐂', '蠻（蠻橫 😤）牛（🐂）'),
    # 速食・餐廳
    'mcd': ('🌾🔔👴', '麥（🌾）當（噹噹 🔔）勞（老 lǎo 👴）'),
    'kfc': ('😬🇩🇪🐔', '肯（啃 kěn 😬）德（德國 🇩🇪）基（雞 jī 🐔）'),
    'mos': ('🏍️🦁', '摩（摩托車 🏍️）斯（獅 shī 🦁）'),
    'bk': ('👨🏰👑', '漢（男子漢 👨）堡（城堡 🏰）王（👑）'),
    'tkk': ('🔝🐸🐸', '頂（🔝）呱呱（青蛙叫 🐸🐸）'),
    'pizzahut': ('✏️🏆🧳', '必（筆 bǐ ✏️）勝（🏆）客（旅客 🧳）'),
    'dominos': ('🎯🇺🇸🎵', '達（到達 🎯）美（美國 🇺🇸）樂（音樂 🎵）'),
    'subway': ('🔽🛣️', 'Sub（下面 🔽）＋way（路 🛣️）'),
    'dtf': ('🫕🇹🇭🐝', '鼎（鍋 🫕）泰（泰國 🇹🇭）豐（蜂 fēng 🐝）'),
    'bafang': ('8️⃣🧭☁️🐔', '八方（8️⃣🧭）雲（☁️）集（雞 jī 🐔）'),
    'sihai': ('4️⃣🌊🏊🐉', '四（4️⃣）海（🌊）遊（游泳 🏊）龍（🐉）'),
    'sushiexp': ('🥊🐟🐑', '爭（🥊）鮮（魚 🐟＋羊 🐑）'),
    'thaitown': ('🧦🏯', '瓦（襪 wà 🧦）城（🏯）'),
    'saizeriya': ('🧂🌰🌏', '薩（撒鹽 sǎ 🧂）莉（栗子 lì 🌰）亞（亞洲 🌏）'),
    'yoshinoya': ('🐔🐗🏠', '吉（雞 jī 🐔）野（野豬 🐗）家（🏠）'),
    'sukiya': ('❤️🏠', 'すき（好き＝喜歡 ❤️）家（🏠）'),
    'ichiran': ('☝️🏀', '一（☝️）蘭（籃球 lán 🏀）'),
    'meiermei': ('🇺🇸👂🇺🇸', '美（美國 🇺🇸）而（耳 ěr 👂）美（🇺🇸）'),
    'mwd': ('🌾😋🧗', '麥（🌾）味（😋）登（登山 🧗）'),
    'huxuzhang': ('🧔📄', '鬍鬚（🧔）張（一張紙 📄）'),
    'dandan': ('💊💊', '丹丹（兩顆仙丹 💊💊）'),
    'jiguang': ('🐔💡🍌🍌🐔', '繼（雞 jì 🐔）光（💡）香香（香蕉 🍌🍌）雞（🐔）'),
    'eatogether': ('🔊🍽️👼', '饗（響 xiǎng 🔊）食（🍽️）天堂（👼）'),
    'haidilao': ('🌊⬇️🎣', '海（🌊）底（⬇️）撈（🎣）'),
    'shiergo': ('🪨✌️🍲', '石（🪨）二（✌️）鍋（🍲）'),
    'kurasushi': ('🙈🎂🚕', '藏（躲起來 🙈）壽（壽星 🎂）司（司機 🚕）'),
    'tenhoyun': ('➕👍☁️', '添（➕）好（👍）運（雲 yún ☁️）'),
    # 咖啡・甜點
    'starbucks': ('⭐🚌⚖️', '星（⭐）巴（巴士 🚌）克（公克 ⚖️）'),
    '85c': ('8️⃣5️⃣🌡️', '85 度（🌡️）是咖啡最好喝的溫度'),
    'mrbrown': ('👴🌊', '伯（伯伯 👴）朗（浪 làng 🌊）'),
    'louisa': ('🛣️☯️🏖️', '路（🛣️）易（易經 ☯️）莎（沙灘 shā 🏖️）'),
    'misterdonut': ('🤵⭕', 'Mister（先生 🤵）＋Donut（圈圈 ⭕）'),
    'citycafe': ('🏙️☕', 'City（🏙️）＋Café（☕）'),
    # 藥妝・生活
    'cosmed': ('💪✅🇺🇸', '康（健康 💪）是（✅）美（美國 🇺🇸）'),
    'poya': ('💎🐦‍⬛', '寶（寶石 💎）雅（烏鴉 yā 🐦‍⬛）'),
    'daiso': ('🐘🪟', '大（大象 🐘）創（窗 chuāng 🪟）'),
    'muji': ('❌🖨️👍', '無（❌）印（列印 🖨️）良品（👍）'),
    'ikea': ('👁️🔑🅰️', 'Eye（👁️）＋Key（🔑）＋A＝IKEA'),
    'testrite': ('🏋️🏠', '特力（大力士 🏋️）屋（🏠）'),
    'greattree': ('🐘🌳', '大（大象 🐘）樹（🌳）'),
    'formosaopt': ('💎🏝️👓', '寶（💎）島（🏝️）眼鏡（👓）'),
    'kobayashi': ('🤏🌳🌳👓', '小（🤏）林（兩棵樹 🌳🌳）眼鏡（👓）'),
    'elife': ('🐕🌏⚡👶', '全（犬 quǎn 🐕）國（🌏）電（⚡）子（👶）'),
    'guaiguai': ('😇😇', '乖乖（😇😇）'),
    'paolyta': ('🛡️💪🅱️', '保（🛡️）力（💪）達 B（🅱️）'),
    'sisi': ('🤧✌️', '感冒用斯斯，「斯斯有兩種」（✌️）'),
    'duoheshui': ('➕👄💧', '多（➕）喝（👄）水（💧）'),
    'donki': ('🍬🐔🥤🇩🇪', '唐（糖 táng 🍬）吉（雞 jī 🐔）訶（喝 hē 🥤）德（德國 🇩🇪）'),
    'wantwant': ('🐶🐶', '狗叫聲「汪汪」＝旺旺'),
    'heysong': ('⚫🌲', '黑（⚫）松（🌲）'),
    # 3C・App
    'apple': ('🍎', '蘋果（🍎）'),
    'samsung': ('3️⃣⭐', '三（3️⃣）星（⭐）— Samsung 在韓文就是「三星」'),
    'xiaomi': ('🤏🍚', '小（🤏）米（🍚）'),
    'microsoft': ('🔬🧽', '微（顯微鏡 🔬）軟（軟綿綿的海綿 🧽）＝Micro＋soft'),
    'line': ('🐻🐰', '熊大（🐻）和兔兔（🐰）'),
    'youtube': ('🫵📺', 'You（🫵）＋Tube（舊電視 📺）'),
    'facebook': ('🙂📖', 'Face（🙂）＋Book（📖）'),
    'instagram': ('📷📨', 'Insta（拍立得 📷）＋gram（電報 📨）'),
    'netflix': ('🥅🎞️', 'Net（網 🥅）＋Flix（電影 🎞️）'),
    'foodpanda': ('🍔🐼', 'Food（🍔）＋Panda（🐼）'),
    'shopee': ('🦐🍌', '蝦（🦐）皮（香蕉皮 🍌）'),
    'pchome': ('💻🏠', 'PC（💻）＋Home（🏠）'),
    'nintendo': ('🧍👼', '任（人 rén 🧍）天堂（👼）'),
    'dyson': ('🌀', '氣旋（🌀）'),
    # 銀行・電信・郵務
    'cathay': ('🇹🇼🇹🇭🌍🌸', '國（🇹🇼）泰（泰國 🇹🇭）世（世界 🌍）華（花 huā 🌸）'),
    'ctbc': ('🀄🌏✉️🤲', '中（🀄）國（🌏）信（信件 ✉️）託（托 tuō 🤲）'),
    'esun': ('💎⛰️', '玉（💎）山（⛰️）'),
    'bot': ('🇹🇼🥈🚶', '臺灣（🇹🇼）銀（銀牌 🥈）行（🚶）'),
    'taishin': ('🇹🇼🆕', '台（🇹🇼）新（🆕）'),
    'tcb': ('🤝💰', '合作（🤝）金庫（💰）'),
    'post': ('🀄🌸📮', '中（🀄）華（花 huā 🌸）郵政（📮）'),
    'twm': ('🇹🇼🧔📱', '台灣＋大哥（🧔）大（以前把手機叫「大哥大」📱）'),
    'fet': ('🔭📡', '遠（🔭）傳（📡）'),
    'easycard': ('🏊💳', '悠遊（🏊）卡（💳）'),
    'jkopay': ('🛣️👄', '街（🛣️）口（👄）'),
    'mastercard': ('🔴🟠', '紅、橘兩個圓圈的 Logo'),
    # 交通・加油
    'gogoro': ('🟢🟢🔋', 'Go（綠燈 🟢）Go（🟢）＋換電池（🔋）'),
    'kymco': ('💡☀️', '光（💡）陽（太陽 ☀️）'),
    'sym': ('3️⃣☀️', '三（3️⃣）陽（太陽 ☀️）'),
    'yamaha': ('🎹🏍️', '又做樂器（🎹）又做機車（🏍️）'),
    'cpc': ('🀄🛢️', '中（🀄）油（🛢️）'),
    'thsr': ('🦒🚄', '高（長頸鹿 🦒）鐵（🚄）'),
    'tra': ('🇹🇼🚂', '台（🇹🇼）鐵（🚂）'),
    'youbike': ('🫵🚲', 'You（🫵）＋Bike（🚲）'),
    'ci': ('🀄🌸✈️', '中（🀄）華（花 huā 🌸）航空（✈️）'),
    'starlux': ('⭐🌌', '星（⭐）宇（宇宙 🌌）'),
    'giant': ('🧌🚲', 'Giant（巨人 🧌）'),
    'taxi': ('🇹🇼🚕🚕🚕', '台灣＋一大隊計程車'),
    # 國際名牌
    'nike': ('🏛️👼🏆', 'Nike 是希臘神話（🏛️）的勝利（🏆）女神（👼）'),
    'adidas': ('3️⃣➖', '三條線（3️⃣➖）'),
    'puma': ('🐆', '美洲獅（🐆）'),
    'converse': ('⭐👟', '星星 Logo（⭐）帆布鞋'),
    'nb': ('🆕⚖️', 'New（🆕）＋Balance（⚖️）'),
    'lacoste': ('🐊', '鱷魚（🐊）'),
    'ferrari': ('🐴🇮🇹', '義大利（🇮🇹）的躍馬（🐴）'),
    'lambo': ('🐂🇮🇹', '義大利（🇮🇹）的蠻牛（🐂）'),
    'coke': ('✅👄✅🎵', '可（✅）口（👄）可（✅）樂（音樂 🎵）'),
    'redbull': ('🔴🐂', '紅（🔴）牛（🐂）'),
    'lego': ('🧱', '積木（🧱）'),
    'rolex': ('👑⌚', '皇冠 Logo（👑）'),
    'mms': ('Ⓜ️Ⓜ️', 'M＆M（Ⓜ️Ⓜ️）'),
    'kitkat': ('⏸️🍫', 'Have a break（休息一下 ⏸️）'),
    'gillette': ('🪒', '刮鬍刀（🪒）'),
    'dove': ('🕊️', 'Dove＝鴿子（🕊️）'),
    'darlie': ('🎩😁', 'Logo 上戴禮帽（🎩）笑出白牙（😁）的紳士'),
    # 回憶殺
    'wretch': ('❌📛🤏🧍', '無（❌）名（名牌 📛）小（🤏）站（站著 🧍）'),
    'msn': ('🦋', '蝴蝶 Logo（🦋）'),
    'blockbuster': ('📼', '租錄影帶（📼）的店'),
    'nokia': ('🐍📱', '貪食蛇（🐍）'),
    'blackberry': ('⚫🍓', 'Black（⚫）＋Berry（🍓）'),
    'twitter': ('🐦', '藍色小鳥（🐦）'),
    # 新增品牌
    'ambassador': ('🇹🇼🤵🎞️🏯', '國（🇹🇼）賓（客人 🤵）影（底片 🎞️）城（🏯）'),
    'ashoe': ('😮🦁👞', '阿（啊 😮）瘦（獸 shòu 🦁）皮鞋（👞）'),
    'c21': ('2️⃣1️⃣💯🏠', '21＋世紀（一百年 💯）＋不動產（🏠）'),
    'cashbox': ('💰🗄️', '錢（💰）櫃（櫃子 🗄️）'),
    'chishang': ('🏊⬆️🍱', '池（泳池 🏊）上（⬆️）飯包（🍱）'),
    'cocoichi': ('🥥🥥1️⃣🏠', 'CoCo（椰子 coconut 🥥🥥）壹（1️⃣）番屋（🏠）'),
    'dianjiaoshi': ('🛋️🦶🪨', '墊（坐墊 🛋️）腳（🦶）石（🪨）'),
    'dimdimsum': ('⚫⚫❤️', '點點（⚫⚫）心（❤️）'),
    'etwarm': ('🌅🌲🌲🌲🏠', '東（太陽從東邊出來 🌅）森（三棵樹 🌲🌲🌲）房屋（🏠）'),
    'fatdaddy': ('🐷👴', '胖（胖嘟嘟 🐷）老爹（👴）'),
    'fengkang': ('🍁💪🦸', '楓（楓葉 🍁）康（健康 💪）超（超人 🦸）市'),
    'firstbank': ('🥇🪙🚶', '第一（🥇）銀（銀幣 🪙）行（走路 🚶）'),
    'haodada': ('🏰🐘🐘🐔', '豪（豪宅 🏰）大大（大象 🐘🐘）雞（🐔）排'),
    'hbhousing': ('🛌🏪🗿', '住（🛌）商（商店 🏪）不動（不會動的石像 🗿）產'),
    'hncb': ('🌸⬇️🪙🚶', '華（花 huā 🌸）南（地圖的下面 ⬇️）銀（🪙）行（🚶）'),
    'holiday': ('👍🎵🪈', '好（👍）樂（🎵）迪（笛 dí 🪈）'),
    'ikari': ('👵🤵☕', '怡（姨 yí 👵）客（客人 🤵）咖啡（☕）'),
    'kgi': ('🏆🐔🪙🚶', '凱（凱旋 🏆）基（雞 jī 🐔）銀（🪙）行（🚶）'),
    'kingstone': ('🥇🪨⛪', '金（🥇）石（🪨）堂（教堂 ⛪）'),
    'kuangnan': ('💡⬇️🐘', '光（💡）南（地圖的下面 ⬇️）大（大象 🐘）批發'),
    'landbank': ('🟫🌍🪙🚶', '土（泥土 🟫）地（🌍）銀（🪙）行（🚶）'),
    'lanew': ('🎵🆕', 'La（Do Re Mi Fa Sol La 🎵）New（🆕）'),
    'lottery': ('🇹🇼🌈🎟️', '台灣（🇹🇼）彩（彩虹 🌈）券（🎟️）'),
    'matsukiyo': ('🌲📖🐸', '松（🌲）本（書本 📖）清（青蛙的「青」qīng 🐸）'),
    'megabank': ('🔮🌾🪙🚶', '兆（預兆 🔮）豐（豐收 🌾）銀（🪙）行（🚶）'),
    'mywoo': ('🙋🏠🐮', '我（🙋）家（🏠）牛（🐮）排'),
    'mzc': ('🌅👋🇺🇸🧀🏯', '早安（🌅👋）美（美國 🇺🇸）芝（芝士 🧀）城（🏯）'),
    'net': ('🥅', 'NET＝網子（🥅）'),
    'sanshang': ('3️⃣🏪🍫🍀', '三（3️⃣）商（商店 🏪）巧（巧克力 🍫）福（🍀）'),
    'scsb': ('⬆️🌊🏪🪙', '上（⬆️）海（🌊）商（🏪）銀（🪙）'),
    'seattlecoffee': ('⬅️🦷🖼️', '西（地圖的左邊 ⬅️）雅（牙 yá 🦷）圖（圖畫 🖼️）'),
    'sharetea': ('😮‍💨🦶⛩️', '歇（休息 😮‍💨）腳（🦶）亭（亭子 ⛩️）'),
    'showtime': ('💃🇹🇭🎞️🏯', '秀（表演 💃）泰（泰國 🇹🇭）影（🎞️）城（🏯）'),
    'sinopac': ('♾️🌾🪙🚶', '永（永遠 ♾️）豐（豐收 🌾）銀（🪙）行（🚶）'),
    'sinyi': ('✉️⚖️🏠', '信（信件 ✉️）義（正義 ⚖️）房屋（🏠）'),
    'skbank': ('🆕💡🪙🚶', '新（🆕）光（💡）銀（🪙）行（🚶）'),
    'sunfar': ('⛵💇3️⃣©️', '順（一帆風順 ⛵）發（髮 fà 💇）3C'),
    'sushiro': ('🍣👨', '壽司（🍣）郎（男生 👨）'),
    'tasty': ('⬅️🌊🐮', '西（地圖的左邊 ⬅️）堤（海堤 🌊）牛（🐮）排'),
    'tatung3c': ('🐘🤝3️⃣©️', '大（大象 🐘）同（一同 🤝）3C'),
    'tbb': ('🇹🇼🐧🪙', '台灣（🇹🇼）企（企鵝 🐧）銀（🪙）'),
    'vieshow': ('🦁💃🎞️🏯', '威（威風 🦁）秀（表演 💃）影（🎞️）城（🏯）'),
    'wubaochun': ('🙅💎🌸🌾', '吳（無 wú 🙅）寶（💎）春（春天 🌸）麥（🌾）'),
    'wunong': ('🐦‍⬛🛤️', '烏（烏鴉 🐦‍⬛）弄（巷弄 🛤️）'),
    'yuanta': ('💲🐘🪙🚶', '元（一元 💲）大（大象 🐘）銀（🪙）行（🚶）'),
    'yungching': ('♾️🎉🏠', '永（永遠 ♾️）慶（慶祝 🎉）房屋（🏠）'),
    'zhenyu': ('📳🌌5️⃣🥇', '振（振動 📳）宇（宇宙 🌌）五（5️⃣）金（🥇）'),
    'dbs': ('⭐🏗️🪙🚶', '星（⭐）展（展開、建設 🏗️）銀（🪙）行（🚶）'),
    'entie': ('😌🇹🇭🪙🚶', '安（安心 😌）泰（泰國 🇹🇭）銀（🪙）行（🚶）'),
    'feib': ('🔭🌅🏪🪙', '遠（遠方 🔭）東（日出的東邊 🌅）商（🏪）銀（🪙）'),
    'formosagas': ('🍀🌿⛽', '福（🍀）懋（茂 mào 🌿）加油站（⛽）'),
    'hsbc': ('💧🌾🪙🚶', '滙（匯，水流聚集 💧）豐（豐收 🌾）銀（🪙）行（🚶）'),
    'ktb': ('👑🏯🪙🚶', '京（京城，有皇帝 👑）城（🏯）銀（🪙）行（🚶）'),
    'laosichuan': ('👴4️⃣🏞️', '老（👴）四（4️⃣）川（河川 🏞️）'),
    'nichiyaku': ('☀️💊📖🏪', '日（☀️）藥（💊）本（書本 📖）舖（店 🏪）'),
    'npc': ('🌐🇹🇼⛽', '全（全部 🌐）國（🇹🇼）加油站（⛽）'),
    'renai': ('❤️🤝👓', '仁（仁慈 🤝）愛（❤️）眼鏡（👓）'),
    'sunny': ('☀️✉️🪙🚶', '陽（太陽 ☀️）信（信件 ✉️）銀（🪙）行（🚶）'),
    'tcbank': ('🇹🇼🎯🪙🚶', '台（🇹🇼）中（正中間 🎯）銀（🪙）行（🚶）'),
    'twhouse': ('🇹🇼🏠', '台灣（🇹🇼）房屋（🏠）'),
    'ubot': ('🤝🌏🪙🚶', '聯（聯合 🤝）邦（國家 🌏）銀（🪙）行（🚶）'),
    'utrust': ('🪺🧔🏠', '有巢（鳥巢 🪺）氏（古人 🧔）房屋（🏠）'),
    'bok': ("⬆️🐻🪙🚶", "高（⬆️）雄（熊 xióng 🐻）銀（🪙）行（🚶）"),
    'carplus': ("#️⃣⬆️🚗", "格（格子 #️⃣）上（⬆️）租車（🚗）"),
    'comebuy': ("👋🛒", "Come（過來 👋）Buy（買 🛒）"),
    'hotai': ("☮️🍀🚗", "和（和平 ☮️）運（好運 🍀）租車（🚗）"),
    'hsintungyang': ("🆕🌅☀️", "新（🆕）東（日出的東邊 🌅）陽（太陽 ☀️）"),
    'pacific': ("🌏🌊🏠", "太平洋（地球上最大的海 🌏🌊）房屋（🏠）"),
    'panhsin': ("🪵✉️🏪🪙", "板（木板 🪵）信（✉️）商（🏪）銀（🪙）"),
    'scbtw': ("🫖🥊🪙🚶", "渣（茶渣 🫖）打（🥊）銀（🪙）行（🚶）"),
    'sportslottery': ("🇹🇼⚽🎟️", "台灣（🇹🇼）運（運動 ⚽）彩（彩券 🎟️）"),
    'tcat': ("🐈‍⬛🏠⚡📦", "黑貓（🐈‍⬛）宅（🏠）急（⚡）便（📦）"),
    'decathlon': ("🪩🃏🫵", "迪（迪斯可 🪩）卡（🃏）儂（你 nóng 🫵）"),
}

# 美國版（在美國區出題用）：(題目, 解說)；英文用音節或字義拼
US = {
    '711': ('🕖🕚', 'Open 7am（🕖）to 11pm（🕚）— the original store hours'),
    'costco': ('🌭1️⃣5️⃣0️⃣', '$1.50 hot dog combo（價格幾十年沒漲）'),
    'pizzahut': ('🍕🛖', 'Pizza＋Hut（小屋 🛖）'),
    'starbucks': ('⭐🦌', 'Star（⭐）＋bucks（公鹿 🦌）'),
    'dominos': ('🎲', 'Domino（骨牌，Logo 就是一張骨牌 🎲）'),
    'mcd': ('🤡🍟', 'Ronald McDonald（🤡）'),
    'kfc': ('👴🏻🍗', 'Colonel Sanders（👴🏻）'),
    'bk': ('🍔👑', 'Burger（🍔）＋King（👑）'),
    'coke': ('🔴🐻‍❄️', '紅色（🔴）＋北極熊廣告（🐻‍❄️）'),
    'ikea': ('👁️🔑🅰️', 'Eye（👁️）＋Key（🔑）＋A＝IKEA'),
    'walmart': ('🧱🛒', 'Wal（Wall 牆 🧱）＋Mart（🛒）'),
    'target': ('🎯', '靶心 Logo（🎯）'),
    'wholefoods': ('🕳️🥦', 'Whole（Hole 洞 🕳️）＋Foods（🥦）'),
    'traderjoes': ('🔄☕', 'Trader（交易 🔄）＋Joe（俚語「a cup of joe」＝咖啡 ☕）'),
    'safeway': ('🔒🛣️', 'Safe（🔒）＋Way（🛣️）'),
    'dollartree': ('💵🌳', 'Dollar（💵）＋Tree（🌳）'),
    'dollargeneral': ('💵🎖️', 'Dollar（💵）＋General（將軍 🎖️）'),
    'wendys': ('🌬️👧', 'Wendy 念起來像 windy（🌬️）'),
    'tacobell': ('🌮🔔', 'Taco（🌮）＋Bell（🔔）'),
    'chickfila': ('🐣🫗🅰️', 'Chick（小雞 🐣）＋fil（fill 倒滿 🫗）＋A（🅰️）'),
    'chipotle': ('🌶️💨', 'Chipotle＝煙燻辣椒（🌶️💨）'),
    'popeyes': ('💥👀', 'Pop（💥）＋Eyes（👀）'),
    'papajohns': ('👨‍👦🚽', 'Papa（爸 👨‍👦）＋John（俚語：廁所 🚽）'),
    'innout': ('➡️⬅️', 'In（➡️）-N-Out（⬅️）'),
    'shakeshack': ('🫨🛖', 'Shake（搖晃 🫨）＋Shack（小屋 🛖）'),
    'fiveguys': ('🖐️👨', 'Five（🖐️）Guys（👨）'),
    'arbys': ('®️🐝', 'R＋B（bee 🐝）念起來就是 Arby'),
    'sonic': ('🔊💨', 'Sonic＝音速（🔊💨）'),
    'pandaexpress': ('🐼🚄', 'Panda（🐼）＋Express（快車 🚄）'),
    'jackinthebox': ('🃏📦', 'Jack（撲克牌 J 🃏）in the Box（📦）'),
    'ihop': ('👁️🐇', 'I（Eye 👁️）＋Hop（兔子跳 🐇）'),
    'dennys': ('🌙🍳', '24 小時都吃得到早餐（🌙🍳）'),
    'applebees': ('🍎🐝', 'Apple（🍎）＋bee（🐝）'),
    'olivegarden': ('🫒🪴', 'Olive（🫒）＋Garden（🪴）'),
    'dunkin': ('🏀☕', 'Dunk（灌籃 🏀）＋咖啡'),
    'krispy': ('🔴💡', '「Hot Now」紅燈亮（🔴💡）＝剛出爐'),
    'panera': ('🍞🧺', 'Panera 在拉丁文是「麵包籃」（🍞🧺）'),
    'dq': ('🐄👑', 'Dairy（乳牛 🐄）＋Queen（👑）'),
    'walgreens': ('🧱🥬', 'Wal（Wall 🧱）＋greens（🥬）'),
    'homedepot': ('🏠🚉', 'Home（🏠）＋Depot（車站 🚉）'),
    'lowes': ('⬇️🔨', 'Low（⬇️）＋五金（🔨）'),
    'macys': ('⭐🎈🦃', '紅星 Logo（⭐）＋感恩節大遊行（🎈🦃）'),
    'barnesnoble': ('🏚️🤴', 'Barn（穀倉 🏚️）＋Noble（貴族 🤴）'),
    'bestbuy': ('🥇🛍️', 'Best（🥇）＋Buy（🛍️）'),
    'gamestop': ('🎮🛑', 'Game（🎮）＋Stop（🛑）'),
    'amazon': ('🌳🏞️📦', '亞馬遜雨林（🌳🏞️）＋包裹（📦）'),
    'chase': ('🏃💨', 'Chase（追 🏃💨）'),
    'boa': ('🐍🇺🇸', '縮寫 BoA 就是蟒蛇 boa（🐍）＋America（🇺🇸）'),
    'wellsfargo': ('🪣🔭🏃', 'Well（井 🪣）＋far（遠 🔭）＋go（走 🏃）'),
    'citi': ('🏙️', 'Citi（City 🏙️）'),
    'usps': ('🦅✉️', '老鷹 Logo（🦅）＋郵件'),
    'ups': ('🆙🟤', 'UP（🆙）＋S，棕色（🟤）貨車'),
    'fedex': ('🍽️💔', 'Fed（吃飽 🍽️）＋Ex（前任 💔）'),
    'tmobile': ('🍵📱', 'T（tea 🍵）＋Mobile（📱）'),
    'statefarm': ('🇺🇸🚜', 'State（州 🇺🇸）＋Farm（農場 🚜）'),
    'geico': ('🦎', '壁虎吉祥物（🦎）'),
    'shell': ('🐚', 'Shell＝貝殼（🐚）'),
    'exxon': ('❌❌', '名字裡兩個 X（❌❌）'),
    'chevron': ('🔻🔻', 'Chevron＝V 字形（🔻🔻），就是它的 Logo'),
    # 新增品牌
    'acehardware': ('🂡🔨', 'Ace（王牌 🂡）＋Hardware（五金 🔨）'),
    'autozone': ('🚗🗺️', 'Auto（汽車 🚗）＋Zone（區域 🗺️）'),
    'baskin': ('☀️😎🐦🐦', 'Bask（曬太陽 ☀️😎）＋Robbins（robins 知更鳥 🐦🐦）'),
    'bww': ('🦬🐺🪽', 'Buffalo（水牛 🦬）＋Wild（野 🐺）＋Wings（翅膀 🪽）'),
    'capitalone': ('🏛️1️⃣', 'Capital（國會大廈 🏛️）＋One（1️⃣）'),
    'chilis': ('🥶', "Chili's 念起來像 chilly（好冷 🥶）"),
    'churchs': ('⛪🐔', "Church's（教堂 ⛪）＋Chicken（🐔）"),
    'coldstone': ('❄️🪨', 'Cold（冷 ❄️）＋Stone（石頭 🪨）'),
    'crackerbarrel': ('🍘🛢️', 'Cracker（餅乾 🍘）＋Barrel（木桶 🛢️）'),
    'deltaco': ('🔺🌮', 'Del（delta 三角形 🔺）＋Taco（🌮）'),
    'elpolloloco': ('🐔🤪', 'El Pollo（西班牙文：雞 🐔）＋Loco（瘋狂 🤪）'),
    'familydollar': ('👨‍👩‍👧💵', 'Family（家庭 👨‍👩‍👧）＋Dollar（💵）'),
    'firehouse': ('🔥🏠', 'Fire（🔥）＋house（🏠）'),
    'fivebelow': ('5️⃣⬇️', 'Five（5️⃣）＋Below（以下 ⬇️）'),
    'footlocker': ('🦶🔐', 'Foot（腳 🦶）＋Locker（置物櫃 🔐）'),
    'jerseymikes': ('👕🎤', "Jersey（球衣 👕）＋Mike's（mic 麥克風 🎤）"),
    'littlecaesars': ('🤏🥗', 'Little（小 🤏）＋Caesars（凱薩沙拉 🥗）'),
    'marathon': ('🏃🏅', 'Marathon（馬拉松 🏃🏅）'),
    'marshalls': ('⭐🤠', 'Marshall（警長 ⭐🤠）'),
    'mobil': ('📱', 'Mobil 念起來像 mobile（手機 📱）'),
    'oldnavy': ('👴⚓', 'Old（老 👴）＋Navy（海軍 ⚓）'),
    'outback': ('🚪🔙', 'Out（出去 🚪）＋back（後面 🔙）'),
    'petsmart': ('🐶🧠', 'Pet（寵物 🐶）＋Smart（聰明 🧠）'),
    'raisingcanes': ('🙋🦯', "Raising（舉起 🙋）＋Cane's（拐杖 🦯）"),
    'redlobster': ('🔴🦞', 'Red（紅 🔴）＋Lobster（龍蝦 🦞）'),
    'samsclub': ('🧔♣️', "Sam's（山姆大叔 🧔）＋Club（梅花 ♣️）"),
    'sheetz': ('📄📄', 'Sheetz 念起來像 sheets（一張張紙 📄📄）'),
    'speedway': ('⚡🛣️', 'Speed（速度 ⚡）＋way（路 🛣️）'),
    'wafflehouse': ('🧇🏠', 'Waffle（鬆餅 🧇）＋House（🏠）'),
    'whataburger': ('❓🍔', 'What a（❓）＋burger（🍔）'),
    'wingstop': ('🪽🛑', 'Wing（翅膀 🪽）＋Stop（停 🛑）'),
    'advanceauto': ('⏩🚗', 'Advance（前進 ⏩）＋Auto（汽車 🚗）'),
    'hardees': ("⭐😀🍔", "笑臉星星 logo（⭐😀）的漢堡（🍔）店"),
    'wawa': ("🪿🥪⛽", "Wawa 是加拿大雁（🪿）的原住民語名字，三明治（🥪）加油站（⛽）"),
    'valero': ("Ⓥ⛽", "大寫 V（Ⓥ）的加油站（⛽）"),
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
