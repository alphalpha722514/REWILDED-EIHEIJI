#!/usr/bin/env python3
"""pose-capture.py の pose.json から、足・頭・武器・移動の数を出す（2026-12-04）。
使い方：python3 tools/qa/pose-metrics.py <pose.json> [...]
- 接地：かかとかつま先が地面から 2cm 以内のコマを「接地」とみなす（暫定の目安）。接地が続く間の、つま先・かかとの水平のずれの最大と合計。
- 浮き・埋まり：足裏（かかと・つま先の低い方）の地面からの高さの最小・最大。
- 頭：頭の正面と攻撃の向き（主人公の向き）との水平の角度、コマごとの変化の最大。
- 移動：主人公の座標の動きと、描画の位置との差。
- 武器：刃先のコマごとの動きの最大（攻撃中・攻撃の後の1コマ）。
- 自己衝突の疑い（2026-12-05）：関節から部位をカプセルで近似し、離れているべき組（前腕と胴・腕と頭・刃と頭や脚・左右の腕や脚）の重なりの深さの最大と、そのコマ・技・時刻。半径は仮。疑いは画面で確かめる。
- 体（2026-12-04 の2）：腰の高さ（左右の股関節の中点の地面からの高さ。最小・平均・最大）・膝の曲がり（0°＝伸び切り）・推定の重心と支持の範囲の余裕（内側が正）・動きを含む重心（XcoM）の余裕の最小。重さの配分は仮で、人の体の正確な質量ではない。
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
    # 2026-12-04（2）：腰の高さ・膝の角度・推定の重心と支持の範囲（接地している足のかかと・つま先の凸包）。重さの配分は仮（pose-capture.py）
    hip = []; knee = []; marg = []; xmarg = []; coms = []
    for r in rows:
        p = r['parts']
        if p.get('legL') and p.get('legR'):
            mid = [(p['legL']['p'][i] + p['legR']['p'][i]) / 2 for i in range(3)]
            hip.append(mid[1] - p['ground'])
        for sd in 'LR':
            a_, b_, c_ = p.get('leg' + sd), p.get('shin' + sd), p.get('ankle' + sd)
            if a_ and b_ and c_:
                u = [a_['p'][i] - b_['p'][i] for i in range(3)]; w = [c_[i] - b_['p'][i] for i in range(3)]
                cosv = sum(u[i] * w[i] for i in range(3)) / max(1e-9, math.hypot(*u) * math.hypot(*w))
                knee.append(180 - math.degrees(math.acos(max(-1, min(1, cosv)))))  # 0°＝伸び切り
        com = p.get('com'); coms.append(com)
        pts = []
        for sd in 'LR':
            h = p.get('heel' + sd); t = p.get('toe' + sd)
            if h and t and min(h[1] - h[3], t[1] - t[3]) <= TH:
                pts += _sole(h, t)
        if com and len(pts) >= 2:
            marg.append(_margin((com[0], com[2]), pts))
        else:
            marg.append(None)
    # 動きを含む重心（Hof の XcoM の考え方。ω0=√(g/l)、l は重心の高さ）。1/60秒の差から速度を出す
    for i in range(1, len(rows)):
        c0, c1 = coms[i - 1], coms[i]
        p = rows[i]['parts']; pts = []
        for sd in 'LR':
            h = p.get('heel' + sd); t = p.get('toe' + sd)
            if h and t and min(h[1] - h[3], t[1] - t[3]) <= TH:
                pts += _sole(h, t)
        if c0 and c1 and len(pts) >= 2:
            l = max(0.3, c1[1] - p['ground']); w0 = math.sqrt(9.81 / l)
            vx, vz = (c1[0] - c0[0]) * 60, (c1[2] - c0[2]) * 60
            xmarg.append(_margin((c1[0] + vx / w0, c1[2] + vz / w0), pts))
    ok = [m for m in marg if m is not None]
    out['body'] = {'hip_height_m': [round(min(hip), 3), round(sum(hip) / len(hip), 3), round(max(hip), 3)] if hip else None,
                   'knee_bend_deg': [round(min(knee), 1), round(sum(knee) / len(knee), 1), round(max(knee), 1)] if knee else None,
                   'com_margin_m': [round(min(ok), 3), round(sum(ok) / len(ok), 3)] if ok else None,
                   'com_outside_frames': sum(1 for m in ok if m < 0), 'airborne_frames': sum(1 for m in marg if m is None),
                   'xcom_margin_min_m': round(min(xmarg), 3) if xmarg else None}
    out['self_collision'] = _collide(rows)
    if any(r.get('mesh') for r in rows):
        out['mesh'] = _mesh(rows)
    return out


# 自己衝突の目安（2026-12-05）：関節の位置から部位をカプセル（線分＋半径）で近似し、離れているべき組の重なりを出す。
# 半径は目で合わせた仮の値（モデルの正確な形ではない）。重なりは「疑い」で、貫通かどうかは画面で確かめる。
RAD = {'torso': 0.15, 'head': 0.13, 'uarm': 0.045, 'farm': 0.04, 'thigh': 0.065, 'shin': 0.05, 'blade': 0.02}


def _segd(p1, q1, p2, q2):
    import numpy as np
    p1, q1, p2, q2 = map(np.array, (p1, q1, p2, q2))
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1 @ d1, d2 @ d2, d2 @ r
    if a < 1e-9 and e < 1e-9:
        return float(np.linalg.norm(r))
    c = d1 @ r; b = d1 @ d2; den = a * e - b * b
    s_ = min(1, max(0, (b * f - c * e) / den)) if den > 1e-12 else 0
    t = (b * s_ + f) / e if e > 1e-9 else 0
    if t < 0: t = 0; s_ = min(1, max(0, -c / a))
    elif t > 1: t = 1; s_ = min(1, max(0, (b - c) / a))
    return float(np.linalg.norm(p1 + d1 * s_ - (p2 + d2 * t)))


def _collide(rows):
    worst = {}
    for r in rows:
        p = r['parts']; g = lambda k: (p.get(k) or {}).get('p') if isinstance(p.get(k), dict) else p.get(k)
        need = ['legL', 'legR', 'shinL', 'shinR', 'armL', 'armR', 'foreL', 'foreR', 'handL', 'handR', 'head']
        if any(g(k) is None for k in need) or not p.get('ankleL'):
            continue
        hip = [(g('legL')[i] + g('legR')[i]) / 2 for i in range(3)]; sh = [(g('armL')[i] + g('armR')[i]) / 2 for i in range(3)]
        head = g('head'); headTop = [head[0], head[1] + 0.22, head[2]]
        S = {'torso': (hip, sh, RAD['torso']), 'head': (head, headTop, RAD['head']),
             'uarmL': (g('armL'), g('foreL'), RAD['uarm']), 'uarmR': (g('armR'), g('foreR'), RAD['uarm']),
             'farmL': (g('foreL'), g('handL'), RAD['farm']), 'farmR': (g('foreR'), g('handR'), RAD['farm']),
             'thighL': (g('legL'), g('shinL'), RAD['thigh']), 'thighR': (g('legR'), g('shinR'), RAD['thigh']),
             'shinL': (g('shinL'), p['ankleL'], RAD['shin']), 'shinR': (g('shinR'), p['ankleR'], RAD['shin'])}
        if p.get('blade'):
            S['blade'] = (p['blade']['base'], p['blade']['tip'], RAD['blade'])
        pairs = [('farmL', 'torso'), ('farmR', 'torso'), ('farmL', 'head'), ('farmR', 'head'), ('uarmL', 'head'), ('uarmR', 'head'),
                 ('farmL', 'farmR'), ('thighL', 'thighR'), ('shinL', 'shinR'), ('blade', 'head'), ('blade', 'torso'),
                 ('blade', 'thighL'), ('blade', 'thighR'), ('blade', 'shinL'), ('blade', 'shinR'), ('farmR', 'thighL'), ('farmR', 'thighR')]
        for a_, b_ in pairs:
            if a_ not in S or b_ not in S:
                continue
            A, B = S[a_], S[b_]
            depth = A[2] + B[2] - _segd(A[0], A[1], B[0], B[1])
            if depth > 0.01:
                key = a_ + '-' + b_; at = r.get('atk') or {}
                if key not in worst or depth > worst[key][0]:
                    worst[key] = (round(depth, 3), r['frame'], at.get('id'), at.get('t'))
    return {k: {'depth_m': v[0], 'frame': v[1], 'id': v[2], 't': v[3]} for k, v in sorted(worst.items(), key=lambda kv: -kv[1][0])}


def _mesh(rows):
    # 2026-12-06：表示モデルの面での貫通（tools/qa/mesh-check.js、pose-capture の POSE_MESH=1）。組ごとに最大の深さ・そのコマ・1cm を超えたコマの数。鞘は体からの離れの最大も。
    worst = {}; over = {}; gap = None
    for r in rows:
        m = r.get('mesh') or {}
        at = r.get('atk') or {}
        for k, v in m.items():
            if k == 'sheath_gap':
                if gap is None or v > gap[0]:
                    gap = (v, r['frame'], r.get('kind'))
                continue
            if v['d'] > 0.01:
                over[k] = over.get(k, 0) + 1
            if k not in worst or v['d'] > worst[k][0]:
                worst[k] = (v['d'], r['frame'], r.get('kind'), at.get('id'), at.get('t'), v.get('at'))
    out = {k: {'depth_m': w[0], 'frame': w[1], 'kind': w[2], 'id': w[3], 't': w[4], 'frames_over_1cm': over.get(k, 0), 'at': w[5]}
           for k, w in sorted(worst.items(), key=lambda kv: -kv[1][0])}
    if gap:
        out['sheath_gap_max'] = {'m': gap[0], 'frame': gap[1], 'kind': gap[2]}
    return out


def _sole(h, t, half=0.05):
    # 靴の足裏を、かかと・つま先の線の左右に半分の幅（仮 5cm）を足した四角にする
    dx, dz = t[0] - h[0], t[2] - h[2]; L = math.hypot(dx, dz) or 1e-9; nx, nz = -dz / L * half, dx / L * half
    return [(h[0] + nx, h[2] + nz), (h[0] - nx, h[2] - nz), (t[0] + nx, t[2] + nz), (t[0] - nx, t[2] - nz)]


def _hull(pts):
    pts = sorted(set(pts))
    if len(pts) <= 2:
        return pts
    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo = []; hi = []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def _margin(c, pts):
    # 支持の範囲（凸包）の内側なら縁までの距離（正）、外なら外への距離（負）。足が1本の時は靴の線分からの距離の負
    h = _hull(pts)
    def segd(p, a, b):
        ax, az = b[0] - a[0], b[1] - a[1]; L2 = ax * ax + az * az or 1e-9
        t = max(0, min(1, ((p[0] - a[0]) * ax + (p[1] - a[1]) * az) / L2))
        return math.hypot(p[0] - a[0] - ax * t, p[1] - a[1] - az * t)
    d = min(segd(c, h[i], h[(i + 1) % len(h)]) for i in range(len(h)))
    if len(h) < 3:
        return -d
    inside = all(((h[(i + 1) % len(h)][0] - h[i][0]) * (c[1] - h[i][1]) - (h[(i + 1) % len(h)][1] - h[i][1]) * (c[0] - h[i][0])) >= 0 for i in range(len(h)))
    return d if inside else -d


for p in sys.argv[1:]:
    print(json.dumps(run(p), ensure_ascii=False))
