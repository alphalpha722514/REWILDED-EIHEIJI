#!/usr/bin/env python3
"""AR-7：匿名審査の資料（一覧の画像と動画）を作る。名前はその場で乱数の記号に替え、対応は別のファイルに置く。使い方：python3 -B tools/par-ar7/blind.py 映像のフォルダ 出力フォルダ 対応.json"""
import json, random, subprocess, sys, tempfile, shutil
from pathlib import Path
from PIL import Image, ImageDraw
src, out, mapping = map(Path, sys.argv[1:4]); names = ['Y', 'Z']; lab = ['ア', 'イ']; eng = {'ア': 'a', 'イ': 'i', 'ウ': 'u', 'エ': 'e'}
m = json.loads(mapping.read_text()) if mapping.exists() else dict(zip(random.SystemRandom().sample(names, 2), lab)); mapping.write_text(json.dumps(m, ensure_ascii=False)); out.mkdir(parents=True, exist_ok=True)
def clock(r): return f"第{r['id'][1]}段 {r['t']:.3f}秒" if r['id'] else (f"戻り {r['lt']:.3f}秒" if r.get('lt') else '攻撃の後')
from PIL import ImageFont
import glob
font = next((f for f in glob.glob('/usr/share/fonts/**/*.[to]t[cf]', recursive=True) if 'CJK' in f or 'ipa' in f.lower() or 'Noto' in f and 'JP' in f), None); F = ImageFont.truetype(font, 15) if font else None
def frames(d):
    rows = json.loads((d/'rows.json').read_text()); k = next(i for i, r in enumerate(rows) if r['id'] == 'N3'); return rows, k
def sheet(d, view, file, size, cols, idx, crop=None):  # crop＝(x,y,幅,高さ) の割合
    rows, _ = frames(d); w, h = size; R = -(-len(idx)//cols); S = Image.new('RGB', (w*cols, (h+22)*R), (18, 18, 20)); q = ImageDraw.Draw(S)
    for n, i in enumerate(idx):
        x, y = w*(n % cols), (h+22)*(n//cols); im = Image.open(d/f'{view}-{i:03}.jpg'); im = im.crop(tuple(int(v) for v in (crop[0]*im.width, crop[1]*im.height, (crop[0]+crop[2])*im.width, (crop[1]+crop[3])*im.height))) if crop else im; S.paste(im.resize((w, h), Image.LANCZOS), (x, y+22)); t = clock(rows[i]) + ('（命中で停止）' if rows[i]['stop'] > 0 else '')
        q.text((x+5, y+2), t if F else t.encode('ascii', 'ignore').decode(), fill=(255, 255, 255), font=F)
    S.save(file, quality=88)
def uniq(rows, a, b): # 命中の停止で同じ時計が続くコマは2つまで
    r = []; seen = {}
    for i in range(a, b):
        k = rows[i]['key'] or i; seen[k] = seen.get(k, 0)+1
        if seen[k] <= 2: r.append(i)
    return r
def video(d, view, file, a, b, scale):
    t = Path(tempfile.mkdtemp()); n = 0
    for rep in (1, 1, 4): # 等速を2回、その後 1/4 の低速
        for i in range(a, b):
            for _ in range(rep): (t/f'{n:05}.jpg').symlink_to((d/f'{view}-{i:03}.jpg').resolve()); n += 1
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '60', '-i', str(t/'%05d.jpg'), '-vf', f'scale={scale}:-2', '-c:v', 'libx264', '-crf', '22', '-pix_fmt', 'yuv420p', str(file)], check=True); shutil.rmtree(t)
# 段階1（動きだけ。斬撃の帯・光・粒・音なし）→ 段階2（演出込み）の順に見せる
SETS = [('moPC', 'pc', 'game', 'step1/1-pc', (640, 360), 4), ('moSP', 'sp', 'game', 'step1/2-phone', (312, 675), 8), ('moPC', 'pc', 'front', 'step1/3-front', (320, 320), 8), ('moPC2', 'pc', 'side', 'step1/3-side', (320, 320), 8), ('moPC2', 'pc', 'back', 'step1/3-back', (320, 320), 8),
        ('fxPC', 'pc', 'game', 'step2/1-pc', (640, 360), 4), ('fxSP', 'sp', 'game', 'step2/2-phone', (312, 675), 8), ('miss', 'pc', 'game', 'step2/3-miss', (640, 360), 4), ('early', 'pc', 'game', 'step2/4-early', (640, 360), 4), ('chain', 'pc', 'game', 'step2/5-next-attack', (640, 360), 4)]
for s in ('step1', 'step2'): (out/s).mkdir(exist_ok=True)
for n, L in m.items():
    for key, scr, view, tag, size, cols in SETS:
        d = src/key/f'{n}-{scr}'
        if not (d/'rows.json').exists(): continue
        rows, k = frames(d); e = eng[L]; I = uniq(rows, 0 if key in ('chain', 'walk') else max(0, k-3), len(rows)); j = next((i for i, r in enumerate(rows) if i > k and r['id'] == 'N1'), None) if key == 'chain' else None
        if j: I = [i for i in I if i >= j-4]
        if key == 'walk': I = [i for i in I if not rows[i]['id']] or I
        I = (I[:24]+I[24::3])[:32]; per = 16 if size[0] > 400 or scr == 'sp' else 32
        for q in range(0, len(I), per): sheet(d, view, out/f'{tag}-{e}-{q//per+1}.jpg', size, cols, I[q:q+per])
        if key in ('moPC', 'fxPC') and view == 'game': sheet(d, view, out/f'{tag}-zoom-{e}.jpg', (400, 400), 8, I[:32], (.27, .3, .34, .604))
        video(d, view, out/f'{tag}-{e}.mp4', 0, len(rows), 960 if size[0] > 400 else 390 if scr == 'sp' else 480)
print('font', font, len(list(out.rglob('*.*'))), '個')
