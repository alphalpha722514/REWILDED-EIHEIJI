#!/usr/bin/env python3
"""CF-1-H：表（table.js）の動きを、本物の入力で流して、連続写真と数を出す。使い方：python3 -B tools/par-cf1h/try.py 出力.jpg 条件[,条件] 見る向き[,向き] [--old] [--t=0,.1,…] [--hz=60]"""
import asyncio, json, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent/'par-ki20r')); ARGV = sys.argv; sys.argv = ['x', 'x', 'x']; import lab, look; sys.argv = ARGV; ev = lab.ev
SC = {'NH0': [[.1, 'H']], 'NH1': [[.1, 'L'], [.30, 'H']], 'NH2': [[.1, 'L'], [.30, 'L'], [.55, 'H']], 'Z→NH0': [[.1, 'L'], [.30, 'L'], [.55, 'L'], [.9, 'H']]}; ID = {'NH0': 'NH0', 'NH1': 'NH1', 'NH2': 'NH2', 'Z→NH0': 'NH0'}
TIMES = {'NH0': [0, .05, .1, .15, .2, .25, .3, .3333, .3667, .4, .4333, .4667, .5, .55, .6167, .7, .7667], 'NH1': [0, .0333, .0667, .1, .1333, .15, .1667, .1833, .2, .2167, .2333, .25, .2833, .3333, .3833, .4333, .4833], 'NH2': [0, .0333, .0667, .1, .1333, .1667, .1833, .2, .2167, .2333, .25, .2833, .3167, .35, .4, .45, .5167, .6]}
EX = {}
async def parts(p):
    for f in ('heavy.js',): await ev(p, (HERE/f).read_text(encoding='utf-8')+'\n;0')
    await ev(p, '__cf1h.set(true,'+(HERE/'table.js').read_text(encoding='utf-8')+');0')
def report(name, r, id):
    x0 = None; rows = []; prev = None
    for x in r['R']:
        if x['id'] == id or (x0 and x['id'] is None and len(rows) < 60):
            x0 = x0 or (x['x'], x['z'], x['fa']); dx, dz = x['x']-x0[0], x['z']-x0[1]; root = dx*math.sin(x0[2])+dz*math.cos(x0[2]); B = x['B']; L = lambda q: [B[q][0], B[q][1], B[q][2]+root]; hip = [(a+b)/2 for a, b in zip(L('hipL'), L('hipR'))]; g, t = L('grip'), L('tip')
            rows.append({'t': x['t'], 'root': root, 'hip': hip, 'grip': g, 'tip': t, 'az': math.degrees(math.atan2(t[0]-g[0], t[2]-g[2])), 'el': math.degrees(math.asin(max(-1, min(1, (t[1]-g[1])/max(.01, math.dist(g, t)))))), 'ft': x.get('ft')})
    print('==', name)
    for a, b in zip([rows[0]]+rows, rows):
        dt = 1/60; v = [(q-p)/dt for p, q in zip(a['hip'], b['hip'])]; print(f"  {b['t'] if b['t'] is not None else '後'}  根 {b['root']:.2f} 腰 前{b['hip'][2]:.2f} 高{b['hip'][1]:.2f} 速さ 前{v[2]:5.1f} 上{v[1]:5.1f} ずれ {b['hip'][2]-b['root']:+.2f} 握り {[round(c,2) for c in b['grip']]} 刃先 {[round(c,2) for c in b['tip']]} 刃 左右{b['az']:.0f} 上下{b['el']:.0f} 刃先の速さ {math.dist(a['tip'],b['tip'])/dt:.0f} 足の残り {[round(f[3]*1000,1) for f in b['ft'] or []]}")
async def main():
    from playwright.async_api import async_playwright
    A = [a for a in ARGV[1:] if not a.startswith('--')]; O = dict((a[2:]+'=1').split('=')[:2] for a in ARGV[1:] if a.startswith('--')); rows = []
    for k in list(SC):
        for w, o in (('走り', {'move': 'w', 'lead': 47}), ('歩き', {'move': 'w', 'walk': True, 'lead': 47}), ('敵', {'foes': [['monkey', 0, 1.7]], 'hold': True})): SC[f'{k}・{w}'] = SC[k]; ID[f'{k}・{w}'] = ID[k]; EX[f'{k}・{w}'] = o
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=lab.J.ARGS, chromium_sandbox=False); ctx, p, spots = await lab.open_page(b); await parts(p)
        if 'old' in O: await ev(p, '__cf1h.set(false);0')
        await ev(p, look.CAMJS); num = set()
        for name in A[1].split(','):
            for view in A[2].split(','):
                sc = {'press': SC[name], 'secs': {'NH0': 1.1, 'NH1': 1.0, 'NH2': 1.35, 'Z→NH0': 1.9}[name.split('・')[0]], **EX.get(name, {}), 'at': [*spots['開けた所']], 'draw': True, 'shots': True, 'hz': int(O.get('hz', 60))}
                await ev(p, f"window.__cam={json.dumps(None if view == 'game' else view)};window.__plain=true;window.__camAt={json.dumps([spots['開けた所'][0], spots['開けた所'][1]]) if 'W' in view or view == 'top' else 'null'};0"); r = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(sc)}))'))
                if name not in num: num.add(name); report(name, r, ID[name])
                want = [float(x) for x in O['t'].split(',')] if 't' in O else TIMES[ID[name]]; L = [(x, s) for x, s in zip(r['R'], r['shots']) if x['id'] == ID[name]]; rows.append((O.get('name', name)+f' {view}', [(f"{x['t']:.3f}", s) for w in want for x, s in [min(L, key=lambda q: abs(q[0]['t']-w))]]))
        print('例外', p.errs[:3]); await b.close()
    per = int(O.get('per', 9)); split = [(t, L[i:i+per]) for t, L in rows for i in range(0, len(L), per)]; w = int(O.get('w', 215))
    look.strip(split, A[0], size=(w, int(w*.96)), crop=(.2, .0, .8, .98))
if __name__ == '__main__': asyncio.run(main())
