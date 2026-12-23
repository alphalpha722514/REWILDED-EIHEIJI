#!/usr/bin/env python3
"""AR-2：工程C〜E の測り直しの束をまとめる。使い方：python3 -B tools/par-ar2/collect.py <束のフォルダ> <出力.json>"""
import gzip, json, sys
from pathlib import Path
src, out = Path(sys.argv[1]), {}
load = lambda p: json.loads(gzip.decompress(p.read_bytes()))
for name, files in {'final-1': [f'final-1.{i}' for i in range(1, 7)], 'whole-late': ['whole-late'], 'whole-normal': ['whole-normal'], 'whole-early': ['whole-early']}.items():
    packs = [load(src/f'{f}.json.gz') for f in files]
    rows = [r for p in packs for r in p['rows']]
    spans = [s for p in packs for s in ([p['first']] if p['first'] else [])+p['spans']]
    t = [r['t'] for r in rows]
    assert all(a < b for a, b in zip(t, t[1:])) and len(spans) == len(t)-1 and all(s['from'] == a and s['to'] == b for s, a, b in zip(spans, t, t[1:])), name
    far = [s for s in spans if s['stepMm'] > s['goal']+1e-6]
    fails = {}
    for r in rows:
        for f in r['failures']:
            fails.setdefault(f, [r['t'], r['t'], 0]); fails[f][1] = r['t']; fails[f][2] += 1
    parts = {}
    for r in rows:
        for k, v in r['official'].items():
            if isinstance(v, dict) and v['d'] > 0:
                q = parts.setdefault(k, {'maxCm': 0, 'at': r['t'], 'touch': [r['t'], r['t']], 'over': None, 'overPoints': 0})
                q['touch'][1] = r['t']
                if v['d']*100 > q['maxCm']+1e-9:
                    q['maxCm'], q['at'] = round(v['d']*100, 1), r['t']
                if v['d'] > .012:
                    q['over'] = [q['over'][0] if q['over'] else r['t'], r['t']]; q['overPoints'] += 1
    out[name] = {'samples': len(rows), 'codexSamples': packs[0]['source']['full'], 'duration': packs[0]['summary']['duration'], 'maxCm': round(max(r['max'] for r in rows)*100, 1), 'over': sum(r['max'] > .012 for r in rows), 'parts': parts,
                 'failures': {k: {'from': a, 'to': b, 'points': n} for k, (a, b, n) in fails.items()}, 'jointNames': sorted({j for r in rows for j in r['joints']}), 'maxResidualMm': max(r['residual'] for r in rows)*1000, 'maxSlipMm': max(r['slip'] for r in rows)*1000,
                 'soleMm': [min(f['h'] for r in rows for f in r['feet'])*1000, max(f['h'] for r in rows for f in r['feet'])*1000], 'density': {'maxStepMm': max(s['stepMm'] for s in spans), 'maxSeconds': max(s['dt'] for s in spans), 'unmet': len(far), 'unmetSeconds': sum(s['dt'] for s in far), 'minMarginMm': min(s['safeMm'] for s in spans), 'noMargin': sum(s['safeMm'] <= 0 for s in spans)},
                 'handoff': packs[0]['summary']['handoff'], 'peakDegPerSec960': {k: round(v['degPerSec'], 2) for k, v in packs[0]['rates'].items() if v['limit']}, 'lineage': packs[0].get('lineage') and {k: packs[0]['lineage'][k] for k in ('summary', 'events')}}
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
for k, v in out.items():
    print(k, {a: v[a] for a in ('samples', 'maxCm', 'over', 'failures', 'density', 'maxResidualMm', 'maxSlipMm')}, v['jointNames'], {a: (b['maxCm'], b['over']) for a, b in v['parts'].items()})
    for e in (v['lineage'] or {}).get('events', []):
        print('   ', e['part'], e['kind'], e['first'], '最初', e['firstDepth'], '最大', e['peak'], '@', e['peakAt'], '解消', e['resolved'], '点', e['maxPoints'], '悪化', e['worse'], '不明', e['unknown'])
