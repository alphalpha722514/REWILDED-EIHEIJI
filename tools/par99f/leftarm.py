#!/usr/bin/env python3
"""空いた手（体の左＝コードの armR・foreR・handR）の監査（2026-12-12、E-Final）。
使い方：python3 tools/par99f/leftarm.py series.json [series2.json …]
studio97.py の series.json（metrics97.js：P の向きの局所座標 x 体の左・y 上・z 前）から、時刻ごとに
- 左手首の位置（胸から・骨盤から）・速さ・肘の曲げ・上腕の向き（前へ／横へ／下へ）
- 胸の左への回り（yawChest）と左手首の動きの山の時刻の差（重なり・遅れ）
- 背後から見た外形：左手首が胴の外へ出る量（画面の横＝x）
- 表示の面の貫通（mesh の upR_torso・loR_torso・armR_head：コードの R＝体の左）
を出す。指の骨は無い（手首から先は1つの塊）ので、指の演技は測らない。
"""
import json, math, sys

def sub(a, b): return [a[i]-b[i] for i in range(3)]
def nrm(a): return math.sqrt(sum(x*x for x in a))
def ang(a, b):
    c = sum(a[i]*b[i] for i in range(3))/max(1e-9, nrm(a)*nrm(b)); return math.degrees(math.acos(max(-1, min(1, c))))

def audit(path):
    S = [r for r in json.load(open(path)) if r.get('atk') or True]
    rows = []
    prev = None
    for r in S:
        t = (r.get('atk') or {}).get('t'); tau = r.get('tau')
        sh, el, wr = r['armR'], r['foreR'], r['handR']
        ch, pel = r['chest'], r['pelvis']
        elbow = 180-ang(sub(sh, el), sub(wr, el))  # 0＝まっすぐ
        up = sub(el, sh); fwd = math.degrees(math.atan2(up[2], -up[1])); side = math.degrees(math.atan2(up[0], -up[1]))
        rc = sub(wr, sh); rp = sub(wr, pel)  # 2026-12-12：胸の骨の原点は腰の高さなので、肩からの位置に変えた
        v = None if prev is None else nrm(sub(wr, prev['handR']))/max(1e-6, (tau - prev['tau']) if (tau is not None and prev.get('tau') is not None) else 1/60)
        m = r.get('mesh') or {}
        rows.append(dict(tau=tau, t=t, yawChest=r.get('yawChest'), yawBody=r.get('yawBody'), wrC=rc, wrP=rp, wrist=wr, elbow=elbow, upFwd=fwd, upSide=side, v=v,
                         pen=max((m.get('upR_torso') or {}).get('d', 0) or 0, (m.get('loR_torso') or {}).get('d', 0) or 0), penHead=(m.get('armR_head') or {}).get('d', 0) or 0,
                         out=wr[0]-max(r['armR'][0], r['armL'][0]) if wr[0] > 0 else min(r['armR'][0], r['armL'][0])-wr[0]))
        prev = r
    return rows

def report(path):
    R = audit(path)
    print('#', path)
    print(' tau    t    胸yaw  腰yaw | 手首(左肩から x左 y上 z前)  | 肘° 上腕前° 上腕横° | 速さm/s | 貫通cm 頭cm')
    for r in R:
        if r['tau'] is None: continue
        print(f"{r['tau']:5.3f} {('%.3f'%r['t']) if r['t'] is not None else '  -  '} {r['yawChest'] or 0:6.1f} {r['yawBody'] or 0:6.1f} | {r['wrC'][0]:+.2f} {r['wrC'][1]:+.2f} {r['wrC'][2]:+.2f} | {r['elbow']:5.1f} {r['upFwd']:6.1f} {r['upSide']:6.1f} | {(r['v'] or 0):5.2f} | {100*r['pen']:4.1f} {100*r['penHead']:4.1f}")
    A = [r for r in R if r['t'] is not None]
    if A:
        rng = lambda k, i=None: (min((x[k][i] if i is not None else x[k]) for x in A), max((x[k][i] if i is not None else x[k]) for x in A))
        vmax = max(A, key=lambda x: x['v'] or 0); cy = max(A, key=lambda x: abs(x['yawChest'] or 0))
        print('攻撃中：手首x', rng('wrC', 0), 'y', rng('wrC', 1), 'z', rng('wrC', 2), '肘', rng('elbow'), '上腕前', rng('upFwd'), '上腕横', rng('upSide'))
        print(f"手首の速さの山 {vmax['v']:.2f}m/s @t={vmax['t']:.3f}／胸の回りの山 {cy['yawChest']:.1f}° @t={cy['t']:.3f}／貫通の最大 {100*max(x['pen'] for x in A):.1f}cm・頭 {100*max(x['penHead'] for x in A):.1f}cm")
    return R

if __name__ == '__main__':
    out = {}
    for p in sys.argv[1:]:
        out[p] = report(p)
