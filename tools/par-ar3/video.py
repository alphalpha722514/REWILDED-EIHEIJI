#!/usr/bin/env python3
"""AR-3：撮ったコマから、等速（60fps）と 1/4 の低速の動画、全コマの一覧を作る。名前は伏せ札にできる。
使い方：python3 -B tools/par-ar3/video.py 撮ったフォルダ 出力フォルダ 札=名前 …（例 X=old）"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
src, out, tags = Path(sys.argv[1]), Path(sys.argv[2]), dict(a.split('=') for a in sys.argv[3:]); out.mkdir(parents=True, exist_ok=True)
VIEWS = {'game': '戦闘カメラ（右後方25°）', 'front': '正面', 'side': '体の右から', 'back': '背面'}
for tag, name in tags.items():
    for view in VIEWS:
        d = src/f'{name}-{view}'
        if not d.exists():
            continue
        rows = json.loads((d/'rows.json').read_text())['rows']; n = len(rows)
        first = next(i+1 for i, r in enumerate(rows) if r['id'] == 'N3')
        w, h = Image.open(d/'0001.jpg').size
        # 戦闘カメラは画面全体と、主人公のまわりの拡大の2つ
        crops = {'': None} if view != 'game' else {'': None, '-zoom': (int(.43*w), int(.42*h), int(.57*w), int(.62*h))}
        for suf, box in crops.items():
            vf = f"crop={box[2]-box[0]}:{box[3]-box[1]}:{box[0]}:{box[1]},scale=720:-2:flags=lanczos" if box else ('scale=1280:-2' if view == 'game' else 'crop=560:680:360:20')
            for k, rate in (('', 60), ('-slow4', 15)):
                subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(rate), '-i', str(d/'%04d.jpg'), '-vf', vf, '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '60', str(out/f'{tag}-{view}{suf}{k}.mp4')], check=True)
        # 全コマの一覧（切替の2コマ前から。命中で止まっているコマは1つだけ）
        idx, seen = [], None
        for i in range(first-2, n+1):
            r = rows[i-1]; key = (r['id'], r['t'], r['tail'])
            if key != seen:
                idx.append(i)
            seen = key
        tiles = []
        for i in idx:
            a = Image.open(d/f'{i:04}.jpg').convert('RGB'); a = a.crop(crops['-zoom']) if view == 'game' else a.crop((400, 40, 880, 690)); a = a.resize((300, round(a.height*300/a.width)), Image.LANCZOS)
            r = rows[i-1]; t = r['t'] if r['t'] is not None else r['tail'] or 0; lab = {'N1': '1st', 'N2': '2nd', 'N3': '3rd', None: 'after'}[r['id']]; ImageDraw.Draw(a).text((4, 3), f'{lab} {t:.3f}s', fill='yellow'); tiles.append(a)
        for part in range(0, len(tiles), 24):
            t = tiles[part:part+24]; W, H = t[0].size; s = Image.new('RGB', (8*(W+3), -(-len(t)//8)*(H+3)))
            for j, a in enumerate(t):
                s.paste(a, (j % 8*(W+3), j//8*(H+3)))
            s.save(out/f'{tag}-{view}-frames{part//24+1}.jpg', quality=86)
    print(tag, 'ok')
