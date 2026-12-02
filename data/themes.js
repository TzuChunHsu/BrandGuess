// 主題格。u = 解鎖需要的星星數；only = 這個主題固定出的題型；hidden = 解鎖前顯示成「？？？」
export const THEMES = [
  { id: 'cvs',    n: '超商・量販',   i: '🏪', col: '#FF8A3D', u: 0 },
  { id: 'drink',  n: '手搖飲',       i: '🧋', col: '#B07A4F', u: 0 },
  { id: 'food',   n: '速食・餐廳',   i: '🍔', col: '#E8453C', u: 0 },
  { id: 'emoji',  n: 'Emoji 謎題',   i: '😂', col: '#F2B705', u: 0, only: 'emoji' },
  { id: 'cafe',   n: '咖啡・甜點',   i: '☕', col: '#8B5A34', u: 2 },
  { id: 'life',   n: '藥妝・生活',   i: '🛍️', col: '#E255A1', u: 3 },
  { id: 'slogan', n: '經典廣告詞',   i: '📺', col: '#8E44AD', u: 4, only: 'slogan' },
  { id: 'tech',   n: '3C・App',      i: '📱', col: '#3D7BFF', u: 6 },
  { id: 'bank',   n: '銀行・電信',   i: '🏦', col: '#1F9D74', u: 8 },
  { id: 'move',   n: '交通・汽機車', i: '🛵', col: '#14A3C7', u: 10 },
  { id: 'world',  n: '國際名牌',     i: '👟', col: '#2B2B2B', u: 12 },
  { id: 'japan',  n: '日本旅遊',     i: '🗾', col: '#D7263D', u: 15 },
  { id: 'retro',  n: '回憶殺',       i: '📼', col: '#6B5B95', u: 20, hidden: true }
];
