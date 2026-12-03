"""把 tools/new-brands.json 的新品牌插進 data/brands.js 對應的段落（已經有的 id 不動）
    python3 tools/add-brands.py [id ...]    只加指定的 id（不給就全部）"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECTION = {'cvs': '・超商・量販', 'drink': '・手搖飲', 'food': '・速食・餐廳', 'cafe': '・咖啡・甜點', 'life': '・藥妝・生活',
           'tech': '・3C・App', 'bank': '・銀行・電信・郵務', 'move': '・交通・加油', 'world': '・國際名牌', 'retro': '・回憶殺'}
p = os.path.join(ROOT, 'data', 'brands.js')
lines = open(p, encoding='utf-8').read().split('\n')
have = {m.group(1) for l in lines for m in [re.match(r'\s*\{"id": "([^"]+)"', l)] if m}
only = set(sys.argv[1:])
added = []
for nb in json.load(open(os.path.join(ROOT, 'tools', 'new-brands.json'), encoding='utf-8')):
    if nb['id'] in have or (only and nb['id'] not in only):
        continue
    head = ('台灣常見（含在台灣也很常見的國際品牌）' if nb['rg'][0] == 'tw' else '美國限定') + SECTION[nb['th'][0]]
    i = next((k for k, l in enumerate(lines) if l.strip().startswith('//') and head in l), None)
    if i is None:
        head = ('台灣常見（含在台灣也很常見的國際品牌）' if nb['rg'][0] == 'tw' else '美國限定') + SECTION['life']
        i = next(k for k, l in enumerate(lines) if l.strip().startswith('//') and head in l)
    j = i + 1
    while j < len(lines) and lines[j].strip().startswith('{'):
        j += 1
    if not lines[j - 1].rstrip().endswith(','):
        lines[j - 1] = lines[j - 1].rstrip() + ','
    lines.insert(j, '  ' + json.dumps(nb, ensure_ascii=False) + ',')
    added.append(nb['id'])
open(p, 'w', encoding='utf-8').write('\n'.join(lines))
print('added', len(added))
