#!/usr/bin/env python3
"""AR-3：同じ条件のコマを横に並べた比較の動画（等速のあと 1/4 の低速）と一覧の画像。使い方：python3 -B tools/par-ar3/compare.py 撮ったフォルダ 出力の頭 視点 名前=札 …"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
src, head, view, tags = Path(sys.argv[1]), sys.argv[2], sys.argv[3], [a.split('=') for a in sys.argv[4:]]
font = ImageFont.load_default(size=26); small = ImageFont.load_default(size=20); tmp = Path(tempfile.mkdtemp(dir=src)); n = None; R = {}
for name, _ in tags:
    R[name] = json.loads((src/f'{name}-{view}'/'rows.json').read_text())['rows']; n = min(n or 999, len(R[name]))
def cell(name, label, i, w=420):
    a = Image.open(src/f'{name}-{view}'/f'{i:04}.jpg').convert('RGB'); W, H = a.size
    a = a.crop((int(.435*W), int(.43*H), int(.565*W), int(.62*H))) if view == 'game' else a.crop((400, 30, 900, 700)); a = a.resize((w, round(a.height*w/a.width)), Image.LANCZOS)
    r = R[name][i-1]; t = r['t'] if r['t'] is not None else r['tail'] or 0; d = ImageDraw.Draw(a); d.rectangle((0, 0, w, 32), fill='#111'); d.text((6, 2), label, font=font, fill='white'); d.text((w-150, 6), {'N1': '1st', 'N2': '2nd', 'N3': '3rd', None: 'after'}[r['id']]+f' {t:.3f}s', font=small, fill='#ffd84a'); return a
for i in range(1, n+1):
    c = [cell(a, b, i) for a, b in tags]; s = Image.new('RGB', (sum(x.width for x in c)//2*2, c[0].height//2*2)); x = 0
    for a in c:
        s.paste(a, (x, 0)); x += a.width
    s.save(tmp/f'{i:04}.jpg', quality=92)
for k, rate in (('a', 60), ('b', 15)):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(rate), '-i', str(tmp/'%04d.jpg'), '-c:v', 'libx264', '-crf', '28', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-r', '60', str(tmp/f'{k}.mp4')], check=True)
(tmp/'l.txt').write_text(f"file '{tmp}/a.mp4'\nfile '{tmp}/a.mp4'\nfile '{tmp}/b.mp4'\n")
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(tmp/'l.txt'), '-c', 'copy', head+'.mp4'], check=True)
f = next(i+1 for i, r in enumerate(R[tags[0][0]]) if r['id'] == 'N3'); pick = [f+d for d in (0, 5, 7, 8, 13, 14, 16, 20, 25, 28, 32, 36, 42)]; pick = [p for p in pick if p <= n]; s = None
for j, (a, b) in enumerate(tags):
    c = [cell(a, b, i, 230) for i in pick]
    s = s or Image.new('RGB', (232*len(pick), (c[0].height+2)*len(tags)))
    for k, im in enumerate(c):
        s.paste(im, (232*k, j*(im.height+2)))
s.save(head+'.jpg', quality=82); shutil.rmtree(tmp); print(head, Path(head+'.mp4').stat().st_size, Path(head+'.jpg').stat().st_size)
