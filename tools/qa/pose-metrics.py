#!/usr/bin/env python3
"""pose-capture.py の pose.json から、足・頭・武器・移動の数を出す（2026-12-04）。
使い方：python3 tools/qa/pose-metrics.py <pose.json> [...]
- 接地：かかとかつま先が地面から 2cm 以内のコマを「接地」とみなす（暫定の目安）。接地が続く間の、つま先・かかとの水平のずれの最大と合計。
- 浮き・埋まり：足裏（かかと・つま先の低い方）の地面からの高さの最小・最大。
- 頭：頭の正面と攻撃の向き（主人公の向き）との水平の角度、コマごとの変化の最大。
- 移動：主人公の座標の動きと、描画の位置との差。
- 武器：刃先のコマごとの動きの最大（攻撃中・攻撃の後の1コマ）。
数は描画した後の姿勢から計算したもの。自然さ・かっこよさの判定ではない。"""
import json, math, sys

TH = 0.02


def run(path):
    rows = json.load(open(path))
    out = {'file': path, 'frames': len(rows)}
    for side in 'LR':
        drift = []; total = 0; cur = None; air = []
        for r in rows:
            p = r['parts']; h = p.get('heel' + side); t = p.get('toe' + side)
            if not h or not t:
                continue
            hh = h[1] - h[3]; th = t[1] - t[3]; low = min(hh, th)
            air.append(low)
            pt = t if th <= hh else h
            if low <= TH:
                if cur is None:
                    cur = (h, t, 0.0)
                else:
                    d = max(math.dist(h[0:3:2], cur[0][0:3:2]), math.dist(t[0:3:2], cur[1][0:3:2]))
                    cur = (cur[0], cur[1], max(cur[2], d))
            else:
                if cur is not None:
                    drift.append(cur[2])
                cur = None
        if cur is not None:
            drift.append(cur[2])
        out['foot' + side] = {'contact_runs': len(drift), 'max_drift_m': round(max(drift), 3) if drift else None,
                             'sum_drift_m': round(sum(drift), 3), 'min_height_m': round(min(air), 3) if air else None, 'max_height_m': round(max(air), 3) if air else None}
    ang = []; prev = None; jump = 0
    for r in rows:
        p = r['parts']; f = p.get('headFwd'); P = p['P']
        if not f:
            continue
        a = math.degrees(math.atan2(f[0], f[2]) - P[2]); a = (a + 180) % 360 - 180
        ang.append(a)
        if prev is not None:
            jump = max(jump, abs((a - prev + 180) % 360 - 180))
        prev = a
    out['head'] = {'max_abs_deg_from_facing': round(max(map(abs, ang)), 1) if ang else None, 'max_step_deg': round(jump, 1)}
    P0 = rows[0]['parts']['P']; P1 = rows[-1]['parts']['P']
    off = [math.dist(r['parts']['P'][:2], r['parts']['drawn']) for r in rows if r['parts'].get('drawn')]
    out['move'] = {'player_moved_m': round(math.dist(P0[:2], P1[:2]), 3), 'max_drawn_offset_m': round(max(off), 3) if off else None}
    tips = [r['parts'].get('blade', {}).get('tip') if r['parts'].get('blade') else None for r in rows]
    hand = [r['parts']['handR']['p'] for r in rows]
    mx = 0
    for i in range(1, len(rows)):
        mx = max(mx, math.dist(hand[i], hand[i - 1]))
    out['handR_max_step_m'] = round(mx, 3)
    return out


for p in sys.argv[1:]:
    print(json.dumps(run(p), ensure_ascii=False))
