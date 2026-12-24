#!/usr/bin/env python3
"""AR-5（AR-4 の写し）：連携・復帰・入口（flow.py）と当たり（hits.py）の記録を、小さくして docs/par/ar5/ に残す。使い方：python3 tools/par-ar5/pack.py 作業フォルダ"""
import gzip, json, sys
from pathlib import Path
S = Path(sys.argv[1]); D = Path(__file__).resolve().parents[2]/'docs/par/ar5'
w = lambda p, x: (D/p).write_bytes(gzip.compress(json.dumps(x, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0))
F = [x for f in sorted(S.glob('f-*.json')) for x in json.loads(f.read_text())]
for x in F: x['rows'] = [{k: v for k, v in {'key': r['key'], 'id': r['id'], 'phase': r['phase'], 'over': {p: r['depth'][p] for p in r['over']} if r.get('over') else None, 'max': r.get('max'), 'dps': r.get('dps'), 'step': r.get('step'), 'sole': r['sole'], 'yaw': r['yaw'], 'grip': r['grip'], 'hand': r['parent']['pivot'], 'dt': round(r['dt'], 6)}.items() if v is not None} for r in x['rows']]
w('flow.json.gz', F)
H = json.loads((S/'hits-final.json').read_text()); w('hits.json.gz', H); f = lambda r: [[h['t'], h['hp']] for h in r['hits']]; rad = {'weasel': .23, 'monkey': .45, 'bear': 1.05}
N = [h['name'] for h in H]; T = []
for i, r in enumerate(H[0]['one']): T.append({'kind': r['kind'], 'side': r['side'], 'd': r['d'], 'realD': round(sum(v*v for v in r['first'][0])**.5, 2) if r['first'] else None, **{n: (h['one'][i]['hits'][0]['t'] if h['one'][i]['hits'] else None) for n, h in zip(N, H)}})
s = {'table': T, 'lost': {n: [[t['kind'], t['side'], t['d']] for t in T if t['old'] and not t[n]] for n in N if n != 'old'}, 'gained': {n: [[t['kind'], t['side'], t['d']] for t in T if not t['old'] and t[n]] for n in N if n != 'old'}, 'maxHitsPerEnemy': {h['name']: max(sum(1 for q in r['hits'] if q['who'] == k) for r in h['one']+list(h['many'].values()) for k in range(8)) for h in H},
     'hpPerHit': {h['name']: sorted({q['hp'] for r in h['one'] for q in r['hits']}) for h in H}, 'poise': {h['name']: sorted({tuple(q['poise']) for r in h['one'] for q in r['hits']}) for h in H}, 'pushM': {h['name']: round(max(((r['end'][0]['at'][0]-(r['first'][0][0] if r['first'] else 0))**2+(r['end'][0]['at'][1]+(r['advance'] or 0)-(r['first'][0][1] if r['first'] else 0))**2)**.5 for r in h['one'] if r['hits']), 2) for h in H}, 'state': {h['name']: sorted({q['state'] for r in h['one'] for q in r['hits']}) for h in H}, 'many': {n: {h['name']: [[q['who'], q['t']] for q in h['many'][n]['hits']] for h in H} for n in H[0]['many']}, 'advanceM': {h['name']: sorted({r['advance'] for r in h['one']}) for h in H}}
(D/'hits.json').write_text(json.dumps(s, ensure_ascii=False, indent=1)+'\n'); print({k: v for k, v in s.items() if k != 'table'}); print([(p.name, p.stat().st_size) for p in D.iterdir() if p.is_file()])
# 足した点（fill.cjs）の記録
n = json.loads(gzip.decompress((S/'m/M.8.json.gz').read_bytes())); (D/'c').mkdir(exist_ok=True)
(D/'c/M.7+.json.gz').write_bytes(gzip.compress(json.dumps({k: n.get(k) for k in ('runId', 'name', 'of', 'spec', 'todo', 'stepMax', 'minMargin', 'over')} | {'rows': [{'t': r['t'], 'max': r['max'], 'failures': r['failures'], 'hash': r['detail']['hash']} for r in n['rows']], 'spans': n['spans']}, ensure_ascii=False).encode(), 9, mtime=0))
