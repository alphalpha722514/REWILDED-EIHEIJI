#!/usr/bin/env python3
"""CF-1-H：版の名前を隠した比較の絵（A・B）を作る。技ごとに A・B を入れ替え、答えは別の所へ書く。使い方：python3 -B tools/par-cf1h/blind.py 比較版.html 絵のフォルダ 答え.json [--seed=7]"""
import asyncio, json, random, sys
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; ARGV = sys.argv; A = [a for a in ARGV[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in ARGV[1:] if a.startswith('--')); sys.path.insert(0, str(HERE)); sys.argv = ['x', 'x', 'x']; import lab as L, judge as C; sys.argv = ARGV; ev = L.ev
import importlib.util; sp = importlib.util.spec_from_file_location('look', HERE.parent/'par-ki20r'/'look.py'); look = importlib.util.module_from_spec(sp); sp.loader.exec_module(look)
T = {'NH0': [-.03, .03, .08, .13, .18, .22, .27, .32, .36, .40, .43, .47, .50, .56, .65, .75], 'NH1': [-.03, .02, .05, .08, .11, .14, .165, .185, .2, .217, .235, .25, .28, .33, .40, .48], 'NH2': [-.03, .02, .05, .08, .12, .15, .18, .2, .22, .25, .28, .31, .34, .38, .45, .55]}; T['Z→NH0'] = T['NH0']
TITLE = {'NH0': '1_strong_only', 'NH1': '2_after_1', 'NH2': '3_after_2', 'Z→NH0': '4_after_3'}
async def main():
    from playwright.async_api import async_playwright
    html = Path(A[0]).read_text(encoding='utf-8'); out = Path(A[1]); out.mkdir(parents=True, exist_ok=True); rnd = random.Random(int(O.get('seed', 7))); key = {k: rnd.choice([('old', 'new'), ('new', 'old')]) for k in TITLE}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=L.K.J.ARGS, chromium_sandbox=False); ctx, p = await L.K.J.lab.page(b, html.replace(*L.K.J.TIE), 'par-cf1', view=(960, 540), dsf=1, clean=False); await ev(p, L.pose()+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, L.K.J.SETUP); await ev(p, "__cf1f.set('fix',{run:true});__ki20.set('B');0"); await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0'); await ev(p, look.CAMJS); at = json.loads(await ev(p, 'JSON.stringify(__pose.spots())'))['開けた所']
        for k, ab in key.items():
            for view, foes in (('sideW', []), ('q', []), ('game', [['monkey', 0, 1.7]])):
                rows = []
                for n, m in zip('AB', ab):
                    sc = {**C.seq(k), 'at': [*at], 'draw': True, 'shots': True, **({'foes': foes, 'hold': True} if foes else {})}; await ev(p, f"__cf1h.set({str(m == 'new').lower()});window.__cam={json.dumps(None if view == 'game' else view)};window.__plain={str(view != 'game').lower()};0")
                    if view == 'sideW': await ev(p, 'window.__camAt=null;0'); r0 = json.loads(await ev(p, f"JSON.stringify(__pose.go({json.dumps({**sc, 'draw': False, 'shots': False})}))"))['R']; i = next(i for i, x in enumerate(r0) if (x['id'] or '').startswith('NH')); await ev(p, f"window.__camAt=[{r0[i]['x']},{r0[i]['z']}];0")
                    else: await ev(p, 'window.__camAt=null;0')
                    r = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(sc)}))')); i = next(i for i, x in enumerate(r['R']) if (x['id'] or '').startswith('NH')); f0 = r['R'][i]['f']-r['R'][i]['t']; stop = 0; L2 = []; clock = []
                    for x in r['R']: clock.append(x['t'] if x['id'] and x['id'].startswith('NH') else x['f']-f0)
                    for w in T[k]: j = min(range(max(0, i-3), len(clock)), key=lambda q: abs(clock[q]-w)); L2.append((f'{w:.2f}s', r['shots'][j]))
                    rows += [(f'{n}  ({a+1}/2)', L2[a*8:a*8+8]) for a in (0, 1)]
                look.strip(rows, out/f"{TITLE[k]}_{ {'sideW': 'side', 'q': 'front-quarter', 'game': 'game-camera'}[view]}.jpg", size=(236, 210), crop=(.28, .22, .70, .84) if view == 'game' else (.14, .0, .86, 1))
        await b.close()
    Path(A[2]).write_text(json.dumps({TITLE[k]: dict(zip('AB', v)) for k, v in key.items()})); print('できた', len(list(out.glob('*.jpg'))))
asyncio.run(main())
