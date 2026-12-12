#!/usr/bin/env python3
"""見た目と命中の一致を3つに分けて測る（2026-12-12、PA-R E。QA 専用）。
使い方：python3 tools/par97/hitfit98.py <studio97 の出力フォルダ（ref-stand）> [ラベル]
1 空間：命中の区間（攻撃の時計 a0〜a1）の各コマで、見える刃（根元〜先の線分）と判定の刃（根元〜先）の距離（先どうし・線分どうしの最短）。
2 時間：ダメージが出たコマ（ヒットストップが始まったコマ）と、見える刃が敵に最初に「触れた」コマ（敵の中心から見える刃の線分までの水平距離が 敵の半径＋刃の厚み 以下で、
  高さが敵の高さの範囲の中）を、入力からの経過（1/60秒のコマ）と攻撃の時計の両方で。
3 納得感（数の目安）：ダメージのコマで、見える刃の線分と敵の中心の水平距離・高さ。人が見た納得感は独立審査と総監督の実機で決める（ここでは決めない）。
敵の半径と高さは近似（サル：半径 0.35m・高さ 0〜1.0m）。敵の位置は攻撃の前（最初のコマ）の位置を使う（命中のコマで敵が後ろへ押されるため）。
"""
import json, math, sys
from pathlib import Path
ser = json.loads((Path(sys.argv[1]) / 'series.json').read_text())
lab = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]
R, H0, H1, THICK = .35, 0.0, 1.0, .05

def seg_dist(p, a, b):  # 点と線分（水平）
    ax, az, bx, bz, px, pz = a[0], a[2], b[0], b[2], p[0], p[2]
    dx, dz = bx - ax, bz - az; L = dx * dx + dz * dz
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (pz - az) * dz) / L))
    cx, cz = ax + t * dx, az + t * dz; y = a[1] + t * (b[1] - a[1])
    return math.hypot(px - cx, pz - cz), y

def seg_seg(a0, a1, b0, b1, n=20):
    best = 9
    for i in range(n + 1):
        p = [a0[j] + (a1[j] - a0[j]) * i / n for j in range(3)]
        for k in range(n + 1):
            q = [b0[j] + (b1[j] - b0[j]) * k / n for j in range(3)]
            best = min(best, math.dist(p, q))
    return best

win = [m for m in ser if m.get('atk') and .11 - 1e-6 <= m['atk']['t'] <= .20 + 1e-6 and m.get('bladeTip') and m.get('hitTip')]
seen = set(); rows = []
for m in win:
    k = (m['atk']['t'], m['hitstop'] > 0)
    tip = math.dist(m['bladeTip'], m['hitTip']); seg = seg_seg(m['bladeRoot'], m['bladeTip'], m['hitRoot'], m['hitTip'])
    rows.append((m['tau'], m['atk']['t'], round(tip, 3), round(seg, 3), m['hitstop'] > 0))
dmg = next((i for i, m in enumerate(ser) if m.get('hitstop', 0) > 0), None)
touch = None
for i, m in enumerate(ser):
    if not m.get('bladeTip') or not m.get('foe'): continue
    d, y = seg_dist(ser[0]['foe'], m['bladeRoot'], m['bladeTip'])
    if d <= R + THICK and H0 <= y <= H1 + .3:
        touch = i; break
out = {'label': lab, 'window': [{'elapsed': r[0], 'atkT': r[1], 'tipGap': r[2], 'segGap': r[3], 'hitstop': r[4]} for r in rows],
       'tipGapMean': round(sum(r[2] for r in rows) / max(1, len(rows)), 3), 'tipGapMax': max((r[2] for r in rows), default=None),
       'segGapMean': round(sum(r[3] for r in rows) / max(1, len(rows)), 3), 'segGapMax': max((r[3] for r in rows), default=None),
       'damageFrame': dmg, 'damageElapsed': ser[dmg]['tau'] if dmg is not None else None, 'damageAtkT': ser[dmg]['atk']['t'] if dmg is not None and ser[dmg].get('atk') else None,
       'visualTouchFrame': touch, 'visualTouchElapsed': ser[touch]['tau'] if touch is not None else None, 'visualTouchAtkT': ser[touch]['atk']['t'] if touch is not None and ser[touch].get('atk') else None}
if dmg is not None and ser[dmg].get('bladeTip'):
    d, y = seg_dist(ser[0]['foe'], ser[dmg]['bladeRoot'], ser[dmg]['bladeTip'])
    out['atDamage'] = {'bladeToFoeCenter': round(d, 3), 'bladeHeight': round(y, 3)}
print(json.dumps(out, ensure_ascii=False))
