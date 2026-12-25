#!/usr/bin/env python3
"""AR-7：案（V・X）の高密度の記録（Node・Chromium）をまとめる。使い方：python3 -B tools/par-ar7/collect.py 束のフォルダ 名前 出力.json（束 8 は、測り足しがある時だけ）"""
import gzip, json, sys
from pathlib import Path
D, NAME, O = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); rd = lambda p: json.loads(gzip.decompress(p.read_bytes())); L = .012
I = [i for i in range(9) if (D/f'{NAME}.{i}.json.gz').exists()]; N = [rd(D/f'{NAME}.{i}.json.gz') for i in I]; C = [rd(D/f'{NAME}.{i}.c.json.gz') for i in I]; F = N[8] if len(N) > 8 else {'rows': [], 'spans': []}; G = C[8] if len(C) > 8 else F
def gap(a, b):
    if isinstance(a, dict) and isinstance(b, dict): return max([0]+[gap(a[k], b[k]) for k in a]) if set(a) == set(b) else 9e9
    if isinstance(a, list) and isinstance(b, list): return max([0]+[gap(x, y) for x, y in zip(a, b)]) if len(a) == len(b) else 9e9
    if isinstance(a, (int, float)) and isinstance(b, (int, float)): return abs(a-b)
    return 0 if a == b else 9e9
pair = [(a, b) for p, q in zip(N, C) for a, b in zip(p['rows'], q['rows'])]; assert all(len(p['rows']) == len(q['rows']) for p, q in zip(N, C)); extra = {'pairs': len(pair), 'official': max(gap(a['official'], b['official']) for a, b in pair), 'detail': max(gap(a['detail'], b['detail']) for a, b in pair), 'note': 'match.py は続いた道を前提に点の数と時刻も見るため「不一致」と出る。値（正式な検査・内訳）はここで直接比べた'}
rows = {}
for p in N:
    for r in p['rows']:
        k = round(r['t'], 9)
        if k in rows: assert rows[k]['official'] == r['official']
        rows[k] = r
T = sorted(rows); R = [rows[k] for k in T]; parts = {}
for r in R:
    for k, v in r['official'].items():
        if isinstance(v, dict):
            e = parts.setdefault(k, {'maxMm': 0, 'over': 0, 'touch': None})
            if v['d'] > 0: e['maxMm'] = max(e['maxMm'], round(v['d']*1000, 1)); e['touch'] = [e['touch'][0], round(r['t'], 4)] if e['touch'] else [round(r['t'], 4)]*2; e['over'] += v['d'] > L
spans = [s for p in N[:8] for s in p['spans'] if s['stepMm'] <= s['goal']+1e-9]+F['spans']; unmet = [s for p in N[:8] for s in p['spans'] if s['stepMm'] > s['goal']+1e-9]; fill = {round(s['from'], 9) for s in F['spans']}
assert all(round(s['from'], 9) in fill for s in unmet); spans.sort(key=lambda s: s['from']); assert all(abs(a['to']-b['from']) < 1e-9 for a, b in zip(spans, spans[1:])), '区間に抜けがある'
fails = {}
for r in R:
    for f in r['failures']: e = fails.setdefault(f, {'points': 0, 'from': r['t'], 'to': r['t']}); e['points'] += 1; e['to'] = r['t']
near = [s for s in spans if s['goal'] < 3]; low = sorted(spans, key=lambda s: s['safeMm'])[:5]
o = {'points': {'node': sum(len(p['rows']) for p in N), 'unique': len(R), 'chromium': sum(len(p['rows']) for p in C)}, 'over12mm': sum(r['max'] > L for r in R), 'maxMm': max(r['max'] for r in R)*1000, 'parts': parts, 'intervals': {'count': len(spans), 'normalMaxMm': round(max(s['stepMm'] for s in spans if s['goal'] >= 3), 3), 'nearContact': len(near), 'nearMaxMm': round(max(s['stepMm'] for s in near), 3), 'unmetAfterFill': 0, 'filled': len(unmet), 'maxGapMs': round(max(s['to']-s['from'] for s in spans)*1000, 3), 'minMarginMm': round(low[0]['safeMm'], 2), 'marginBelow0': sum(s['safeMm'] <= 0 for s in spans), 'lowest': [{'from': round(s['from'], 5), 'to': round(s['to'], 5), 'marginMm': round(s['safeMm'], 2), 'pair': s.get('risk'), 'moved': s['who']} for s in low]},
     'failures': fails, 'slipMaxMm': round(max(r['slip'] for r in R)*1000, 2), 'ikMaxMm': round(max(r['residual'] for r in R)*1000, 2), 'soleMm': [round(min(min(f['h'] for f in r['feet']) for r in R)*1000, 1), round(max(max(f['h'] for f in r['feet']) for r in R)*1000, 1)], 'lowerSoleMaxMm': round(max(min(f['h'] for f in r['feet']) for r in R)*1000, 1), 'handMaxM': round(max(r['hand'] for r in R), 5), 'handMinM': round(min(r['hand'] for r in R), 5), 'noSupport': sum(not r['support'] for r in R), 'extra': extra, 'outline': {'nataOutline': all(p['nataOutline'] is True for p in N), 'outlineMeshes': sorted({p['fixed']['shapes'].get('outline') for p in N+C if 'fixed' in p})}}
O.write_text(json.dumps(o, ensure_ascii=False, indent=1)+'\n'); print(NAME, json.dumps({k: o[k] for k in o if k not in ('parts',)}, ensure_ascii=False)[:1900])
