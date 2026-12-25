#!/usr/bin/env python3
"""AR-6（AR-4 の写し）：台帳（ledger.jsonl）の合計。使い方：python3 tools/par-ar6/count.py"""
import json, datetime
from pathlib import Path
L = [json.loads(x) for x in (Path(__file__).resolve().parents[2]/'docs/par/ar6/ledger.jsonl').read_text().splitlines() if x.strip()]
p = lambda s: datetime.datetime.fromisoformat(s.replace('Z', '+00:00')); r = {}
for e in L:
    x = r.setdefault(e['environment'], {'runs': 0, 'official': 0, 'unknown': 0, 'seconds': 0}); x['runs'] += 1; x['official'] += e.get('officialPoints') or 0; x['unknown'] += e.get('officialPoints') is None; x['seconds'] += (p(e['end'])-p(e['start'])).total_seconds()
spans = sorted((p(e['start']), p(e['end'])) for e in L); busy = 0; cur = None
for a, b in spans:
    if cur and a <= cur[1]: cur[1] = max(cur[1], b)
    else: busy += (cur[1]-cur[0]).total_seconds() if cur else 0; cur = [a, b]
busy += (cur[1]-cur[0]).total_seconds()
print(json.dumps({'記録': r, '道具が動いていた分（重なりは1回）': round(busy/60, 1), '始めから今までの分': round((max(b for _, b in spans)-min(a for a, _ in spans)).total_seconds()/60, 1), '失敗・中断': [(e['tool'], e.get('note', ''), e['exit']) for e in L if e.get('exit') != 0]}, ensure_ascii=False))
