#!/usr/bin/env python3
"""AR-7：film.py の記録から、音つきの等速の動画と、コマの一覧を作る。使い方：python3 -B tools/par-ar7/media.py video 出力.mp4 記録フォルダ 視点 [幅] ｜ sheet 出力.jpg 視点 名前=記録フォルダ … --t=0,.05,… [--crop=x,y,w,h] [--w=200]"""
import json, subprocess, sys, tempfile, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
A = [a for a in sys.argv[2:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[2:] if a.startswith('--'))
FONT = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf', 15)
if sys.argv[1] == 'video':  # 等速（60コマ/秒、音つき）→ 0.4秒とめる → 1/4 の低速（音なし）
    out, d, view = A[0], Path(A[1]), A[2]; w = A[3] if len(A) > 3 else '960'; R = json.loads((d/'rows.json').read_text()); t = Path(tempfile.mkdtemp()); n = 0
    for rep in (1, 4):
        for i in range(len(R)):
            for _ in range(rep+(24 if rep == 1 and i == len(R)-1 else 0)): (t/f'{n:05}.jpg').symlink_to((d/f'{view}-{i:03}.jpg').resolve()); n += 1
    s = ['-i', str(d/'sound.wav')] if (d/'sound.wav').exists() else []
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '60', '-i', str(t/'%05d.jpg'), *s, '-vf', f'scale={w}:-2', '-c:v', 'libx264', '-crf', '22', '-pix_fmt', 'yuv420p', *(['-c:a', 'aac', '-b:a', '128k', '-af', 'apad', '-t', str(n/60)] if s else []), '-movflags', '+faststart', out], check=True); shutil.rmtree(t); print(out, n, 'コマ', '音あり' if s else '音なし')
elif sys.argv[1] == 'side':  # 横に並べる：side 出力.mp4 視点 名前=記録フォルダ … [--crop=…] [--w=640] [--rate=1,4] [--sound=何番目（0から）]。段と時計を書き入れる。命中で止まる長さが同じ物どうしを並べる
    out, view = A[0], A[1]; L = [a.split('=', 1) for a in A[2:]]; w = int(O.get('w', 640)); c = [float(x) for x in O.get('crop', '0,0,1,1').split(',')]; R = [json.loads((Path(d)/'rows.json').read_text()) for _, d in L]; N = min(map(len, R)); t = Path(tempfile.mkdtemp()); n = 0; big = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf', 22); rates = [int(x) for x in O.get('rate', '1,4').split(',')]
    ims = []
    for i in range(N):
        S = None
        for q, (name, d) in enumerate(L):
            im = Image.open(Path(d)/f'{view}-{i:03}.jpg'); W, H = im.size; im = im.crop((int(c[0]*W), int(c[1]*H), int((c[0]+c[2])*W), int((c[1]+c[3])*H))); h = int(w*im.height/im.width)//2*2; S = S or Image.new('RGB', (w*len(L), h+34), (18, 18, 20)); S.paste(im.resize((w, h), Image.LANCZOS), (q*w, 34)); r = R[q][i]
            ImageDraw.Draw(S).text((q*w+8, 5), name+'　'+({'N1': '第一段', 'N2': '第二段', 'N3': '第三段'}.get(r['id'], '戻り' if r['phase'] == 'tail' else ''))+('（命中で停止）' if r['stop'] > 0 else ''), fill=(255, 255, 255), font=big)
        ims.append(S); S.save(t/f'src{i:03}.jpg', quality=92)
    for rep in rates:
        for i in range(N):
            for _ in range(rep+(24 if i == N-1 else 0)): (t/f'f{n:05}.jpg').symlink_to(t/f'src{i:03}.jpg'); n += 1
    wav = Path(L[int(O['sound'])][1])/'sound.wav' if 'sound' in O and rates[0] == 1 else None; s = ['-i', str(wav)] if wav else []
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '60', '-i', str(t/'f%05d.jpg'), *s, '-c:v', 'libx264', '-crf', '23', '-pix_fmt', 'yuv420p', *(['-c:a', 'aac', '-b:a', '128k', '-af', 'apad', '-t', str(n/60)] if s else []), '-movflags', '+faststart', out], check=True); shutil.rmtree(t); print(out, n, 'コマ', '音 '+L[int(O['sound'])][0] if wav else '音なし')
else:
    out, view = A[0], A[1]; T = [float(x) for x in O['t'].split(',')]; w = int(O.get('w', 200)); c = [float(x) for x in O['crop'].split(',')] if 'crop' in O else None; S = None
    for r, a in enumerate(A[2:]):
        n, d = a.split('=', 1); d = Path(d); R = json.loads((d/'rows.json').read_text()); k0 = next(i for i, x in enumerate(R) if x['id'] == 'N3') if O.get('id', 'N3') == 'N3' else next(i for i, x in enumerate(R) if x['id'] == O['id'])
        for q, t in enumerate(T):
            i = min(len(R)-1, max(0, k0+round(t*60))); im = Image.open(d/f'{view}-{i:03}.jpg'); W, H = im.size
            if c: im = im.crop((int(c[0]*W), int(c[1]*H), int((c[0]+c[2])*W), int((c[1]+c[3])*H)))
            h = int(w*im.height/im.width); S = S or Image.new('RGB', (w*len(T), (h+20)*len(A[2:])), (18, 18, 20)); S.paste(im.resize((w, h), Image.LANCZOS), (q*w, r*(h+20)+20)); ImageDraw.Draw(S).text((q*w+4, r*(h+20)+2), f"{n} {(i-k0)/60:.3f}秒" + (' 停止' if R[i]['stop'] > 0 else ''), fill=(255, 255, 255), font=FONT)
    S.save(out, quality=88); print(out, S.size)
