"""逐題複審後保留的 Emoji 題庫。

只採用能直接解讀的字面組合、品牌標誌或具代表性的吉祥物／商品。
諧音限於一眼能認出且讀音相近的字，避免連續轉譯和僅能猜出商品類別的提示。
參考 Museum of Brands 的 Guess the Brand Emoji Quiz 認識出題方式，這裡逐題重新撰寫或複審。
執行 python3 tools/emoji-bank.py 可同步 data/brands.js。
"""
import json
from pathlib import Path

TW = {
    "50lan": ("5️⃣0️⃣⛰️🌬️", "50＋嵐（嵐＝山 ⛰️＋風 🌬️）"),
    "711": ("🕖🕚", "早上 7 點（🕖）開到晚上 11 點（🕚）＝7-ELEVEN 名字的由來"),
    "85c": ("8️⃣5️⃣🌡️", "85 度（🌡️）是咖啡最好喝的溫度"),
    "adidas": ("3️⃣➖", "三條線（3️⃣➖）"),
    "apple": ("🍎", "蘋果（🍎）"),
    "bafang": ("8️⃣🧭☁️🥟", "八個方位是「八方」，雲和鍋貼提示八方雲集。"),
    "bk": ("🍔👑", "漢堡加上國王，就是漢堡王。"),
    "c21": ("2️⃣1️⃣💯🏠", "21＋世紀（一百年 💯）＋不動產（🏠）"),
    "carrefour": ("🏠🎵🍀", "家（🏠）樂（音樂的「樂」🎵）福（🍀）"),
    "cashbox": ("💰🗄️", "錢（💰）櫃（櫃子 🗄️）"),
    "chatime": ("🌅🍵👵", "日出（🌅）茶（🍵）太（太太 👵）"),
    "citycafe": ("🏙️☕", "City（🏙️）＋Café（☕）"),
    "coke": ("🔴🐻‍❄️🥤", "紅色汽水與經典廣告裡的北極熊。"),
    "comebuy": ("👋🛒", "Come（過來 👋）Buy（買 🛒）"),
    "converse": ("⭐👟", "星星 Logo（⭐）帆布鞋"),
    "costco": ("👍🏙️➕", "好（👍）市（城市 🏙️）多（➕）"),
    "crocs": ("🐊👟", "品牌名來自 crocodile（鱷魚），鞋子提示品牌類別。"),
    "dimdimsum": ("⚫⚫❤️", "點點（⚫⚫）心（❤️）"),
    "donki": ("🐧🟨🛒", "黃色招牌、藍企鵝吉祥物，以及店裡堆滿商品的購物體驗。"),
    "dontyell": ("🙅😱🫵", "不要（🙅）尖叫（😱）對我（🫵）"),
    "dove": ("🕊️", "Dove＝鴿子（🕊️）"),
    "duoheshui": ("➕👄💧", "多（➕）喝（👄）水（💧）"),
    "esun": ("💎⛰️🏦", "玉石、山、銀行，合起來是玉山銀行。"),
    "etwarm": ("🌅🌲🌲🌲🏠", "東（太陽從東邊出來 🌅）森（三棵樹 🌲🌲🌲）房屋（🏠）"),
    "facebook": ("🙂📖", "Face（🙂）＋Book（📖）"),
    "fami": ("👨‍👩‍👧🏪", "Family＝家人，Mart＝商店，合起來是 FamilyMart（全家）。"),
    "fatdaddy": ("🐷👴", "胖（胖嘟嘟 🐷）老爹（👴）"),
    "ferrari": ("🐴🇮🇹", "義大利（🇮🇹）的躍馬（🐴）"),
    "fet": ("🔭📡", "遠（🔭）傳（📡）"),
    "foodpanda": ("🍔🐼", "Food（🍔）＋Panda（🐼）"),
    "formosaopt": ("💎🏝️👓", "寶（💎）島（🏝️）眼鏡（👓）"),
    "giant": ("🧌🚲", "Giant（巨人 🧌）"),
    "gongcha": ("👑🫖", "貢茶＝進貢給皇帝（👑）的茶（🫖）"),
    "guaiguai": ("😇😇", "乖乖（😇😇）"),
    "haidilao": ("🌊⬇️🎣", "海（🌊）底（⬇️）撈（🎣）"),
    "heysong": ("⚫🌲", "黑（⚫）松（🌲）"),
    "hongyecake": ("🍁🍰", "紅色楓葉提示「紅葉」，再加上蛋糕。"),
    "hsintungyang": ("🆕🌅☀️", "新（🆕）東（日出的東邊 🌅）陽（太陽 ☀️）"),
    "kebuke": ("✅❌✅", "可（✅）不（❌）可（✅）"),
    "kfc": ("👴🍗", "白髮的肯德基爺爺與炸雞。"),
    "kitkat": ("⏸️🍫", "Have a break（休息一下 ⏸️）"),
    "kobayashi": ("🤏🌳🌳👓", "小（🤏）林（兩棵樹 🌳🌳）眼鏡（👓）"),
    "kurasushi": ("🙈🍣", "躲起來是「藏」，再加上壽司。"),
    "kymco": ("💡☀️", "光（💡）陽（太陽 ☀️）"),
    "lacoste": ("🐊", "鱷魚（🐊）"),
    "lambo": ("🐂🇮🇹", "義大利（🇮🇹）的蠻牛（🐂）"),
    "laosichuan": ("👴4️⃣🏞️", "老（👴）四（4️⃣）川（河川 🏞️）"),
    "lego": ("🟥🟨🟦🧱", "用經典的紅、黃、藍積木拼砌。"),
    "line": ("🐻🐰", "熊大（🐻）和兔兔（🐰）"),
    "lottery": ("🇹🇼🌈🎟️", "台灣（🇹🇼）彩（彩虹 🌈）券（🎟️）"),
    "mastercard": ("🔴🟠", "紅、橘兩個圓圈的 Logo"),
    "mcd": ("🤡🍟", "麥當勞叔叔和麥當勞的薯條。"),
    "microsoft": ("🔬🧽", "微（顯微鏡 🔬）軟（軟綿綿的海綿 🧽）＝Micro＋soft"),
    "milksha": ("😵‍💫🧳☀️", "迷（迷路 😵‍💫）客（旅客 🧳）夏（夏天 ☀️）"),
    "misterdonut": ("🤵🍩", "Mister＝先生，Donut＝甜甜圈。"),
    "mms": ("Ⓜ️Ⓜ️", "M＆M（Ⓜ️Ⓜ️）"),
    "msn": ("🦋", "蝴蝶 Logo（🦋）"),
    "muji": ("❌🖨️👍", "無（❌）印（列印 🖨️）良品（👍）"),
    "mywoo": ("🙋🏠🐮", "我（🙋）家（🏠）牛（🐮）排"),
    "nap5": ("🔁😴5️⃣⏰", "再（🔁）睡（😴）5 分鐘（5️⃣⏰）"),
    "nb": ("🆕⚖️", "New（🆕）＋Balance（⚖️）"),
    "net": ("🥅", "NET＝網子（🥅）"),
    "netflix": ("🥅🎞️", "Net（網 🥅）＋Flix（電影 🎞️）"),
    "nokia": ("🐍📱", "貪食蛇（🐍）"),
    "okmart": ("👌🦸", "OK（👌）超（超人 🦸）商"),
    "pacific": ("🌏🌊🏠", "太平洋（地球上最大的海 🌏🌊）房屋（🏠）"),
    "pchome": ("💻🏠", "PC（💻）＋Home（🏠）"),
    "pizzahut": ("🍕🛖", "Pizza Hut 的字面意思是披薩小屋，也就是必勝客。"),
    "redbull": ("🔴🐂", "紅（🔴）牛（🐂）"),
    "rolex": ("👑⌚", "皇冠 Logo（👑）"),
    "samsung": ("3️⃣⭐", "三（3️⃣）星（⭐）— Samsung 在韓文就是「三星」"),
    "shiergo": ("🪨✌️🍲", "石（🪨）二（✌️）鍋（🍲）"),
    "shopee": ("🦐🛒", "蝦子代表「蝦」，購物車提示它是購物平台。"),
    "sihai": ("4️⃣🌊🏊🐉", "四（4️⃣）海（🌊）遊（游泳 🏊）龍（🐉）"),
    "sinyi": ("✉️⚖️🏠", "信（信件 ✉️）義（正義 ⚖️）房屋（🏠）"),
    "sportslottery": ("🇹🇼⚽🎟️", "台灣（🇹🇼）運（運動 ⚽）彩（彩券 🎟️）"),
    "starbucks": ("⭐🦌☕", "Star＝星星，buck＝公鹿，咖啡是品牌的代表商品。"),
    "starlux": ("⭐🌌", "星（⭐）宇（宇宙 🌌）"),
    "subway": ("🚇🥪", "Subway 的字面意思是地下鐵，也是賣潛艇堡的品牌。"),
    "sushiexp": ("🥊🐟🐑", "爭（🥊）鮮（魚 🐟＋羊 🐑）"),
    "sushiro": ("🍣👨", "壽司（🍣）郎（男生 👨）"),
    "swarovski": ("🦢💎", "天鵝是施華洛世奇的標誌，水晶是它的代表商品。"),
    "sym": ("3️⃣☀️", "三（3️⃣）陽（太陽 ☀️）"),
    "taishin": ("🇹🇼🆕🏦", "台灣的「台」加上「新」和銀行。"),
    "taxi": ("🇹🇼🚕🚕🚕", "台灣＋一大隊計程車"),
    "tcat": ("🐈‍⬛🏠⚡📦", "黑貓（🐈‍⬛）宅（🏠）急（⚡）便（📦）"),
    "tcb": ("🤝💰", "合作（🤝）金庫（💰）"),
    "tkk": ("🔝🐸🐸🍗", "上方是「頂」，兩隻青蛙叫「呱呱」，炸雞提示品牌。"),
    "tombear": ("🧸🕹️", "熊是品牌的吉祥物，遊戲搖桿提示它是電子遊樂場。"),
    "tra": ("🇹🇼🚂", "台（🇹🇼）鐵（🚂）"),
    "twhouse": ("🇹🇼🏠", "台灣（🇹🇼）房屋（🏠）"),
    "twitter": ("🔵🐦", "舊版 Twitter 的標誌是一隻藍色小鳥。"),
    "twm": ("🇹🇼🧔📱", "台灣＋大哥（🧔）大（以前把手機叫「大哥大」📱）"),
    "utrust": ("🪺🏠", "鳥巢提示「有巢」，房子是房仲業的提示。"),
    "wantwant": ("🐶🐶", "狗叫聲「汪汪」＝旺旺"),
    "xiaomi": ("🤏🍚", "小（🤏）米（🍚）"),
    "yamaha": ("🎹🏍️", "又做樂器（🎹）又做機車（🏍️）"),
    "youbike": ("🫵🚲", "You（🫵）＋Bike（🚲）"),
    "youtube": ("🫵📺", "You（🫵）＋Tube（舊電視 📺）"),
    "yungching": ("♾️🎉🏠", "永（永遠 ♾️）慶（慶祝 🎉）房屋（🏠）"),
}

