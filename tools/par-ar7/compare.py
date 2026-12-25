#!/usr/bin/env python3
"""AR-7：film.py の映像を、4つ（旧・M・X・Y）で横に並べた比較動画と一覧の画像にする。等速（60コマ/秒）を2回、続けて 1/4 の低速。
使い方：python3 -B tools/par-ar7/compare.py 映像のフォルダ 出力フォルダ 組=視点[:幅x高さ] …   例：all=game:640x360 phone=game:300x650"""
import glob, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
NAMES = [('old', '旧 第三段（今の本編）'), ('M', 'M（AR-4 の基準）'), ('X', 'X（前の候補 AR-5）'), ('Y', 'Y（新しい候補 AR-7）')]
fonts = [f for f in glob.glob('/usr/share/fonts/**/*.[to]t[cf]', recursive=True) if any(k in f.lower() for k in ('cjk', 'ipa', 'gothic', 'jp'))]; F = ImageFont.truetype(sorted(fonts)[0], 15) if fonts else None
def clock(r): return f"第{'一二三'[int(r['id'][1])-1]}段 {r['t']:.3f}秒" if r['id'] else (f"戻り {r['lt']:.3f}秒" if r.get('lt') else '攻撃の後')
def load(d, view, i): # game+ は、画面全体（game）の主人公のまわりだけを切り出した拡大
    if not view.endswith('+'): return Image.open(d/f'{view}-{i:03}.jpg')
    im = Image.open(d/f'{view[:-1]}-{i:03}.jpg'); w, h = im.size; return im.crop((round(w*.26), round(h*.42), round(w*.66), round(h*.82))) if w > h else im.crop((round(w*.05), round(h*.32), round(w*.95), round(h*.72)))
def text(q, x, y, s): q.text((x, y), s, fill=(255, 255, 255), font=F)
def cell(d, view, i, rows, size, name):
    i = min(i, len(rows)-1); w, h = size; S = Image.new('RGB', (w, h+22), (18, 18, 20)); im = load(d, view, i); k = min(w/im.width, h/im.height); im = im.resize((round(im.width*k), round(im.height*k)), Image.LANCZOS); S.paste(im, ((w-im.width)//2, 22)); r = rows[i]
    text(ImageDraw.Draw(S), 5, 2, f"{name}  {clock(r)}"+('（命中で停止）' if r['stop'] > 0 else '')); return S
for arg in sys.argv[3:]:
    key, rest = arg.split('='); view, _, wh = rest.partition(':'); size = tuple(map(int, (wh or '480x480').split('x'))); D = [(src/key/f'{n}-{"sp" if key.startswith("phone") else "pc"}', lab) for n, lab in NAMES]; D = [(d, lab, json.loads((d/'rows.json').read_text())) for d, lab in D if (d/'rows.json').exists()]
    N = max(len(r) for *_, r in D); cols = 2 if size[0] > size[1] else len(D); W, H = size[0]*cols, (size[1]+22)*-(-len(D)//cols); t = Path(tempfile.mkdtemp())
    for i in range(N):
        S = Image.new('RGB', (W, H), (18, 18, 20))
        for c, (d, lab, rows) in enumerate(D): S.paste(cell(d, view, i, rows, size, lab), (size[0]*(c % cols), (size[1]+22)*(c//cols)))
        S.save(t/f's{i:03}.jpg', quality=92)
    n = 0
    for rep in (1, 1, 4):
        for i in range(N):
            for _ in range(rep): (t/f'{n:05}.jpg').symlink_to(t/f's{i:03}.jpg'); n += 1
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '60', '-i', str(t/'%05d.jpg'), '-c:v', 'libx264', '-crf', '28', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out/f'{key}-{view.replace("+", "-zoom")}.mp4')], check=True); shutil.rmtree(t)
    # 一覧：第三段の 0.00〜0.60秒を、同じ時計のコマで縦に4案、横に時間
    want = [0, .033, .067, .1, .133, .15, .167, .2, .25, .3, .4, .5, .6]; w, h = (160, 347) if key.startswith('phone') else (256, 144) if size[0] > size[1] else (170, 170); T = Image.new('RGB', (w*len(want), (h+20)*len(D)), (18, 18, 20)); q = ImageDraw.Draw(T); S2 = ImageFont.truetype(sorted(fonts)[0], 11) if fonts else None
    for a, (d, lab, rows) in enumerate(D):
        cand = [(i, (r['t'] if r['id'] == 'N3' else r.get('lt') or 9)) for i, r in enumerate(rows) if r['id'] == 'N3' or (r.get('lt') and any(z['id'] == 'N3' for z in rows[:i]))]
        for b, tt in enumerate(want):
            if not cand: continue
            i, tv = min(cand, key=lambda v: (abs(v[1]-tt), v[0])); im = load(d, view, i); k = max(w/im.width, h/im.height); im = im.resize((round(im.width*k), round(im.height*k)), Image.LANCZOS); x0, y0 = (im.width-w)//2, (im.height-h)//2; T.paste(im.crop((x0, y0, x0+w, y0+h)), (w*b, (h+20)*a+20)); q.text((w*b+3, (h+20)*a+3), f"{lab[:1]} {tv:.3f}秒", fill=(255, 255, 255), font=S2)
    T.save(out/f'{key}-{view.replace("+", "-zoom")}.jpg', quality=88); print(key, view, N, 'コマ', (out/f'{key}-{view.replace("+", "-zoom")}.mp4').stat().st_size//1024, 'KB')
