#!/usr/bin/env python3
"""KI-20R：check.py の結果（組ごとの JSON）を、1条件1行の表にする。使い方：python3 -B tools/par-ki20r/rows.py 出力.tsv 結果.json …"""
import json, sys
from pathlib import Path
H = ['条件', '腰の最低_土台m', '腰の最低_直した版m', '沈みのコマ_土台', '沈みのコマ_直した版', '後ろ向きの足のコマ_土台', '後ろ向きの足のコマ_直した版', '直した', '左足を寄せたm', '足の滑り_直した版mm', 'IKの残り_直した版mm', '足首の1コマの最大の回り_土台°', '足首の1コマの最大の回り_直した版°', '足首が90°を超えたコマ_土台', '足首が90°を超えたコマ_直した版', '足の最大の速さ_土台', '足の最大の速さ_直した版', '腰の1コマの動き_土台m', '腰の1コマの動き_直した版m', '体の中心の一番後ろ_土台m', '体の中心の一番後ろ_直した版m', '姿の差の最大cm', '戦いの中身の違い', '帯の違うコマ', '不合格']
rows = ['\t'.join(H)]
for f in sys.argv[2:]:
    D = json.loads(Path(f).read_text()); bad = {}
    for b in D['不合格']: bad.setdefault(b[0], []).append(b[1])
    for n, o in D['結果'].items():
        a, b = o['off'], o['fix']; g = lambda m, k: m.get(k, '') if m.get('n1') else '第一段なし'
        rows.append('\t'.join(map(str, [n, g(a, 'hip'), g(b, 'hip'), g(a, 'low'), g(b, 'low'), g(a, 'rev'), g(b, 'rev'), 1 if o['ki'] else 0, (o['ki'] or {}).get('L', 0), g(b, 'slip'), g(b, 'ik'), g(a, 'ankle'), g(b, 'ankle'), g(a, 'flip'), g(b, 'flip'), g(a, 'speed'), g(b, 'speed'), g(a, 'drop'), g(b, 'drop'), g(a, 'back'), g(b, 'back'), o['diff'][0], o['game'] or 0, o['band'], '・'.join(bad.get(n, [])) or 0])))
Path(sys.argv[1]).write_text('\n'.join(rows)+'\n', encoding='utf-8'); print(len(rows)-1, '行')
