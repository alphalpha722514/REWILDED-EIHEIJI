#!/usr/bin/env python3
"""AR-6：作業フォルダの測定結果を小さくして docs/par/ar5/ に残す。使い方：python3 -B tools/par-ar6/pack.py 作業フォルダ"""
import gzip, json, sys
from pathlib import Path
S = Path(sys.argv[1]); D = Path(__file__).resolve().parents[2]/'docs/par/ar5'; (D/'c').mkdir(exist_ok=True)
def z(p, x): (D/p).write_bytes(gzip.compress(json.dumps(x, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0))
rd = lambda p: json.loads(gzip.decompress(p.read_bytes()) if p.suffix == '.gz' else p.read_text())
rnd = lambda v: round(v, 5) if isinstance(v, float) else [rnd(q) for q in v] if isinstance(v, list) else {k: rnd(q) for k, q in v.items()} if isinstance(v, dict) else v
# 1. 高密度の検査（姿勢は案と motion.cjs から作り直せるので、判定の値だけを残す）
for n in ('V', 'X'):
    for i in range(9):
        p = S/f'm/{n}.{i}.json.gz'
        if not p.exists(): continue
        b = rd(p); rows = [{'t': r['t'], 'max': r['max'], 'parts': {k: round(v['d'], 4) for k, v in r['official'].items() if isinstance(v, dict) and v['d'] > 0}, 'failures': r['failures'], 'joints': [j['bone'] if isinstance(j, dict) and 'bone' in j else j for j in r['joints']], 'support': r['support'], 'residual': r['residual'], 'slip': r['slip'], 'sole': [f['h'] for f in r['feet']], 'hash': r['detail']['hash']} for r in b['rows']]
        z(f'c/{n}.{i}.json.gz', {k: b.get(k) for k in ('runId', 'name', 'spec', 'environment', 'nataOutline', 'fixed', 'summary', 'from', 'to')} | {'rows': rows, 'spans': b['spans']})
# 2. 場面ごとの記録（入口・連携・出口・壁・KI-15・更新の速さ）
SETS = {'entry': ['FE1', 'FE2', 'FF-entry', 'pre1', 'at1', 'at2', 'dRun'], 'chain': ['FF-chain', 'F-chain', 'G-turn'], 'exit': ['FG-exit', 'FF-exit'], 'wall': ['FF-wall', 'F-wall0'], 'ki15': sorted(p.stem for p in S.glob('ki-*.json'))+['kiX-off', 'kiX-slerp'], 'dir': ['G-dir', 'turnN', 'nan1'], 'hz': [f'hzF{i}' for i in range(1, 8)]+['hzE20', 'hzE30']}
NOTE = {'FE1': '最後の版の遅い入口・戻りの途中（240Hz）', 'FE2': '曲がる場面・南向き', 'FF-entry': '通常・早い入口はここの値を使う（遅い・戻りの途中は、つなぎを直す前の版）', 'pre1': '歩き・走り込みから（Node）', 'at1': '切り替え時刻を変えた場合（検査なし。0.30〜0.32秒は直す前）', 'at2': '切り替え 0.30〜0.32秒の最後の版（Node）', 'dRun': '走り込みの後の第二段だけ', 'F-chain': '480Hz の連携と、第一段だけの値', 'G-turn': '曲がる場面と、曲がる連携', 'FG-exit': '最後の版の出口・壁・のけぞり', 'FF-exit': 'その前の版の出口', 'FF-wall': 'その前の版の壁', 'F-wall0': '今の本編の壁'}
KEEP = ('nan', 'off', 'key', 'id', 't', 'phase', 'lt', 'stop', 'p', 'max', 'step', 'sole', 'dps', 'joint', 'dodge', 'stag')
for k, L in SETS.items():
    o = {}
    for f in L:
        if not (S/f'{f}.json').exists(): print('無い', f); continue
        o[f] = [{**{q: x.get(q) for q in ('name', 'job', 'wall', 'events', 'log', 'error') if x.get(q) is not None}, 'rows': rnd([{**{q: r[q] for q in (KEEP if k != 'hz' else ('key', 'p', 'step', 'nan', 'off')) if r.get(q) not in (None, False)}, **({'over': {p: r['depth'][p] for p in r['over']}} if r.get('over') else {})} for r in x['rows']])} for x in rd(S/f'{f}.json')]
    o['about'] = {f: NOTE[f] for f in o if f in NOTE}; z(f'flow-{k}.json.gz', o)
# 3. 当たり
H = [h for h in rd(S/'hitsG.json') if h['name'] != 'X']+rd(S/'hitsX.json'); z('hits.json.gz', H); N = [h['name'] for h in H]
T = [{'kind': r['kind'], 'side': r['side'], 'd': r['d'], **{n: (h['one'][i]['hits'][0]['t'] if h['one'][i]['hits'] else None) for n, h in zip(N, H)}} for i, r in enumerate(H[0]['one'])]
s = {'conditions': len(T), 'hit': {n: sum(bool(t[n]) for t in T) for n in N}, 'lost': {n: [[t['kind'], t['side'], t['d']] for t in T if t['old'] and not t[n]] for n in N[1:]}, 'gained': {n: [[t['kind'], t['side'], t['d']] for t in T if not t['old'] and t[n]] for n in N[1:]},
     'maxHitsPerEnemy': {h['name']: max(sum(q['who'] == k for q in r['hits']) for r in h['one']+list(h['many'].values()) for k in range(8)) for h in H}, 'raw': {h['name']: sorted({q['raw'] for r in h['one'] for q in r['hits']}) for h in H}, 'hpPerHit': {h['name']: sorted({q['hp'] for r in h['one'] for q in r['hits']}) for h in H},
     'many': {n: {h['name']: len({q['who'] for q in h['many'][n]['hits']}) for h in H} for n in H[0]['many']}, 'table': T}
(D/'hits.json').write_text(json.dumps(s, ensure_ascii=False, indent=1)+'\n'); print({k: v for k, v in s.items() if k not in ('table', 'gained')})
# 4. 小さい記録
for a, b in (('blend.json', 'blendproof.json'), ('bladeX.json', 'bladecheck-X.json'), ('bladeV.json', 'bladecheck-V.json')): (D/b).write_text(json.dumps(rd(S/a), ensure_ascii=False)+'\n')
L = {p.stem[3:]: [{**x, 'scenes': [{k: v for k, v in q.items()} for q in x['scenes']]} for x in rd(p)] for p in sorted(S.glob('lv-*.json'))}; L.update({'drawn-'+c: rd(S/f'live-{c}.json') for c in ('pc', 'pc7', 'sp') if (S/f'live-{c}.json').exists()}); z('live.json.gz', L)
print(sum(p.stat().st_size for p in D.rglob('*') if p.is_file())//1024, 'KB', [(p.name, p.stat().st_size//1024) for p in sorted(D.rglob('*.gz'))])
