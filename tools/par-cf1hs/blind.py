#!/usr/bin/env python3
"""CF-1-H-S：版の名前を隠した比較の絵。①等速のコマ（1/60秒ごと。0.30〜0.60秒の全部）を、真横（動きだけ）と遊ぶカメラ（敵1体・演出あり）で ②刃の通り道の図（1/60秒ごとの鉈の位置を真横から重ねた物。線の間が広いほど速い）。技ごとに並びを変え、答えは別の所へ書く。
使い方：python3 -B tools/par-cf1hs/blind.py 絵のフォルダ 答え.json 版,版[,…]（H＝基準版・A・B） [--seed=1]"""
import asyncio, json, math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import bench as S; C, L, ev = S.C, S.L, S.ev
ARG = [a for a in sys.argv[1:] if not a.startswith('--')]; SEED = int(next((a[7:] for a in sys.argv if a.startswith('--seed=')), 1)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'par-ki20r')); sys.argv = ['x', 'x', 'x']; import look
from PIL import Image, ImageDraw
KEY = {'H': 'new+', 'A': 'newA+', 'B': 'newB+'}; TITLE = {'NH0・ふつう': '1_strong_only', 'Z→NH0・ふつう': '2_after_three'}
def path(rows, f):  # 刃の通り道（真横。右が前）
    W, H, k = 560, 520, 190; im = Image.new('RGB', (W*len(rows), H+34), (24, 24, 27)); d = ImageDraw.Draw(im); ft = look.font(18)
    for i, (n, R) in enumerate(rows):
        X = [x for x in R if x['id'] == 'NH0']; z0, x0, fa = X[0]['z'], X[0]['x'], X[0]['fa']; P = lambda x, b: (i*W+150+k*((x['x']-x0)*math.sin(fa)+(x['z']-z0)*math.cos(fa)+x['B'][b][2]), 34+H-60-k*(x['B'][b][1]))
        d.text((i*W+10, 6), f'{n}   0.30-0.55s, every 1/60s', font=ft, fill=(255, 236, 200)); d.line([(i*W+10, 34+H-60), (i*W+W-20, 34+H-60)], fill=(90, 90, 90))
        for x in X:
            if .298 <= x['t'] <= .552:
                u = (x['t']-.3)/.25; c = (int(90+165*u), int(190-90*u), int(255-200*u)); a, b = P(x, 'grip'), P(x, 'tip'); d.line([a, b], fill=c, width=4); d.ellipse([b[0]-4, b[1]-4, b[0]+4, b[1]+4], fill=c); h = P(x, 'head'); d.ellipse([h[0]-3, h[1]-3, h[0]+3, h[1]+3], outline=(200, 200, 200))
    im.save(f)
async def main():
    from playwright.async_api import async_playwright
    out = Path(ARG[0]); out.mkdir(parents=True, exist_ok=True); rnd = random.Random(SEED); ans = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=L.K.J.ARGS, chromium_sandbox=False)
        async def one(k):
            ctx, p, spots = await L.K.open_page(b, S.parts()); await p.set_viewport_size({'width': 1280, 'height': 720}); await p.wait_for_timeout(300); await ev(p, look.CAMJS); V = ARG[2].split(','); rnd2 = random.Random(SEED*7+len(k)); rnd2.shuffle(V); ans[TITLE[k]] = dict(zip('PQR', V)); at = [*spots['開けた所']]; tracks = []
            for view, foes in (('side', []), ('game', [['monkey', 0, 1.7]])):
                rows = []
                for n, v in zip('PQR', V):
                    sc = {**C.G['受付'][k], 'at': at, 'draw': True, 'shots': True, **({'foes': foes, 'hold': True} if foes else {})}; sc['press'] = [[round(x[0]+L.K.EPS, 5), *x[1:]] for x in sc['press']]
                    await ev(p, L.K.RESET); await ev(p, S.SET(KEY[v])); await ev(p, f"window.__cam={json.dumps(None if view == 'game' else view)};window.__plain={str(view != 'game').lower()};window.__camAt=null;0"); r = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(sc)}))')); i = next(i for i, x in enumerate(r['R']) if x['id'] == 'NH0'); f0 = r['R'][i]['f']; Q = [(x['f']-f0, s) for x, s in zip(r['R'][i:], r['shots'][i:])]; Q = [q for q in Q if .29 < q[0] < (.62 if view == 'side' else .68)]; n9 = 10
                    rows += [(f'{n} ({a//n9+1})', [(f'{t:.3f}', s) for t, s in Q[a:a+n9]]) for a in range(0, len(Q), n9)]
                    if view == 'side': tracks.append((n, r['R']))
                look.strip(rows, out/f'{TITLE[k]}_{view}.jpg', size=(196, 190), crop=(.33, .28, .60, .76) if view == 'game' else (.22, .0, .80, 1))
            path(tracks, out/f'{TITLE[k]}_blade-path.png'); await ctx.close()
        await asyncio.gather(*[one(k) for k in TITLE]); await b.close()
    Path(ARG[1]).write_text(json.dumps(ans)); print('できた', len(list(out.iterdir())))
asyncio.run(main())
