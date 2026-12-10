#!/usr/bin/env python3
"""歩き・走りの接地と空中の測定（2026-12-10、PA-R。QA 専用）。
使い方：python3 tools/qa/gait-metrics.py <move.json（MOVE_DETAIL=1 で撮ったもの）> [開始の秒] [終わりの秒] [許容 m（既定 0.02）]
- 40ms 以下の接地の途切れは同じ接地とつなぐ（着地の踵とつま先の入れ替わりで一瞬許容を越えるのを、空中と誤らない）。
- 接地：足裏の実際の点（踵・つま先）のどちらかが、その点の下の地面から「許容」以内。踵だけ・つま先だけの接地も接地と数える（空中と誤らない）。
- 最終の姿勢（画面の模型）と基本姿勢（キーの表と骨盤の直しだけ、IK と腰の下げの前）の両方で数える。足の固定（Foot Lock、作り上の支持）も別に数える。
- 出すもの：実際の移動の速さ・1周期（同じ足の接地から次の接地まで）・1歩の長さ・毎分の歩数・各足の接地時間と周期比・両足接地・両足が浮いている時間（ms と周期比）・
  足裏の地面からの高さ（最小・最大）・腰の上下の幅・蹴り出し（離地）と着地の時刻・地面の高さの変化（平らか）。
"""
import json, sys, math

path = sys.argv[1]
t0 = float(sys.argv[2]) if len(sys.argv) > 2 else None
t1 = float(sys.argv[3]) if len(sys.argv) > 3 else None
TOL = float(sys.argv[4]) if len(sys.argv) > 4 else 0.02
rows = [r for r in json.load(open(path)) if r.get('d')]
T0 = rows[0]['t']
for r in rows: r['tt'] = r['t'] - T0
if t0 is not None: rows = [r for r in rows if r['tt'] >= t0 and (t1 is None or r['tt'] <= t1)]
dt = rows[1]['tt'] - rows[0]['tt']


def h(p): return p[1] - p[3]


def contact(r, kind, sd):
    if kind == 'lock':
        return r['d']['lock'][0 if sd == 'L' else 1] == 1
    f = r['d'][kind][sd]
    return min(h(f['heel']), h(f['toe'])) <= TOL


def intervals(flags):
    out = []; st = None
    for i, c in enumerate(flags):
        if c and st is None: st = i
        if not c and st is not None: out.append((st, i)); st = None
    if st is not None: out.append((st, len(flags)))
    # 40ms 以下の短い途切れ（着地の時の踵とつま先の入れ替わりで許容を一瞬越えるなど）は同じ接地とつなぐ。走りの空中（100ms 以上）はつながない
    m = []
    for a, b in out:
        if m and (a - m[-1][1]) * dt <= 0.04 + 1e-9: m[-1] = (m[-1][0], b)
        else: m.append((a, b))
    return m


res = {'file': path.split('/')[-2], 'frames': len(rows), 'dt_ms': round(dt * 1000, 1), 'tol_m': TOL}
d0 = math.dist(rows[0]['P'][:2], rows[-1]['P'][:2]); res['speed_mps'] = round(d0 / (rows[-1]['tt'] - rows[0]['tt']), 3)
gs = [p[3] for r in rows for sd in 'LR' for p in (r['d']['fin'][sd]['heel'], r['d']['fin'][sd]['toe'])]
res['ground_range_m'] = round(max(gs) - min(gs), 4)
for kind in ('fin', 'base', 'lock'):
    o = {}
    flags = {sd: [contact(r, kind, sd) for r in rows] for sd in 'LR'}
    tds = {}
    for sd in 'LR':
        iv = intervals(flags[sd])
        full = [b - a for a, b in iv if a > 0 and b < len(rows)]
        tds[sd] = [a for a, b in iv if a > 0]
        o['contact_ms_' + sd] = round(sum(full) / len(full) * dt * 1000) if full else None
        o['touchdowns_s_' + sd] = [round(rows[a]['tt'], 3) for a in tds[sd]]
        o['liftoffs_s_' + sd] = [round(rows[b]['tt'], 3) for a, b in iv if b < len(rows)]
    per = [ (tds[sd][i + 1] - tds[sd][i]) * dt for sd in 'LR' for i in range(len(tds[sd]) - 1)]
    cyc = sum(per) / len(per) if per else None
    o['cycle_ms'] = round(cyc * 1000) if cyc else None
    if cyc:
        o['steps_per_min'] = round(2 / cyc * 60)
        o['step_len_m'] = round(res['speed_mps'] * cyc / 2, 3)
        for sd in 'LR':
            if o['contact_ms_' + sd]: o['duty_' + sd] = round(o['contact_ms_' + sd] / 1000 / cyc, 3)
    both = [flags['L'][i] and flags['R'][i] for i in range(len(rows))]
    air = [not flags['L'][i] and not flags['R'][i] for i in range(len(rows))]
    o['double_support_frac'] = round(sum(both) / len(rows), 3)
    o['flight_frac'] = round(sum(air) / len(rows), 3)
    fl = [b - a for a, b in intervals(air) if a > 0 and b < len(rows)]
    o['flight_ms_each'] = [round(x * dt * 1000) for x in fl]
    if kind != 'lock':
        for sd in 'LR':
            hs = [min(h(r['d'][kind][sd]['heel']), h(r['d'][kind][sd]['toe'])) for r in rows]
            o['sole_h_' + sd] = [round(min(hs), 3), round(max(hs), 3)]
    res[kind] = o
pel = [r['d']['pelvis'][0] - r['d']['fin']['L']['heel'][3] for r in rows]; bpel = [r['d']['pelvis'][1] - r['d']['fin']['L']['heel'][3] for r in rows]
res['pelvis_bob_m'] = {'final': round(max(pel) - min(pel), 3), 'base': round(max(bpel) - min(bpel), 3)}
res['config_duty'] = rows[0]['d'].get('duty')
print(json.dumps(res, ensure_ascii=False, indent=1))
