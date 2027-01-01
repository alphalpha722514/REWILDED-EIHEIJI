#!/usr/bin/env python3
"""KI-20R：直した条件で、食い込み（1.2cm の基準。tools/qa/mesh-check.js＝KI-16 を直した版、鉈は輪郭線あり＝ゲームの中の物そのまま）が、土台より増えないか。
第一段の全部のコマを、土台・直した版で測る。立ち止まりの第一段も測り、「第一段そのものにある物」を分ける。
使い方：python3 -B tools/par-ki20r/mesh.py 出力.json 条件の結果.json[,…] [--hz=120] [--n=4]   （check.py の出力から、直した条件を選ぶ）"""
import asyncio, json, sys
from pathlib import Path
sys.dont_write_bytecode = True; ARGV = sys.argv; sys.path.insert(0, str(Path(__file__).resolve().parent)); A = [a for a in ARGV[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in ARGV[1:] if a.startswith('--')); sys.argv = ['x', 'x', 'x']
import check, lab
MC = (lab.ROOT/'tools/qa/mesh-check.js').read_text(encoding='utf-8')+"\n;{ const f=window.__meshCheck; window.__mcN=0; window.__mcGet=()=>{ if(!P.atk||P.atk.id!=='N1') return null; window.__mcN++; const o=f(), r={}; for(const k in o) if(o[k]&&typeof o[k]==='object'&&o[k].d>0) r[k]=o[k].d; return r; }; }"
LIM = .012
def red(n, sc, r):
    o = {}
    for m, x in r.items():
        w = {}
        for y in x['R']:
            for k, d in (y.get('mc') or {}).items():
                q = w.setdefault(k, {'max': 0, 'at': None, 'over': []})
                if d > q['max']: q.update(max=d, at=y['t'])
                if d > LIM+1e-6: q['over'].append(y['t'])
        o[m] = {k: {'max': q['max'], 'at': q['at'], 'first': q['over'][0] if q['over'] else None, 'last': q['over'][-1] if q['over'] else None, 'n': len(q['over'])} for k, q in w.items()}; o[m]['コマ'] = sum(y.get('mc') is not None for y in x['R'])
    return o
async def main():
    J = {}; hz = int(O.get('hz', 60))
    for f in A[1].split(','):
        for n, o in json.loads(Path(f).read_text())['結果'].items():
            if o['ki'] or 'all' in O and '走り' in n: g, k = n.split('｜'); J[n] = dict(check.G[g][k])
    if 'every' in O: J = {k: v for i, (k, v) in enumerate(J.items()) if i % int(O['every']) == 0}
    for v in J.values():
        v['secs'] = .5
        if hz != 60 and 'hz' not in v: v['hz'] = hz; v['lead'] = v['lead']*hz//60; v['turn'] = [v['turn'][0]*hz//60, v['turn'][1]] if 'turn' in v else None; v['runAt'] = v['runAt']*hz//60 if 'runAt' in v else None
    J = {'立ち止まり': {**check.G['再現']['立ち止まり'], 'secs': .5, 'hz': hz}, **{k: {a: b for a, b in v.items() if b is not None} for k, v in J.items()}}
    pose0 = lab.pose; lab.pose = lambda: pose0().replace('R.push({...foot(),', 'R.push({...foot(),mc:window.__mcGet?.()??null,'); R, e = await lab.run(J, ['off', 'B'], par=int(O.get('n', 4)), step=MC+'\n;'+lab.STEP, reduce=red); Path(A[0]).write_text(json.dumps(R, ensure_ascii=False))
    st = R['立ち止まり']['off']; new = []; worse = []; old = {}; fixedn = 0
    for n, r in R.items():
        if n == '立ち止まり': continue
        for k, q in r['B'].items():
            if k == 'コマ' or q['max'] <= LIM+1e-6: continue
            b = r['off'].get(k, {'max': 0, 'at': None, 'n': 0}); s = st.get(k, {'max': 0})
            if b['max'] <= LIM+1e-6: new.append((n, k, q, '立ち止まり', s['max']))
            elif q['max'] > b['max']+LIM+1e-6: worse.append((n, k, q, '土台', b['max'], '立ち止まり', s['max']))
            else: old.setdefault(k, []).append((q['max'], n))
        fixedn += sum(k != 'コマ' and q['max'] > LIM+1e-6 and r['B'].get(k, {'max': 0})['max'] <= LIM+1e-6 for k, q in r['off'].items())
    print('条件', len(R)-1, '測ったコマ', sum(r[m]['コマ'] for r in R.values() for m in r), '例外', e[:2]); print('立ち止まりの第一段で 1.2cm を超える物', {k: (q['max'], q['first'], q['last']) for k, q in st.items() if k != 'コマ' and q['max'] > LIM+1e-6})
    if 'all' in O:  # 直していない、ふつうの走りの第一段に、もともとある物
        for k in sorted({k for r in R.values() for k in r['off'] if k != 'コマ'}):
            v = [r['off'].get(k, {'max': 0})['max'] for n, r in R.items() if n != '立ち止まり' and r['off'] == r['B']]; f = [r['B'].get(k, {'max': 0})['max'] for n, r in R.items() if r['off'] != r['B']]
            if max(v+f) > LIM+1e-6: print(f'  {k}：直していない走り {len(v)}条件のうち {sum(x > LIM+1e-6 for x in v)}（最大 {max(v)}）／直した {len(f)}条件のうち {sum(x > LIM+1e-6 for x in f)}（最大 {max(f)}）')
    print('新しく 1.2cm を超えた', len(new)); [print('  ', *x) for x in new[:20]]; print('土台より 1.2cm 以上ふえた', len(worse)); [print('  ', *x) for x in worse[:20]]; print('無くなった', fixedn); print('持ち越し', {k: (len(v), max(v)) for k, v in old.items()})
if __name__ == '__main__': asyncio.run(main())
