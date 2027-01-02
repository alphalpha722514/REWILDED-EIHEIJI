#!/usr/bin/env python3
"""CF-1-H-S：刃先の速さ（主人公から見た速さ。240Hz、3コマの平均）と、溜め・振り抜きの時間を、基準版と案で比べる。使い方：python3 -B tools/par-cf1hs/speed.py [案,…] [--curve]"""
import asyncio, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import bench as S; C = S.C
V = ['new', *[f'new{x}' for x in (next((a for a in sys.argv[1:] if not a.startswith('--')), 'A,B')).split(',')]]
def one(R):
    X = [x for x in R if x['id'] == 'NH0']; v = []; E = []
    for a, b in zip(X, X[3:]):
        if b['t']-a['t'] > .01: v.append(((a['t']+b['t'])/2, *[math.dist(a['B'][k][:3], b['B'][k][:3])/(b['t']-a['t']) for k in ('tip', 'grip')]))
    for x in X:
        g, t = x['B']['grip'], x['B']['tip']; E.append((x['t'], math.degrees(math.atan2(t[1]-g[1], t[2]-g[2]))%360))  # 横から見た鉈の角度（前の水平＝0、真上＝90、後ろ＝180）
    at = lambda w: next((p[0]+(q[0]-p[0])*(p[1]-w)/(p[1]-q[1]) for p, q in zip(E, E[1:]) if p[0] > .33 and p[1] >= w > q[1] and p[1]-q[1] < 90), None)
    top = max((p for p in v if .33 < p[0] < .56), key=lambda p: p[1]); hold = [p[1] for p in v if .34 <= p[0] <= .385]; t0, t1 = at(120), at(10)
    return {'山': (round(top[1], 1), round(top[0], 3)), '手の山': round(max(p[2] for p in v if .33 < p[0] < .56), 1), '溜め': round(sum(hold)/len(hold), 1), '振り抜き ミリ秒': t0 and t1 and round((t1-t0)*1000, 1), '120°の時刻': t0 and round(t0, 3), '10°の時刻': t1 and round(t1, 3), '半分より速い間 ミリ秒': round(sum(1 for p in v if p[1] > top[1]/2)/240*1000), 'v': v}
async def main():
    J = {k: {**C.G['受付'][k], 'hz': 240, 'lead': 160} for k in ('NH0・ふつう', 'Z→NH0・ふつう')}; R, e = await S.run(J, V, par=2, js=S.parts(), reduce=lambda n, sc, r: {m: one(x['R']) for m, x in r.items()})
    for n, o in R.items():
        b = o['new']
        for m, x in o.items(): print(n, m, {k: w for k, w in x.items() if k != 'v'}, '' if m == 'new' else f"山 {x['山'][0]/b['山'][0]:.2f}倍・溜め {x['溜め']/b['溜め']:.2f}倍・振り抜き {x['振り抜き ミリ秒']/b['振り抜き ミリ秒']:.2f}倍")
        if '--curve' in sys.argv: print('   時刻', *[f'{p[0]:.3f}' for p in b['v'] if .33 < p[0] < .53][::3]); [print('  ', m, *[f'{p[1]:5.1f}' for p in x['v'] if .33 < p[0] < .53][::3]) for m, x in o.items()]
    print('例外', e[:2])
if __name__ == '__main__': asyncio.run(main())
