#!/usr/bin/env python3
"""CF-1-H-S の合否（条件：docs/par/cf1hs.md §1）。CF-1-H の判定（tools/par-cf1h/judge.py）をそのまま使い、さらに基準版（CF-1-H）と比べる。
使い方：python3 -B tools/par-cf1hs/check.py 出力.json 案(A|B) 種類(jump|rest) [--mesh=1] [--hz=120] [--n=2] [--part=0/2（条件を分けて同時に流す）] [--sharp=別の表.js]
jump＝跳躍の強攻撃が出る条件（S3・S5〜S9）。rest＝突進・回転の条件と、通常攻撃だけ・歩き・走りの条件（S4：全部の骨が基準版と同じ）"""
import asyncio, json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import bench as S; C, L = S.C, S.L
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict((a[2:].split('=', 1)+['1'])[:2] for a in sys.argv[1:] if a.startswith('--'))
LOW = ('pelvis', 'hipL', 'hipR', 'knL', 'knR', 'ftL', 'ftR')
ALL = {f'{g}｜{k}': v for g in ('始まり', '受付', '更新', '向き', '向き直し', '場所', '敵', '前', '次') for k, v in C.G[g].items()}
PLAIN = {**{f'通常｜{n}段・{w}': {'press': [[.1+.26*i, 'L'] for i in range(n)], 'secs': 1.5+.25*n, 'at': '開けた所', **x} for n in (1, 2, 3) for w, x in (('構え', {}), ('走り', {'move': 'w', 'lead': 47}), ('歩き', {'move': 'w', 'walk': True, 'lead': 47}), ('敵', C.F1))}, **{f'通常｜{w}だけ': {'press': [], 'secs': 1.5, 'at': '開けた所', 'move': 'w', 'lead': 30, **x} for w, x in (('走り', {}), ('歩き', {'walk': True}))}}
def jobs(kind): return {k: v for k, v in ALL.items() if 'NH0' in k} if kind == 'jump' else {**{k: v for k, v in ALL.items() if 'NH0' not in k}, **PLAIN}
def delta(a, b, keys=None):  # 2つの版の、骨の場所の差の最大（m）・部位・時刻
    d = (0, '', None)
    if len(a) != len(b): return (9, 'コマの数', None)
    for x, y in zip(a, b):
        for k in keys or x['B']:
            e = math.dist(x['B'][k][:3], y['B'][k][:3]); q, w = x['B'][k][3:7], y['B'][k][3:7]; e = max(e, .2*min(math.dist(q, w), math.dist(q, [-c for c in w])) if len(q) == 4 else 0)  # 向きの差は、0.1m 先の動きに直す
            if e > d[0]+1e-9: d = (e, k, x['t'])
        if x['id'] != y['id'] or (x['t'] or 0) != (y['t'] or 0): return (9, '時計', x['t'])
    return (round(d[0], 6), d[1], d[2])
def reduce(n, sc, r):  # 初めの old0+ は慣らし（頁を開いて初めの1回は、コマの数が1つ違う事がある。CF-1-H の判定と同じ）
    o, b, x = r.get('old+'), r['new+'], r[NEW]; out = {'same': C.same(b, x)}
    if KIND == 'rest':  # 突進・回転の次に押した強攻撃は、単発の跳躍（今回の対象）になる。跳躍に入る前までは全部の骨、入った後は骨盤と脚を比べる
        q = next((i for i, f in enumerate(b['R']) if f['id'] == 'NH0'), len(b['R'])); return {**out, 'all': delta(b['R'][:q], x['R'][:q]), 'low': delta(b['R'], x['R'], LOW), 'leap': q < len(b['R'])}
    J = C.reduce(n, sc, {'old0+': o, 'old+': o, NEW: x}); out['judge'] = J; out['base'] = C.measure(b['R'], 'new+'); out['low'] = delta(b['R'], x['R'], LOW); late = [i for i, f in enumerate(b['R']) if f['id'] == 'NH0' and f['t'] >= .62 and i < len(x['R'])]; out['late'] = delta([b['R'][i] for i in late], [x['R'][i] for i in late]); out['end'] = round(max(math.dist(b['R'][-1]['B'][k][:3], x['R'][-1]['B'][k][:3]) for k in b['R'][-1]['B']), 5)
    b['base'] = x['base'] if 'base' in x else None; out['hitBase'] = C.hits(b, sc) if sc.get('foes') and b['base'] else None; return out
