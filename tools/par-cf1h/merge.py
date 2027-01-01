#!/usr/bin/env python3
"""CF-1-H：fit.py が出した腕・鉈のキーを、table.js へ書き写す。使い方：python3 -B tools/par-cf1h/merge.py 技 調整.json"""
import json, re, sys
from pathlib import Path
p = Path(__file__).resolve().parent/'table.js'; s = p.read_text(encoding='utf-8'); m = sys.argv[1]; V = json.loads(Path(sys.argv[2]).read_text()); i = s.index(f'  T.{m}={{')
num = lambda x: ('%.3f' % x).rstrip('0').rstrip('.').replace('-0.', '-.').replace('0.', '.', 1) if abs(x) < 1 else ('%.1f' % x).rstrip('0').rstrip('.')
fix = lambda x: '0' if num(x) in ('', '-', '.', '-.') else num(x)
for k in ('r', 'rp', 'l', 'lp', 'q'):
    j = s.index(f'\n    {k}:[', i)+1; e = s.index('\n', j); tail = ',' if s[j:e].rstrip().endswith(',') else ''; s = s[:j]+f'    {k}:['+','.join('['+fix(t)+',['+','.join(map(fix, v))+']]' for t, v in V[k][:-1])+']'+tail+s[e:]
p.write_text(s, encoding='utf-8'); print(m, 'を書き写した')
