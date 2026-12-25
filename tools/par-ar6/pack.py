#!/usr/bin/env python3
"""AR-6：作業フォルダの測定結果を小さくして docs/par/ar6/ に残す。使い方：python3 -B tools/par-ar6/pack.py 作業フォルダ"""
import gzip, json, sys
from pathlib import Path
S = Path(sys.argv[1]); D = Path(__file__).resolve().parents[2]/'docs/par/ar6'; (D/'c').mkdir(exist_ok=True)
def z(p, x): (D/p).write_bytes(gzip.compress(json.dumps(x, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0))
rd = lambda p: json.loads(gzip.decompress(p.read_bytes()) if p.suffix == '.gz' else p.read_text())
rnd = lambda v: round(v, 5) if isinstance(v, float) else [rnd(q) for q in v] if isinstance(v, list) else {k: rnd(q) for k, q in v.items()} if isinstance(v, dict) else v
# 1. 高密度の検査（姿勢は案と motion.cjs から作り直せるので、判定の値だけを残す）
for i in range(9):
    p = S/f'm/Y.{i}.json.gz'
    if not p.exists(): continue
    b = rd(p); rows = [{'t': r['t'], 'max': r['max'], 'parts': {k: round(v['d'], 4) for k, v in r['official'].items() if isinstance(v, dict) and v['d'] > 0}, 'failures': r['failures'], 'joints': [j['bone'] if isinstance(j, dict) and 'bone' in j else j for j in r['joints']], 'support': r['support'], 'residual': r['residual'], 'slip': r['slip'], 'sole': [f['h'] for f in r['feet']], 'hash': r['detail']['hash']} for r in b['rows']]
    z(f'c/Y.{i}.json.gz', {k: b.get(k) for k in ('runId', 'name', 'spec', 'environment', 'nataOutline', 'fixed', 'summary', 'from', 'to')} | {'rows': rows, 'spans': b['spans']})
# 2. 場面ごとの記録
SETS = {'entry': {'c1': '早い・通常（早い入口は、直す前の動き E5）', 'c2': '通常の空振り・0.27秒・遅い', 'c3': '遅い空振り・戻りの途中・走り込み', 'd1': '早い入口の2案（E5・E6）。採用は E6'}, 'dense-entry': {'ad0': '遅い空振り 0〜0.12秒', 'ad2': '早い・通常・走り込み 0〜0.12秒', 'ad3': '第三段→第一段 0〜0.084秒', 'ad5': '早い：切り替わる直前から0.015秒', 'ad6': '通常：同じく0.012秒', 'ad7': '遅い空振り・走り込み：同じく0.01秒', 'ad8': '第三段→第一段 0.054〜0.12秒'},
        'chain': {'ch1': '第三段→第一段（Y、480Hz）と、第一段だけ', 'ch3': '今の本編（旧）の第三段→第一段と、第一段だけ', 'ch2': '相手との距離を変えた第一段だけ', 'ch4': '構えから始めた第一段だけ・旧の連携', 'ch5': '今の本編で、構えの揺れの時点・歩き・走りの後の第一段だけ'}, 'after-review': {'v1': '0.300・0.317・0.333秒の入口（直した後）', 'v2': '第二段の後に動いてから押した11通り（直した後）'}, 'exit': {'d2': '移動・回避・のけぞり'}, 'wall': {'d3': '壁・向き替え・走り込みの早押し', 'd4': '今の本編の壁'},
        'ki15': {'ki-off': '修正なし', 'ki-ar5': 'AR-5 の直し', 'kc7': 'AR-6 の直し', 'kx-off': '修正なし（止まる・回避・のけぞり）', 'kx-ar6': 'AR-6 の直し（同じ場面）', 'kic-off': 'Chromium・修正なし', 'kic-ar6': 'Chromium・AR-6 の直し'}, 'hz': {f'hz{i}': n for i, n in enumerate(['20Hz', '30Hz', '60Hz', '120Hz', '144Hz', '240Hz', '可変'], 1)}}
KEEP = ('nan', 'off', 'key', 'id', 't', 'phase', 'lt', 'stop', 'p', 'max', 'step', 'sole', 'dps', 'joint', 'dodge', 'stag', 'mm', 'goal', 'ik', 'slip')
SMALL = {'hz': ('key', 'p', 'step', 'nan', 'off'), 'ki15': ('id', 'step', 'sole', 'nan', 'ik', 'slip', 'dodge', 'stag'), 'dense-entry': ('id', 't', 'max', 'mm', 'goal')}
for k, L in SETS.items():
    o = {'about': L}
    for f in L:
        if not (S/f'{f}.json').exists(): print('無い', f); continue
        o[f] = [{**{q: x.get(q) for q in ('name', 'job', 'wall', 'events', 'log', 'error') if x.get(q) is not None}, 'rows': rnd([{**{q: r[q] for q in SMALL.get(k, KEEP) if r.get(q) not in (None, False)}, **({'over': {p: r['depth'][p] for p in r['over']}} if r.get('over') else {})} for r in x['rows'] if k != 'dense-entry' or r.get('max') is not None])} for x in rd(S/f'{f}.json')]
    z(f'flow-{k}.json.gz', o)
# 3. 当たり（X・旧は AR-5 の記録と同じ条件。Y は、遅い・早い・通常の3つの入口）
f = lambda x: {(o['kind'], o['side'], o['d']): (o['hits'][0]['t'] if o['hits'] else None) for o in x['one']}; X = json.loads((D.parent/'ar5/hits.json').read_text()); XT = {(t['kind'], t['side'], t['d']): t['X'] for t in X['table']}; H = {e: {x['name']: x for x in rd(S/f'{n}.json')} for e, n in (('遅い', 'hL'), ('早い', 'hE'), ('通常', 'hN'))}; old = f(H['遅い']['old'])
s = {'conditions': len(old), 'hit': {'旧': sum(v is not None for v in old.values()), 'X': sum(v is not None for v in XT.values()), **{'Y '+e: sum(v is not None for v in f(h['Y']).values()) for e, h in H.items()}}, 'many': {n: {'旧': len({q['who'] for q in H['遅い']['old']['many'][n]['hits']}), 'X': X['many'][n]['X'], **{'Y '+e: len({q['who'] for q in h['Y']['many'][n]['hits']}) for e, h in H.items()}} for n in H['遅い']['old']['many']}, 'table': [{'kind': k[0], 'side': k[1], 'd': k[2], '旧': v, 'X': XT[k], **{'Y '+e: f(h['Y'])[k] for e, h in H.items()}} for k, v in old.items()]}
s['旧だけ当たる'] = [[t['kind'], t['side'], t['d']] for t in s['table'] if t['旧'] and not t['Y 遅い']]; s['Xと違う'] = [[t['kind'], t['side'], t['d']] for t in s['table'] if any(bool(t['X']) != bool(t['Y '+e]) for e in H)]
(D/'hits.json').write_text(json.dumps(s, ensure_ascii=False, indent=1)+'\n'); print({k: v for k, v in s.items() if k != 'table'})
# 4. 小さい記録
for a, b in (('blend.json', 'ki15-attack-same.json'), ('blade.json', 'bladecheck-Y.json'), ('safe-now.json', 'safety-now.json'), ('safe-bugs.json', 'safety-bugs.json'), ('bt1.json', 'battle.json')):
    if (S/a).exists(): (D/b).write_text(json.dumps(rd(S/a), ensure_ascii=False)+'\n')
for a, b in (('kitable.txt', 'ki15-table.txt'), ('k18.txt', 'ki18-table.txt')):
    if (S/a).exists(): (D/b).write_text((S/a).read_text())
t = {p.stem[6:]: [l for l in p.read_text().split('\n') if l.startswith('|C|')] for p in S.glob('tower-*.txt')}; (D/'tower.json').write_text(json.dumps(t, ensure_ascii=False, indent=1)+'\n')
if (S/'k18-final.json').exists(): z('ki18.json.gz', [{k: v for k, v in x.items() if k != 'slf'} for x in rd(S/'k18-final.json')])
L = {p.stem[5:]: rd(p) for p in sorted(S.glob('live-*.json'))}
if L: z('live.json.gz', L)
print(sum(p.stat().st_size for p in D.rglob('*') if p.is_file())//1024, 'KB', [(p.name, p.stat().st_size//1024) for p in sorted(D.rglob('*.gz'))])