US = {
    "711": ("🕖🕚", "Open 7am（🕖）to 11pm（🕚）— the original store hours"),
    "adidas": ("3️⃣➖", "三條線（3️⃣➖）"),
    "apple": ("🍎", "蘋果（🍎）"),
    "applebees": ("🍎🐝", "Apple（🍎）＋bee（🐝）"),
    "bananarepublic": ("🍌🏛️👕", "Banana 是香蕉，政府建築提示 Republic（共和國），衣服提示品牌類別。"),
    "baskin": ("3️⃣1️⃣🍦", "31 種口味是 Baskin-Robbins 的招牌，也藏在標誌裡。"),
    "bestbuy": ("🥇🛍️", "Best（🥇）＋Buy（🛍️）"),
    "bk": ("🍔👑", "Burger（🍔）＋King（👑）"),
    "bluebottle": ("🔵🍾☕", "Blue（藍）＋Bottle（瓶），咖啡提示品牌。"),
    "bww": ("🦬🐺🍗", "Buffalo（水牛 🦬）＋Wild（野 🐺）＋Wings（雞翅 🍗）"),
    "capitalone": ("🏛️1️⃣", "Capital（國會大廈 🏛️）＋One（1️⃣）"),
    "chickfila": ("🐣🫗🅰️", "Chick（小雞 🐣）＋fil（fill 倒滿 🫗）＋A（🅰️）"),
    "chilis": ("🌶️🍔", "Chili＝辣椒，也是 Chili’s 的標誌；漢堡提示它是餐廳。"),
    "chipotle": ("🌶️💨", "Chipotle＝煙燻辣椒（🌶️💨）"),
    "churchs": ("⛪🐔", "Church's（教堂 ⛪）＋Chicken（🐔）"),
    "coke": ("🔴🐻‍❄️", "紅色（🔴）＋北極熊廣告（🐻‍❄️）"),
    "coldstone": ("❄️🪨", "Cold（冷 ❄️）＋Stone（石頭 🪨）"),
    "converse": ("⭐👟", "星星 Logo（⭐）帆布鞋"),
    "costco": ("🌭1️⃣5️⃣0️⃣", "$1.50 hot dog combo（價格幾十年沒漲）"),
    "crackerbarrel": ("🍘🛢️", "Cracker（餅乾 🍘）＋Barrel（木桶 🛢️）"),
    "crocs": ("🐊👟", "品牌名來自 crocodile（鱷魚），鞋子提示品牌類別。"),
    "dollargeneral": ("💵🎖️", "Dollar（💵）＋General（將軍 🎖️）"),
    "dollartree": ("💵🌳", "Dollar（💵）＋Tree（🌳）"),
    "dove": ("🕊️", "Dove＝鴿子（🕊️）"),
    "dq": ("🐄👑", "Dairy（乳牛 🐄）＋Queen（👑）"),
    "dunkin": ("🏀☕", "Dunk（灌籃 🏀）＋咖啡"),
    "elpolloloco": ("🐔🤪", "El Pollo（西班牙文：雞 🐔）＋Loco（瘋狂 🤪）"),
    "exxon": ("❌❌⛽", "名字中連續兩個 X 的加油站品牌。"),
    "facebook": ("🙂📖", "Face（🙂）＋Book（📖）"),
    "familydollar": ("👨‍👩‍👧💵", "Family（家庭 👨‍👩‍👧）＋Dollar（💵）"),
    "ferrari": ("🐴🇮🇹", "義大利（🇮🇹）的躍馬（🐴）"),
    "firehouse": ("🔥🏠🥪", "Fire＋house 是消防站，三明治提示 Firehouse Subs。"),
    "fivebelow": ("5️⃣⬇️", "Five（5️⃣）＋Below（以下 ⬇️）"),
    "fiveguys": ("5️⃣👨🍔", "Five（五）＋Guys（男生）；漢堡是代表商品。"),
    "footlocker": ("🦶🔐", "Foot（腳 🦶）＋Locker（置物櫃 🔐）"),
    "gamestop": ("🎮🛑", "Game（🎮）＋Stop（🛑）"),
    "geico": ("🦎", "壁虎吉祥物（🦎）"),
    "ihop": ("👁️🐇🥞", "Eye 跟 I 同音，兔子會 hop，鬆餅是招牌餐點。"),
    "innout": ("➡️⬅️🍔", "In（進）、Out（出），漢堡提示品牌類別。"),
    "jackinthebox": ("🤡📦🍔", "盒子裡跳出的小丑玩具叫 Jack-in-the-box；漢堡提示餐廳品牌。"),
    "kfc": ("👴🏻🍗", "Colonel Sanders（👴🏻）"),
    "kitkat": ("⏸️🍫", "Have a break（休息一下 ⏸️）"),
    "lacoste": ("🐊", "鱷魚（🐊）"),
    "lambo": ("🐂🇮🇹", "義大利（🇮🇹）的蠻牛（🐂）"),
    "lego": ("🟥🟨🟦🧱", "用經典的紅、黃、藍積木拼砌。"),
    "longhorn": ("📏🐂🥩", "Longhorn 是長角牛，牛排提示品牌類別。"),
    "macys": ("⭐🎈🦃", "紅星 Logo（⭐）＋感恩節大遊行（🎈🦃）"),
    "marathon": ("🏃🏅⛽", "Marathon 就是馬拉松，加油槍提示品牌類別。"),
    "mastercard": ("🔴🟠", "紅、橘兩個圓圈的 Logo"),
    "mcd": ("🤡🍟", "Ronald McDonald（🤡）"),
    "microsoft": ("🔬🧽", "微（顯微鏡 🔬）軟（軟綿綿的海綿 🧽）＝Micro＋soft"),
    "mms": ("Ⓜ️Ⓜ️", "M＆M（Ⓜ️Ⓜ️）"),
    "nb": ("🆕⚖️", "New（🆕）＋Balance（⚖️）"),
    "netflix": ("🥅🎞️", "Net（網 🥅）＋Flix（電影 🎞️）"),
    "oldnavy": ("👴⚓", "Old（老 👴）＋Navy（海軍 ⚓）"),
    "olivegarden": ("🫒🪴", "Olive（🫒）＋Garden（🪴）"),
    "outback": ("🇦🇺🥩", "澳洲內陸叫 outback，牛排提示 Outback Steakhouse。"),
    "pandaexpress": ("🐼🚄", "Panda（🐼）＋Express（快車 🚄）"),
    "petsmart": ("🐶🧠", "Pet（寵物 🐶）＋Smart（聰明 🧠）"),
    "pizzahut": ("🍕🛖", "Pizza＋Hut（小屋 🛖）"),
    "popeyes": ("💥👀", "Pop（💥）＋Eyes（👀）"),
    "raisingcanes": ("⬆️🦯🍗", "Raising（舉起）＋cane（手杖），炸雞提示速食店。"),
    "redbull": ("🔴🐂", "紅（🔴）牛（🐂）"),
    "redlobster": ("🔴🦞", "Red（紅 🔴）＋Lobster（龍蝦 🦞）"),
    "redrobin": ("🔴🐦🍔", "Red＝紅色，robin＝知更鳥，加上招牌漢堡。"),
    "redroof": ("🔴🏠🛏️", "Red roof＝紅屋頂，床提示旅館。"),
    "rolex": ("👑⌚", "皇冠 Logo（👑）"),
    "safeway": ("🔒🛣️", "Safe（🔒）＋Way（🛣️）"),
    "shakeshack": ("🥤🛖", "Shake（奶昔 🥤）＋Shack（小屋 🛖）"),
    "shell": ("🐚", "Shell＝貝殼（🐚）"),
    "smoothieking": ("🍓🥤👑", "水果冰沙是 smoothie，國王是 king。"),
    "sonic": ("🔊💨🍔", "Sonic 和聲音有關，風代表速度，漢堡提示它是速食品牌。"),
    "speedway": ("⚡🛣️", "Speed（速度 ⚡）＋way（路 🛣️）"),
    "starbucks": ("⭐🦌☕", "Star＝星星，buck＝公鹿，咖啡是品牌的代表商品。"),
    "stopandshop": ("🛑🛒", "Stop＝停，Shop＝購物。"),
    "subway": ("🚇🥪", "Subway 的字面意思是地下鐵，也是賣潛艇堡的品牌。"),
    "swarovski": ("🦢💎", "天鵝是施華洛世奇的標誌，水晶是它的代表商品。"),
    "tacobell": ("🌮🔔", "Taco（🌮）＋Bell（🔔）"),
    "target": ("🎯", "靶心 Logo（🎯）"),
    "ups": ("🟤📦", "棕色制服和貨車，加上包裹配送。"),
    "usps": ("🦅✉️", "老鷹 Logo（🦅）＋郵件"),
    "wafflehouse": ("🧇🏠", "Waffle（鬆餅 🧇）＋House（🏠）"),
    "wawa": ("🦆🥪⛽", "Wawa 是加拿大雁（雁鴨類 🦆）的原住民語名字，三明治（🥪）加油站（⛽）"),
    "whataburger": ("❓🍔", "What a（❓）＋burger（🍔）"),
    "whitecastle": ("⚪🏰🍔", "White＝白色，Castle＝城堡，代表商品是小漢堡。"),
    "wingstop": ("🍗🛑", "Wing（雞翅 🍗）＋Stop（停 🛑）"),
    "yamaha": ("🎹🏍️", "又做樂器（🎹）又做機車（🏍️）"),
    "youtube": ("🫵📺", "You（🫵）＋Tube（舊電視 📺）"),
}

