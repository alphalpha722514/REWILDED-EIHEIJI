#!/usr/bin/env python3
"""CF-1-H：配る HTML（比較研究版）が、検査した物（CF-1-F の試遊版に部品を足した試験台）と同じ姿を描くか。全部の骨・鉈・時計・位置を、同じ入力で比べる。
画面の切り替えは、利用者と同じボタンの処理（ar7Panel の __ar7Preview）ではなく部品の set で行う（ボタンは page.py で見る）。使い方：python3 -B tools/par-cf1h/same.py 比較版.html"""
import asyncio, json, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent)); ARGV = sys.argv; sys.argv = ['x', 'x', 'x']; import lab as L, judge as C; ev = L.ev
J = {**{k: C.G['受付'][k] for k in ('NH0・ふつう', 'NH1・ふつう', 'NH1・早い', 'NH2・ふつう', 'Z→NH0・ふつう')}, **{k: C.G['敵'][k] for k in ('NH1・前3体', 'NH2・囲む4体')}, **{k: C.G['始まり'][k] for k in ('NH1・走り・44', 'NH1・走り・56', 'NH0・歩き・41')}, **{k: C.G['次'][k] for k in ('NH0→第一段・0.08', 'NH1→回避・0.28')}}
async def main():
    from playwright.async_api import async_playwright
    html = Path(ARGV[1]).read_text(encoding='utf-8'); bad = 0; n = 0
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=L.K.J.ARGS, chromium_sandbox=False)
        async def lab():
            ctx, p, at = await L.K.open_page(b, L.parts()); return p, at
        async def page():
            ctx, p = await L.K.J.lab.page(b, html.replace(*L.K.J.TIE), 'par-cf1', clean=False); await ev(p, L.pose()+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, L.K.J.SETUP); await ev(p, "__cf1.set('A');__cf1f.set('fix',{run:true});0"); await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0')
            for _ in range(40):
                at = json.loads(await ev(p, 'JSON.stringify(__pose.spots())'))
                if '開けた所' in at: break
                await p.wait_for_timeout(700)
            return p, at
        P = await asyncio.gather(lab(), page())
        for m in ('new+', 'old', 'new', 'old+'):
            for k, sc in J.items():
                if m in ('new', 'old+') and '走り' not in k: continue
                async def one(p, at):
                    s = {**sc, 'at': [*at[sc['at']]]}; await ev(p, L.SET(m)); r = None
                    for _ in range(2): await ev(p, L.K.RESET); r = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(s)}))'))
                    return r['R'], p
                (A, _), (B, _) = await asyncio.gather(*[one(*q) for q in P]); n += 1; d = (0, '', None) if len(A) == len(B) else (999, 'コマの数', None)
                if len(A) == len(B):
                    for x, y in zip(A, B):
                        for j, v in x['B'].items():
                            e = math.dist(v[:3], y['B'][j][:3])*100
                            if e > d[0]: d = (round(e, 3), j, x['t'])
                        if x['id'] != y['id'] or abs((x['t'] or 0)-(y['t'] or 0)) > 1e-4: d = (999, '時計', x['t'])
                if d[0] > .05: bad += 1; print('  違う', m, k, d, flush=True)
        print('条件', n, '違う', bad, '例外', P[0][0].errs[:2], P[1][0].errs[:2]); await b.close()
asyncio.run(main())
