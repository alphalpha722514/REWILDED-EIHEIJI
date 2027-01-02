#!/usr/bin/env python3
"""CF-1-H-S：配る HTML（比較試遊版）が、検査した物と同じ姿を描くか。全部の骨・時計を、同じ入力で比べる（仕上げ・前の版の両方）。使い方：python3 -B tools/par-cf1hs/same.py 比較版.html"""
import asyncio, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import bench as S; C, L, ev = S.C, S.L, S.ev
J = {**{f'受付｜{k}': C.G['受付'][k] for k in ('NH0・ふつう', 'Z→NH0・ふつう', 'NH1・ふつう', 'NH2・ふつう')}, **{f'敵｜{k}': C.G['敵'][k] for k in ('NH0・前3体', 'Z→NH0・前1.7m')}, '前｜NH0・回避→0.3': C.G['前']['NH0・回避→0.3'], '始まり｜NH0・走り・44': C.G['始まり']['NH0・走り・44'], '次｜NH0→第一段・0.08': C.G['次']['NH0→第一段・0.08']}
async def main():
    from playwright.async_api import async_playwright
    html = Path(sys.argv[1]).read_text(encoding='utf-8'); bad = n = 0
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=L.K.J.ARGS, chromium_sandbox=False)
        async def lab(): ctx, p, at = await L.K.open_page(b, S.parts()); return p, at
        async def page():
            ctx, p = await L.K.J.lab.page(b, html.replace(*L.K.J.TIE), 'par-cf1', clean=False); await ev(p, L.K.pose()+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, L.K.J.SETUP); await ev(p, "__cf1.set('A');__cf1f.set('fix',{run:true});0"); await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0'); return p, None
        (p0, at), (p1, _) = await asyncio.gather(lab(), page())
        for m, s0, s1 in (('仕上げ', S.SET('newA+'), "__ki20.set('B');__cf1h.set(true,__HS.new);0"), ('前の版', S.SET('new+'), "__ki20.set('B');__cf1h.set(true,__HS.fix);0")):
            for k, sc in J.items():
                s = {**sc, 'at': [*at[sc['at']]], 'secs': sc['secs']+.0043}; s['press'] = [[round(x[0]+L.K.EPS, 5), *x[1:]] for x in s['press']]
                async def one(p, st):
                    await ev(p, st)
                    for _ in range(2): await ev(p, L.K.RESET); r = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(s)}))'))
                    return r['R']
                A, B = await asyncio.gather(one(p0, s0), one(p1, s1)); n += 1; d = (0, '', None) if len(A) == len(B) else (999, 'コマの数', None)
                for x, y in zip(A, B):
                    for j, v in x['B'].items():
                        e = math.dist(v[:3], y['B'][j][:3])*100
                        if e > d[0]: d = (round(e, 3), j, x['t'])
                    if x['id'] != y['id'] or abs((x['t'] or 0)-(y['t'] or 0)) > 1e-4: d = (999, '時計', x['t'])
                if d[0] > .05: bad += 1; print('  違う', m, k, d, flush=True)
        print('条件', n, '違う', bad, '例外', p0.errs[:2], p1.errs[:2]); await b.close()
asyncio.run(main())