def verdict(R):
    bad = []
    for n, o in R.items():
        put = lambda *x: bad.append((n, *x))
        if o['same']: put('S5 基準版と戦いの中身が違う', o['same'])
        if KIND == 'rest':
            if o['all'][0] > 1e-5: put('S4 ほかの技の姿が違う m', *o['all'])
            if o['low'][0] > 1e-4: put('S3 続けて出した跳躍の、骨盤・脚が違う m', *o['low'])
            continue
        if o['low'][0] > 1e-4: put('S3 骨盤・脚が基準版と違う m', *o['low'])
        if o['end'] > 1e-3 and '→' not in n.split('｜')[1].replace('Z→NH0', ''): put('S3 終わりの構えが違う m', o['end'])
        if o['late'][0] > 1e-3: put('S3 戻り（0.62秒から後）の姿が違う m', *o['late'])
        for b in C.verdict({n: o['judge']}): put('S6 '+b[1], *b[2:])
        x, w = o['judge']['new'], o['base']
        if not x or not w: put('強攻撃が出ていない'); continue
        for k, v in (x.get('mesh') or {}).items():
            z = (w.get('mesh') or {}).get(k, (0, 0))
            if v[0] > max(.012, z[0])+1e-6: put('S7 基準版より食い込む', k, v, '基準版', z)
        if x['off'] > w['off']+.0005: put('S8 表示と実位置の差', x['off'], '基準版', w['off'])
        was = {h[0]: h for h in o['hitBase'] or []}
        for h in o['judge']['hit'] or []:
            z = was.get(h[0])
            if z and z[4] is not None and h[4] is None: put('S9 基準版で届いた敵に、刃が届かない', h, '基準版', z)
    return bad
NEW = f'new{A[1]}+' if len(A) > 1 else 'newB+'; KIND = A[2] if len(A) > 2 else 'jump'
async def main():
    J = jobs(KIND); t = time.time(); js = S.parts(Path(O['sharp']).read_text(encoding='utf-8') if 'sharp' in O else S.SHARP, mesh='mesh' in O)
    if 'only' in O: J = {k: v for k, v in J.items() if any(w in k for w in O['only'].split(','))}
    if 'part' in O: i, m = map(int, O['part'].split('/')); J = {k: v for q, (k, v) in enumerate(J.items()) if q % m == i}
    if 'hz' in O:
        h = int(O['hz'])
        for v in J.values(): v['lead'] = round(v.get('lead', 40)*h/v.get('hz', 60)) if v.get('hz', 60) else 40; v['hz'] = h
    R, e = await S.run(J, (['old0+', 'old+'] if KIND == 'jump' else ['old0+'])+['new+', NEW], par=int(O.get('n', 2)), js=js, reduce=reduce); bad = verdict(R); Path(A[0]).write_text(json.dumps({'案': NEW, '例外': e, '結果': R, '不合格': bad}, ensure_ascii=False))
    print(NEW, KIND, len(R), '条件　不合格の条件', len({b[0] for b in bad}), '例外', e[:2], '秒', round(time.time()-t)); K = {}
    for b in bad: K.setdefault(b[1], []).append(b)
    for k, v in K.items(): print(' ', k, len(v)); [print('     ', x[0], *x[2:]) for x in v[:int(O.get('show', 4))]]
if __name__ == '__main__': asyncio.run(main())
