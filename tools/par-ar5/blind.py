#!/usr/bin/env python3
"""AR-5（AR-4 の写し）：匿名審査の資料（一覧の画像と動画）を作る。名前はその場で乱数の記号に替え、対応は別のファイルに置く。使い方：python3 -B tools/par-ar5/blind.py 映像のフォルダ 出力フォルダ 対応.json"""
import json, random, subprocess, sys, tempfile, shutil
from pathlib import Path
from PIL import Image, ImageDraw
src, out, mapping = map(Path, sys.argv[1:4]); names = ['old', 'A2', 'M', 'V']; lab = ['ア', 'イ', 'ウ', 'エ']; eng = {'ア': 'a', 'イ': 'i', 'ウ': 'u', 'エ': 'e'}
m = json.loads(mapping.read_text()) if mapping.exists() else dict(zip(random.SystemRandom().sample(names, 4), lab)); mapping.write_text(json.dumps(m, ensure_ascii=False)); out.mkdir(parents=True, exist_ok=True)
def clock(r): return f"第{r['id'][1]}段 {r['t']:.3f}秒" if r['id'] else (f"戻り {r['lt']:.3f}秒" if r.get('lt') else '攻撃の後')
from PIL import ImageFont
import glob
font = next((f for f in glob.glob('/usr/share/fonts/**/*.[to]t[cf]', recursive=True) if 'CJK' in f or 'ipa' in f.lower() or 'Noto' in f and 'JP' in f), None); F = ImageFont.truetype(font, 15) if font else None
def frames(d):
    rows = json.loads((d/'rows.json').read_text()); k = next(i for i, r in enumerate(rows) if r['id'] == 'N3'); return rows, k
def sheet(d, view, file, size, cols, idx, crop=None):
    rows, _ = frames(d); w, h = size; R = -(-len(idx)//cols); S = Image.new('RGB', (w*cols, (h+22)*R), (18, 18, 20)); q = ImageDraw.Draw(S)
    for n, i in enumerate(idx):
        x, y = w*(n % cols), (h+22)*(n//cols); im = Image.open(d/f'{view}-{i:03}.jpg'); S.paste(im.resize((w, h), Image.LANCZOS), (x, y+22)); t = clock(rows[i]) + ('（命中で停止）' if rows[i]['stop'] > 0 else '')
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
for n, L in m.items():
    e = eng[L]; d = src/'rv'/f'{n}-pc'; rows, k = frames(d); I = uniq(rows, k-3, len(rows)); I = I[:27]+I[27::3]
    sheet(d, 'game', out/f'{e}-1-pc-game-1.jpg', (640, 360), 4, I[:16]); sheet(d, 'game', out/f'{e}-1-pc-game-2.jpg', (640, 360), 4, I[16:32]); video(d, 'game', out/f'{e}-1-pc-game.mp4', 0, len(rows), 960)
    d = src/'rv'/f'{n}-sp'; rows, k = frames(d); I = uniq(rows, k-3, len(rows)); I = I[:27]+I[27::3]; sheet(d, 'game', out/f'{e}-2-phone-1.jpg', (312, 675), 8, I[:16]); sheet(d, 'game', out/f'{e}-2-phone-2.jpg', (312, 675), 8, I[16:32]); video(d, 'game', out/f'{e}-2-phone.mp4', 0, len(rows), 390)
    d = src/'rvs'/f'{n}-pc'; rows, k = frames(d); I = [i for i in uniq(rows, 0, len(rows)) if rows[i]['stop'] <= 0 or i == 0 or rows[i-1]['key'] != rows[i]['key']]; I = I[:24]+I[24::3]
    for v in ('front', 'side'): sheet(d, v, out/f'{e}-3-{v}.jpg', (320, 320), 8, I[:32]); video(d, v, out/f'{e}-3-{v}.mp4', 0, len(rows), 480)
    d = src/'rvm'/f'{n}-pc'; rows, k = frames(d); sheet(d, 'crop', out/f'{e}-4-miss.jpg', (320, 320), 8, list(range(0, len(rows), 2))[:24]); video(d, 'crop', out/f'{e}-4-miss.mp4', 0, len(rows), 480)
    d = src/'rvc'/f'{n}-pc'
    if d.exists(): rows, k = frames(d); j = next(i for i, r in enumerate(rows) if r['id'] == 'N1'); I = list(range(j-4, min(len(rows), j+20))); sheet(d, 'crop', out/f'{e}-5-chain-game.jpg', (320, 320), 8, I); sheet(d, 'front', out/f'{e}-5-chain-front.jpg', (320, 320), 8, I); video(d, 'crop', out/f'{e}-5-chain.mp4', 0, len(rows), 480)
print('font', font, sorted(p.name for p in out.iterdir()))
