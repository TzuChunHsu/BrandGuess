// 主題。n 可以依地區給不同名字；u = 解鎖需要的星星數（同一個地區、所有模式的星星加總）；rg = 只在哪些地區出現
export const THEMES = [
  { id: 'cvs',   n: { tw: '超商・量販', us: '超市・賣場' }, i: '🏪', col: '#FF8A3D', u: 0 },
  { id: 'drink', n: '手搖飲',       i: '🧋', col: '#B07A4F', u: 0, rg: ['tw'] },
  { id: 'food',  n: '速食・餐廳',   i: '🍔', col: '#E8453C', u: 0 },
  { id: 'cafe',  n: '咖啡・甜點',   i: '☕', col: '#8B5A34', u: 2 },
  { id: 'life',  n: '藥妝・生活',   i: '🛍️', col: '#E255A1', u: 3 },
  { id: 'tech',  n: '3C・App',      i: '📱', col: '#3D7BFF', u: 5 },
  { id: 'bank',  n: { tw: '銀行・電信', us: '銀行・電信・物流' }, i: '🏦', col: '#1F9D74', u: 7 },
  { id: 'move',  n: { tw: '交通・加油', us: '交通・加油・住宿' },   i: '🛵', col: '#14A3C7', u: 9 },
  { id: 'world', n: '國際名牌',     i: '👟', col: '#2B2B2B', u: 11 },
  { id: 'retro', n: '回憶殺',       i: '📼', col: '#6B5B95', u: 15, hidden: true, rg: ['tw'] }
];

// 地區
export const REGIONS = [
  { id: 'tw', n: '台灣', flag: '🇹🇼', d: '台灣街上常見的品牌' },
  { id: 'us', n: '美國', flag: '🇺🇸', d: '美國街上常見的品牌' }
];

// 模式（題型）。photo = 需要招牌照片
export const MODES = [
  { id: 'sign',   n: '招牌猜猜',   i: '🏪', col: '#FF8A3D', d: '路邊店面，招牌上的字被抹掉了', photo: true },
  { id: 'tiles',  n: '九宮格翻牌', i: '🧩', col: '#3D7BFF', d: '招牌照片蓋起來，一格一格翻開', photo: true },
  { id: 'pixel',  n: '馬賽克招牌', i: '🌫️', col: '#7A5CFF', d: '從超糊的馬賽克慢慢變清楚', photo: true },
  { id: 'pal',    n: '品牌配色',   i: '🎨', col: '#E255A1', d: '只看顏色猜品牌' },
  { id: 'slogan', n: '廣告台詞',   i: '📺', col: '#8E44AD', d: '這句廣告詞是誰的？' },
  { id: 'emoji',  n: 'Emoji 謎題', i: '😂', col: '#E0A100', d: '每個 emoji 代表一個字或一個音，拼出品牌' },
  { id: 'clue',   n: '線索推理',   i: '🕵️', col: '#1F9D74', d: '線索一條一條出現' },
  { id: 'mix',    n: '綜合挑戰',   i: '🎲', col: '#2B2B2B', d: '所有題型混在一起' }
];