def main():
    path = Path(__file__).resolve().parents[1] / 'data' / 'brands.js'
    lines = path.read_text(encoding='utf-8').splitlines(keepends=True)
    seen = set()
    for i, line in enumerate(lines):
        row = line.strip()
        if not row.startswith('{"id"'):
            continue
        brand = json.loads(row.rstrip(','))
        bid = brand['id']
        seen.add(bid)
        for key in ('e', 'ex', 'eu', 'exu'):
            brand.pop(key, None)
        if 'tw' in brand['rg'] and bid in TW:
            brand['e'], brand['ex'] = TW[bid]
        if 'us' in brand['rg']:
            if 'tw' in brand['rg'] and (bid in US or bid in TW):
                brand['eu'], brand['exu'] = US.get(bid, ('', ''))
                if not brand['eu']:
                    del brand['exu']
            elif bid in US:
                brand['e'], brand['ex'] = US[bid]
        # Keep question explanations next to the clue and before general brand notes.
        for key in ('k', 'f'):
            if key in brand:
                brand[key] = brand.pop(key)
        lines[i] = '  ' + json.dumps(brand, ensure_ascii=False) + (',' if row.endswith(',') else '') + '\n'
    unknown = (TW.keys() | US.keys()) - seen
    if unknown:
        raise ValueError(f'Unknown brand IDs: {sorted(unknown)}')
    path.write_text(''.join(lines), encoding='utf-8')
    print(f'Emoji 題庫：台灣 {len(TW)} 題，美國 {len(US)} 題')


if __name__ == '__main__':
    main()
