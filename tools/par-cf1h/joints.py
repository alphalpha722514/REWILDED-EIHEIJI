#!/usr/bin/env python3
"""CF-1-H：関節の角度（範囲 tools/par-ar1/domain.json の degreesYXZ）と、関節の回る速さ（同じ jointDegPerSec）を、今の版・作り直し・採用済みの第一段・第二段で比べる。120Hz。使い方：python3 -B tools/par-cf1h/joints.py"""
import asyncio, json, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.argv = ['x', 'x', 'x']; import lab as L, judge as C
D = json.loads((HERE.parent/'par-ar1/domain.json').read_text()); LIM, SPD = D['degreesYXZ'], D['jointDegPerSec']
B = {'chest': ('chest', 'pelvis'), 'head': ('head', 'chest'), 'armL': ('shL', 'chest'), 'foreL': ('elL', 'shL'), 'handL': ('haL', 'elL'), 'armR': ('shR', 'chest'), 'foreR': ('elR', 'shR'), 'handR': ('haR', 'elR'), 'legL': ('hipL', 'pelvis'), 'shinL': ('knL', 'hipL'), 'footL': ('ftL', 'knL'), 'legR': ('hipR', 'pelvis'), 'shinR': ('knR', 'hipR'), 'footR': ('ftR', 'knR')}
def euler(q):  # YXZ（度）。three.js の Euler 'YXZ' と同じ
    x, y, z, w = q; m13, m33, m23, m21, m22 = 2*(x*z+y*w), 1-2*(x*x+y*y), 2*(y*z-x*w), 2*(x*y+z*w), 1-2*(x*x+z*z); return [C.deg(math.asin(max(-1, min(1, -m23)))), C.deg(math.atan2(m13, m33)), C.deg(math.atan2(m21, m22))]
loc = lambda r, n: C.qmul(C.qinv(r['B'][B[n][1]][3:7]), r['B'][B[n][0]][3:7])
def red(n, sc, r):
    o = {}
    for m, x in r.items():
        prev = None
        for a in x['R']:
            if a['id'] and a['id'][0] == 'N' and a['hs'] <= 0:
                k = (m if a['id'].startswith('NH') else '採用済み', a['id']); q = o.setdefault(str(k), {'外': {}, '速さ': {}})
                for j in B:
                    if j in LIM:
                        e = euler(loc(a, j)); over = max(max(l[0]-v, v-l[1]) for v, l in zip(e, LIM[j]))
                        if over > 1 and over > q['外'].get(j, (0,))[0]: q['外'][j] = (round(over), a['t'])
                    if j in SPD and prev and prev['id'] == a['id'] and a['t'] > prev['t']:
                        v = C.ang(loc(prev, j), loc(a, j))/(a['f']-prev['f'])
                        if v > q['速さ'].get(j, (0,))[0]: q['速さ'][j] = (round(v), a['t'])
            prev = a
    return o
async def main():
    J = {k: {**C.seq(k), 'hz': 120, 'lead': 80} for k in C.MV}; R, e = await L.run(J, ['old+', 'new+'], par=2, reduce=red); print('関節の回る速さの目安（度/秒）', SPD, '例外', e[:1])
    for n, o in R.items():
        print('==', n)
        for k, v in o.items(): print('  ', k, '範囲の外（度・時刻）', v['外'] or 'なし', '｜ 最大の速さ', {a: b[0] for a, b in v['速さ'].items()})
asyncio.run(main())
