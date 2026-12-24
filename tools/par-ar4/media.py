#!/usr/bin/env python3
"""AR-4：旧N3・A2・M・V を並べた比較の画像と動画（等速2回→1/4の低速）。使い方：python3 -B tools/par-ar4/media.py 映像のフォルダ 出力フォルダ"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
S, O = Path(sys.argv[1]), Path(sys.argv[2]); O.mkdir(parents=True, exist_ok=True); F = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf', 17)
NAME = {'old': '旧N3（今の本編）', 'A2': 'A2（AR-3 の下書き）', 'M': 'M（AR-4 主候補）', 'V': 'V（速度の比較候補）'}
def load(d): r = json.loads((d/'rows.json').read_text()); return r
t = lambda r: r['t'] if r['id'] == 'N3' else r.get('lt')
def crop(im, view, w, h):
    if view == 'game-pc': W, H = im.size; im = im.crop((int(W*.22), int(H*.30), int(W*.72), int(H*.80)))  # 画面の中央だけ（縮小しない）
    return im.resize((w, h), Image.LANCZOS)
def pair(sub, view, scr, names, w, h, out, start=0, cols=2, end=None, crf=23):
    D = {n: S/sub/f'{n}-{scr}' for n in names}; R = {n: load(D[n]) for n in names}; N = end or max(len(r) for r in R.values()); tmp = Path(tempfile.mkdtemp()); rows = -(-len(names)//cols); v = view.split('-')[0]
    for i in range(start, N):
        im = Image.new('RGB', (w*cols, (h+24)*rows), (16, 16, 18)); q = ImageDraw.Draw(im)
        for k, n in enumerate(names):
            j = min(i, len(R[n])-1); x, y = w*(k % cols), (h+24)*(k//cols); im.paste(crop(Image.open(D[n]/f'{v}-{j:03}.jpg'), view, w, h), (x, y+24)); r = R[n][j]; q.text((x+6, y+3), NAME[n]+'  '+(f"第{r['id'][1]}段 {r['t']:.3f}秒" if r['id'] else f"戻り {r['lt']:.3f}秒" if r.get('lt') else ''), fill=(255, 255, 255), font=F)
        im.save(tmp/f'f{i-start:04}.jpg', quality=90)
    n = 0
    for rep in (1, 1, 4):
        for i in range(N-start):
            for _ in range(rep): (tmp/f'v{n:05}.jpg').symlink_to(tmp/f'f{i:04}.jpg'); n += 1
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-threads', '2', '-framerate', '60', '-i', str(tmp/'v%05d.jpg'), '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(O/out)], check=True); shutil.rmtree(tmp); print(out, (O/out).stat().st_size)
def table(sub, view, scr, names, w, h, times, out):
    im = Image.new('RGB', (w*len(times), (h+24)*len(names)), (16, 16, 18)); q = ImageDraw.Draw(im); v = view.split('-')[0]
    for k, n in enumerate(names):
        d = S/sub/f'{n}-{scr}'; R = load(d); c = [i for i, r in enumerate(R) if (r['id'] == 'N3' or r['phase'] == 'tail') and t(r) is not None]
        for j, x in enumerate(times):
            i = min(c, key=lambda i: abs(t(R[i])-x)); im.paste(crop(Image.open(d/f'{v}-{i:03}.jpg'), view, w, h), (w*j, (h+24)*k+24)); ok = abs(t(R[i])-x) < .02; q.text((w*j+4, (h+24)*k+3), (NAME[n].split('（')[0]+f' {t(R[i]):.3f}秒' if ok else NAME[n].split('（')[0]+' 攻撃は終わり'), fill=(255, 255, 255), font=F)
    im.save(O/out, quality=84); print(out, (O/out).stat().st_size)
ALL = ['old', 'A2', 'M', 'V']; T = [.05, .1, .1333, .15, .1667, .2, .3, .4, .5]
table('rv', 'game-pc', 'pc', ALL, 320, 180, T[:9], 'pc.jpg'); table('rv', 'game', 'sp', ALL, 195, 422, T, 'phone.jpg'); table('rvs', 'front', 'pc', ALL, 240, 240, T, 'front.jpg'); table('rvs', 'side', 'pc', ALL, 240, 240, T, 'side.jpg')
pair('rv', 'game-pc', 'pc', ALL, 640, 360, 'pc.mp4', start=20); pair('rv', 'game', 'sp', ALL, 280, 606, 'phone.mp4', start=20, cols=4); pair('rvs', 'front', 'pc', ALL, 400, 400, 'front.mp4', cols=4); pair('rvs', 'side', 'pc', ALL, 400, 400, 'side.mp4', cols=4); pair('rvc', 'crop', 'pc', ['old', 'M', 'V'], 400, 400, 'chain.mp4', cols=3)
