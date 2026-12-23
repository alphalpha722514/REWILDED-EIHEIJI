#!/usr/bin/env python3
"""AR-3：撮ったコマを並べて1枚にする。使い方：python3 -B tools/par-ar3/sheet.py 出力.jpg 列数 切り出し(x0,y0,x1,y1 0〜1) コマ番号,… フォルダ …（フォルダごとに段を替える）"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
out, cols, box, idx, dirs = Path(sys.argv[1]), int(sys.argv[2]), [float(x) for x in sys.argv[3].split(',')], [int(x) for x in sys.argv[4].split(',')], [Path(x) for x in sys.argv[5:]]
tiles = []
for d in dirs:
    rows = json.loads((d/'rows.json').read_text())['rows']; line = []
    for i in idx:
        p = d/f'{i:04}.jpg'
        if not p.exists():
            continue
        a = Image.open(p).convert('RGB'); w, h = a.size; b = [int(box[0]*w), int(box[1]*h), int(box[2]*w), int(box[3]*h)]
        if d.name.endswith('-game'):
            b = [int(.455*w), int(.45*h), int(.545*w), int(.60*h)]
        a = a.crop(b); a = a.resize((300, round(a.height*300/a.width)), Image.LANCZOS); r = rows[i-1] if i else {'id': None, 't': None, 'tail': None}
        ImageDraw.Draw(a).text((3, 2), f"{i} {r['id'] or ('tail' if r['tail'] is not None else '-')} {(r['t'] if r['t'] is not None else r['tail'] or 0):.3f}", fill='yellow'); line.append(a)
    tiles += [line[k:k+cols] for k in range(0, len(line), cols)]
W = max(sum(a.width+3 for a in l) for l in tiles); H = sum(max(a.height for a in l)+3 for l in tiles); s = Image.new('RGB', (W, H), 'black'); y = 0
for l in tiles:
    x = 0
    for a in l:
        s.paste(a, (x, y)); x += a.width+3
    y += max(a.height for a in l)+3
s.save(out, quality=88); print(out, s.size)
