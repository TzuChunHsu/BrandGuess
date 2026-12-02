// 產生 js/s2t-map.js：簡體字 → 繁體字（比對答案前統一轉換，打簡體也算對）
// 用法：cd tools && npm i opencc-js && node gen-s2t.mjs chars.txt > ../js/s2t-map.js
import { readFileSync } from 'fs';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const OpenCC = require('opencc-js');
const t2s = OpenCC.Converter({ from: 'tw', to: 'cn' });
const chars = [...readFileSync(process.argv[2], 'utf-8').trim()];
const map = new Map();
for (const ch of chars) {
  const s = t2s(ch);
  if (s !== ch && [...s].length === 1 && !map.has(s)) map.set(s, ch);
}
let a = '', b = '';
for (const [s, t] of map) { a += s; b += t; }
process.stdout.write('// 由 tools/gen-s2t.mjs 產生，請勿手動修改\nexport const S2T_FROM = ' + JSON.stringify(a) + ';\nexport const S2T_TO = ' + JSON.stringify(b) + ';\n');
