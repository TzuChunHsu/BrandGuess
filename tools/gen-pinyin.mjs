// 產生 js/pinyin-map.js：常用中文字（Big5 + GB2312）→ 不帶聲調的拼音，用來接受同音錯字（全佳 → 全家）
// 用法：cd tools && npm i pinyin-pro && node gen-pinyin.mjs chars.txt > ../js/pinyin-map.js
import { readFileSync } from 'fs';
import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { pinyin } = require('pinyin-pro');
const chars = [...readFileSync(process.argv[2], 'utf-8').trim()];
const by = new Map();
for (const ch of chars) {
  const all = pinyin(ch, { toneType: 'none', multiple: true, type: 'array' });
  for (const s of new Set(all)) {
    if (!/^[a-zü]+$/.test(s)) continue;
    const k = s.replace('ü', 'v');
    if (!by.has(k)) by.set(k, '');
    by.set(k, by.get(k) + ch);
  }
}
const out = [...by.entries()].sort().map(([k, v]) => k + ':' + v).join('|');
process.stdout.write('// 由 tools/gen-pinyin.mjs 產生，請勿手動修改\nexport const PY = ' + JSON.stringify(out) + ';\n');
