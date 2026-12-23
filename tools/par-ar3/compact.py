#!/usr/bin/env python3
"""AR-3：measure.cjs・spot.cjs の束から姿勢を除いた記録を作る。使い方：python3 -B tools/par-ar3/compact.py 出力フォルダ 束.json.gz …"""
import gzip, hashlib, json, sys
from pathlib import Path
for p in sys.argv[2:]:
    raw = Path(p).read_bytes(); n = json.loads(gzip.decompress(raw))
    rows = [{'t': r['t'], 'max': r['max'], 'parts': {k: [v['d'], v['n'], v['at']] for k, v in r['official'].items() if isinstance(v, dict) and v['d'] > 0}, 'failures': r['failures'], 'joints': r['joints'], 'support': r['support'], 'residual': r['residual'], 'slip': r['slip'], 'sole': [f['h'] for f in r['feet']], 'hash': r['detail']['hash'], **({'over': r['deep']} if r.get('deep') else {})} for r in n['rows']]
    out = {k: n.get(k) for k in ('runId', 'name', 'spec', 'environment', 'nataOutline', 'fixed', 'summary', 'from', 'to')} | {'sourceSHA256': hashlib.sha256(raw).hexdigest(), 'rows': rows, 'spans': [[s['from'], s['to'], round(s['stepMm'], 3), s['who'], round(s['safeMm'], 2), s['risk'], s.get('contactMm')] for s in n['spans']]}
    q = Path(sys.argv[1])/(n['name']+'.json.gz'); q.write_bytes(gzip.compress(json.dumps(out, ensure_ascii=False).encode('utf-8'), 9, mtime=0)); print(q, q.stat().st_size)
