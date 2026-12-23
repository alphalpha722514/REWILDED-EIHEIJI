#!/usr/bin/env python3
"""AR-2：1.2cm を超えた検査点を「場所」で追って、入口から続く物と別の場所の物を分ける（独立確認の指摘で追加）。
lineage.cjs は部位の組の単位なので、同じ組の別の場所に出た貫通が「悪化」「再発」に入ることがある。ここでは相手の部位から見た位置（休みの座標×0.9＝世界の長さ）で追う。
決まり：1つ前の点で「入口から続く場所」にあった検査点から R 以内、または同じ検査点なら続き。R 以内に無ければ別の場所＝新規。いったん消えた後、前に超えた場所（入口・新規どちらも）から R 以内にまた出たら再発、それ以外は新規。R は研究用の値（既定 5cm。3・8cm でも出して、変わり方を見る）。
使い方：python3 -B tools/par-ar2/spots.py 出力.json 束.json.gz …"""
import gzip, json, math, sys
from pathlib import Path


def study(rows, R):
    near = lambda p, l: any(p[0] == q[0] or p[0].split('/')[1] == q[0].split('/')[1] and math.dist(p[2:], q[2:])*.9 <= R for q in l)
    live, past, out = {}, {}, {}   # 部位 → {種類: 点}
    for i, r in enumerate(rows):
        now = {}
        for part, pts in (r.get('deep') or {}).items():
            before, kinds, rest = live.get(part, {}), {}, list(pts)
            if i == 0:
                kinds['持ち越し'], rest = rest, []
            for kind in ('持ち越し', '新規', '再発'):   # 続き。同じ時刻の中でも R でつながる点をまとめる
                grow = list(before.get(kind, []))
                while grow and rest:
                    hit = [p for p in rest if near(p, grow)]
                    if not hit:
                        break
                    kinds.setdefault(kind, []).extend(hit); grow = hit; rest = [p for p in rest if p not in hit]
            back = [p for p in rest if near(p, past.get(part, []))]
            if back:
                kinds.setdefault('再発', []).extend(back)
            other = [p for p in rest if p not in back]
            if other:
                kinds.setdefault('新規', []).extend(other)
            now[part] = kinds
            for kind, l in kinds.items():
                top = max(l, key=lambda p: p[1]); e = out.setdefault((part, kind), {'part': part, 'kind': kind, 'first': r['t'], 'firstDepth': top[1], 'peak': 0, 'last': r['t'], 'rows': 0, 'deeperRows': 0})
                e['last'], e['rows'] = r['t'], e['rows']+1; e['resolved'] = None
                if top[1] > e['firstDepth']+1e-9:
                    e['deeperRows'] += 1
                if top[1] > e['peak']:
                    e.update(peak=top[1], peakAt=r['t'], peakPoint=top[0], peakPlace=top[2:])
        for (part, kind), e in out.items():
            if e.get('resolved') is None and e['last'] < r['t']:
                e['resolved'] = r['t']
        for part, kinds in live.items():
            for kind, l in kinds.items():
                if kind not in now.get(part, {}):
                    past.setdefault(part, []).extend(l)
        live = now
    return sorted(out.values(), key=lambda e: (e['first'], e['part']))


res = {}
for f in sys.argv[2:]:
    p = json.loads(gzip.decompress(Path(f).read_bytes())); res[p['name'].split('.')[0]] = {f'R{int(R*100)}cm': study(p['rows'], R) for R in (.05, .03, .08)}
Path(sys.argv[1]).write_text(json.dumps(res, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
for name, by in res.items():
    for k, l in by.items():
        print(name, k)
        for e in l:
            print('  ', e['part'], e['kind'], f"{e['first']:.5f}→{e['last']:.5f} 解消 {e['resolved']}", '最初', round(e['firstDepth']*100, 1), '最大', round(e['peak']*100, 1), '@', e['peakAt'], e['peakPlace'], '深くなった点', e['deeperRows'], '/', e['rows'])
