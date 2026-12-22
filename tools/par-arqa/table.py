#!/usr/bin/env python3
"""AR-QA：4つの測定（Node・Chromium × 旧・新）を部位ごとの表にする。1.2cm の基準（d>0.012 で超過）は変えない。
n は mesh-check の既存の数え方（深さ 1.2cm 以上＝格子1目以上の点の数）。"""
import json, sys
from pathlib import Path
D = Path(__file__).resolve().parents[2]/'docs/par/arqa'
R = {(e, v): json.loads((D/f'{e}-{v}.json').read_text(encoding='utf-8')) for e in ('node', 'chromium') for v in ('old', 'new')}
LIM = .012
rows, out = [], {'cases': {}}
for name in R['node', 'old']['cases']:
    c = {k: R[k]['cases'][name] for k in R}
    parts = sorted(set().union(*[x['parts'] for x in c.values()]))
    case = {'kind': c['node', 'old']['kind'], 'src': c['node', 'old']['src'], 't': c['node', 'old']['t'], 'parts': {}}
    for p in parts:
        v = {f'{e}-{w}': c[e, w]['parts'].get(p, {'d': 0, 'n': 0}) for (e, w) in c}
        if all(x['d'] == 0 for x in v.values()):
            continue
        case['parts'][p] = v
    for e in ('node', 'chromium'):
        for w in ('old', 'new'):
            x = c[e, w]
            case[f'{e}-{w}'] = {'max': x['max'], 'fail': x['max'] > LIM, 'chestRestY': x['chestRestY'],
                                'over': sorted(k for k, y in x['parts'].items() if y['d'] > LIM)}
    case['changedByFix'] = {e: case[f'{e}-old']['fail'] != case[f'{e}-new']['fail'] for e in ('node', 'chromium')}
    case['nodeVsChromium'] = {w: {'max': [case[f'node-{w}']['max'], case[f'chromium-{w}']['max']],
                                  'sameVerdict': case[f'node-{w}']['fail'] == case[f'chromium-{w}']['fail'],
                                  'sameParts': all(case['parts'][p][f'node-{w}'] == case['parts'][p][f'chromium-{w}'] for p in case['parts'])} for w in ('old', 'new')}
    out['cases'][name] = case
(D/'compare.json').write_text(json.dumps(out, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
for name, c in out['cases'].items():
    print(f"== {name}（{c['kind']}）", {k: (c[k]['max'], 'NG' if c[k]['fail'] else 'OK') for k in ('node-old', 'node-new', 'chromium-old', 'chromium-new')})
    for p, v in c['parts'].items():
        print('   ', p, ' '.join(f"{k}:{x['d']*100:.1f}cm/{x['n']}" for k, x in v.items()))
    print('    修正で合否が変わった', c['changedByFix'], ' Node と Chromium', {w: (x['sameVerdict'], x['sameParts']) for w, x in c['nodeVsChromium'].items()})
