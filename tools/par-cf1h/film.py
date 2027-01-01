#!/usr/bin/env python3
"""CF-1-H：強攻撃の比較の動画。左＝前の版（CF-1-F）、右＝作り直し。同じ敵・同じ入力・同じ時計。技ごとに、ふつうの速さ → 4分の1の速さ。
使い方：python3 -B tools/par-cf1h/film.py 比較版.html 出力.mp4 [--view=game|side|front] [--plain＝動きだけ（斬撃の帯・粒を消す）] [--foes=0|1|5] [--blind＝版の名前を A・B にする。--swap で左右を入れ替える] [--ki＝走りからの第一段の沈みの比較]"""
import asyncio, base64, io, json, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; ARGV = sys.argv; A = [a for a in ARGV[1:] if not a.startswith('--')]; O = dict((a[2:].split('=', 1)+['1'])[:2] for a in ARGV[1:] if a.startswith('--'))
sys.path.insert(0, str(HERE)); sys.argv = ['x', 'x', 'x']; import lab as L, judge as C; sys.argv = ARGV; ev = L.ev
import importlib.util; sp = importlib.util.spec_from_file_location('look', HERE.parent/'par-ki20r'/'look.py'); look = importlib.util.module_from_spec(sp); sp.loader.exec_module(look)
from PIL import Image, ImageDraw
V = O.get('view', 'game'); CROP = {'game': (.30, .24, .66, .80)}.get(V, (.12, .0, .88, 1)); W = 620
NAME = {'NH0': '強攻撃だけ（前へ跳んで振り下ろす）', 'NH1': '通常1回 → 強攻撃（突進して薙ぐ）', 'NH2': '通常2回 → 強攻撃（回って薙ぐ）', 'Z→NH0': '通常3回 → 強攻撃（担ぎ上げて跳ぶ）'}
async def main():
    from playwright.async_api import async_playwright
    html = Path(A[0]).read_text(encoding='utf-8'); n = int(O.get('foes', 1)); foes = {0: [], 1: [['monkey', 0, 1.7]], 5: [['monkey', a, 1.6] for a in (-72, -36, 0, 36, 72)]}[n]
    JOBS = {k: {**C.seq(k), **({'foes': foes, 'hold': True} if foes else {}), 'draw': True, 'shots': True} for k in NAME}; who = [('old', '前の版（CF-1-F）'), ('new', '作り直し（CF-1-H）')]
    if 'ki' in O: NAME.clear(); NAME.update({f'走り{f}': f'走りながら通常攻撃（走り始めて{f}コマ目）' for f in (46, 53, 56)}); JOBS = {k: {'press': [[.1, 'L']], 'secs': .9, 'move': 'w', 'lead': int(k[2:]), 'at': '開けた所', 'draw': True, 'shots': True} for k in NAME}; who = [('off', '直す前'), ('B', '直した版（KI-20R）')]
    if 'swap' in O: who = who[::-1]
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=L.K.J.ARGS, chromium_sandbox=False)
        async def one(m):
            ctx, p = await L.K.J.lab.page(b, html.replace(*L.K.J.TIE), 'par-cf1', view=(1280, 720) if V == 'game' else (960, 540), dsf=1, clean=False); await ev(p, L.pose()+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, L.K.J.SETUP); await ev(p, "__cf1f.set('fix',{run:true});__cf1.set('C');0"); await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0'); await ev(p, look.CAMJS); at = json.loads(await ev(p, 'JSON.stringify(__pose.spots())')); r = {}
            await ev(p, f"__ki20.set('{'off' if m == 'off' else 'B'}');__cf1h.set({str(m != 'old').lower()});window.__cam={json.dumps(None if V == 'game' else V)};window.__plain={str('plain' in O).lower()};0")
            for k, sc in JOBS.items(): r[k] = json.loads(await ev(p, f"JSON.stringify(__pose.go({json.dumps({**sc, 'at': [*at[sc['at']]]})}))"))
            await ctx.close(); return r
        R = await asyncio.gather(*[one(m) for m, _ in who]); await b.close()
    f1, f2 = look.font(22), look.font(16); t = Path(tempfile.mkdtemp()); k0 = 0
    for k in JOBS:
        st = [next(i for i, x in enumerate(r[k]['R']) if x['id'])-8 for r in R]; N = min(len(r[k]['shots'])-s for r, s in zip(R, st)); pics = []
        for i in range(N):
            im = None
            for j, (r, s) in enumerate(zip(R, st)):
                q = Image.open(io.BytesIO(base64.b64decode(r[k]['shots'][s+i].split(',')[1]))).convert('RGB'); w, h = q.size; q = q.crop((round(w*CROP[0]), round(h*CROP[1]), round(w*CROP[2]), round(h*CROP[3]))); q = q.resize((W, round(W*q.size[1]/q.size[0])))
                if im is None: im = Image.new('RGB', (W*2+8, q.size[1]+62), (17, 17, 19)); d = ImageDraw.Draw(im); d.text((10, 5), NAME[k]+('　動きだけ' if 'plain' in O else ''), font=f1, fill=(255, 236, 200))
                im.paste(q, (j*(W+8), 62)); d.text((j*(W+8)+10, 36), 'AB'[j] if 'blind' in O else who[j][1], font=f2, fill=(200, 210, 220) if 'blind' in O else (150, 220, 160) if who[j][0] in ('new', 'B') else (230, 170, 150))
            f = t/f'{k0:02}-{i:03}.jpg'; im.save(f, quality=90); pics.append((f, im))
        for rep in (1, 4):
            for i, (f, im) in enumerate(pics):
                g = f
                if rep == 4: g = t/f'{f.stem}s.jpg'; ImageDraw.Draw(im).text((im.width-130, 8), '4分の1の速さ', font=f2, fill=(255, 210, 120)); im.save(g, quality=90)
                for _ in range(rep+(15 if i == N-1 else 0)): (t/f'v{COUNT[0]:05}.jpg').symlink_to(g); COUNT[0] += 1
        k0 += 1
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '60', '-i', str(t/'v%05d.jpg'), '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', A[1]], check=True); print(A[1], COUNT[0], 'コマ', Path(A[1]).stat().st_size)
COUNT = [0]
if __name__ == '__main__': asyncio.run(main())
