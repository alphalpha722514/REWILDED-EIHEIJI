#!/usr/bin/env python3
"""CF-1-H の合否（条件と合否：docs/par/cf1h.md §1）。今の版（old）と作り直した版（new）を、同じ入力で流して、条件ごとに数える。
使い方：python3 -B tools/par-cf1h/judge.py 出力.json 組[,組…] [--ki=1＝両方に KI-20R を入れる] [--mesh=1＝食い込みも測る] [--hz=120＝全部をこの更新で] [--n=3] [--show=20]　組：始まり 受付 更新 向き 場所 敵 次"""
import asyncio, json, math, sys, time
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent)); import lab as L
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')); O.setdefault('ki', '0')
OPEN = {'at': '開けた所'}; F1 = {'foes': [['monkey', 0, 1.7]], 'hold': True}
def seq(m, d=(.20, .23, .33), t0=.1, **k):  # d＝第一段・第二段・第三段の、次を押すまでの時間
    a, b, c = d; P = {"NH0": [[t0, "H"]], "NH1": [[t0, "L"], [t0+a, "H"]], "NH2": [[t0, "L"], [t0+a, "L"], [t0+a+b, "H"]], "Z→NH0": [[t0, "L"], [t0+a, "L"], [t0+a+b, "L"], [t0+a+b+c, "H"]]}[m]
    return {'press': P, 'secs': {'NH0': 1.3, 'NH1': 1.5, 'NH2': 1.8, 'Z→NH0': 2.3}[m]+k.pop('more', 0)+(0 if m == 'NH0' else max(0, sum(d)-.76)), **OPEN, **k}
MV = ('NH0', 'NH1', 'NH2', 'Z→NH0'); G = {}
G['始まり'] = {**{f'{m}・構え': seq(m, more=.2) for m in MV}, **{f'{m}・歩き・{n}': seq(m, move='w', walk=True, lead=n) for m in MV for n in (41, 50, 59)}, **{f'{m}・走り・{n}': seq(m, move='w', lead=n) for m in MV for n in (38, 44, 50, 56, 62, 68)}, **{f'{m}・止まり際・{n}': seq(m, move='w', lead=n, stopAt=.05) for m in MV for n in (41, 53, 65)}}
G['受付'] = {f'{m}・{k}': seq(m, d=d) for m in MV for k, d in {'早い': (.05, .05, .05), 'ふつう': (.20, .23, .33), '遅い': (.30, .34, .44), 'とても遅い': (.50, .50, .60), '連打': (.08, .08, .08)}.items()}
HZ = {20: 1/20, 30: 1/30, 60: 1/60, 120: 1/120, 144: 1/144, 'var': .0195}
G['更新'] = {f'{m}・{h}Hz{w}': seq(m, hz=h, lead=round(.8/dt), **x) for m in MV for h, dt in HZ.items() for w, x in (('', {}), ('・走り', {'move': 'w'}))}
G['向き'] = {f'{m}・{d}°': seq(m, dir=d, **F1) for m in MV for d in range(0, 360, 45)}
G['場所'] = {f'{m}・{w}{x[0]}': seq(m, **{**x[1], 'at': w}) for m in MV for w in ('坂', '段差', '壁1', '壁2', '壁3') for x in (('', {}), ('・走り', {'move': 'w', 'lead': 30}))}
near = lambda *f: {'foes': [list(x) for x in f], 'hold': True}
G['敵'] = {f'{m}・{k}': seq(m, **v) for m in MV for k, v in {'前1.7m': F1, '前2.4m': near(('monkey', 0, 2.4)), '密着': near(('monkey', 0, 1.0)), '前3体': near(('monkey', -25, 1.8), ('monkey', 0, 1.9), ('monkey', 25, 1.8)), '囲む4体': near(('monkey', 0, 1.7), ('monkey', 90, 1.7), ('monkey', 180, 1.7), ('monkey', 270, 1.7)), '大きい敵': near(('boar', 0, 2.2)), '届かない': near(('monkey', 0, 5.5))}.items()}
END = {'NH0': .62, 'NH1': .40, 'NH2': .50, 'Z→NH0': .62}; CAN = {'NH0': .48, 'NH1': .26, 'NH2': .36, 'Z→NH0': .48}; AT = {'NH0': .1, 'NH1': .30, 'NH2': .53, 'Z→NH0': .86}
def after(m, w, o):
    s = seq(m, more=.9); t = AT[m]
    if w in ('D', 'X'): s['press'] = s['press']+[[round(t+o, 3), w]]
    elif w == 'L': s['press'] = s['press']+[[round(t+o+.25*i, 3), 'L'] for i in range(2)]
    elif w == 'H': s['press'] = s['press']+[[round(t+o, 3), 'H']]
    elif w in ('走り', '歩き'): s.update(move='w', lead=47, walk=w == '歩き')
    return s
G['次'] = {**{f'{m}→第一段・{o}': after(m, 'L', END[m]+o) for m in MV for o in (-.1, .08, .2)}, **{f'{m}→回避・{o}': after(m, 'D', o) for m in MV for o in (.1, CAN[m]+.02, END[m])}, **{f'{m}→被弾・{o}': after(m, 'X', o) for m in MV for o in (.05, .2, .35, .5)}, **{f'{m}→強・{o}': after(m, 'H', END[m]+o) for m in MV for o in (.05, .25)}, **{f'{m}→{w}のまま': after(m, w, 0) for m in MV for w in ('走り', '歩き')}}
def before(w, hold, tail=1.3, **k): return {'press': [[.1, w], *[[round(.1+t, 3), 'H'] for t in hold]], 'secs': .1+hold[-1]+tail, **OPEN, **k}
# 前の技が強攻撃のつなぎ元でない時：D＝回避、X＝被弾（のけぞり）、C＝見切りの反撃、S＝持ち替え直後の切り替え技。独立審査の指摘：前は、ここを1つも見ていなかった
G['前'] = {**{f'NH0・{n}→{t}': before(w, (t,)) for w, n, T in (('D', '回避', (.15, .3, .45, .7)), ('X', '被弾', (.5, .7, .9)), ('C', '反撃', (.2, .36, .5, .6)), ('S', '切り替え技', (.2, .36, .5, .6))) for t in T},
         **{f'NH0・{n}→走り': before(w, (t,), move='w', lead=47) for w, n, t in (('D', '回避', .3), ('C', '反撃', .4))},
         **{f'{m}・回避の後の連携': {'press': [[.1, 'D'], *[[round(.45+t, 3), x] for t, x in L]], 'secs': 2.4, **OPEN} for m, L in (('NH1', ((0, 'L'), (.25, 'H'))), ('NH2', ((0, 'L'), (.25, 'L'), (.5, 'H'))))}}
G['向き直し'] = {f'{m}・{d}°{w}': seq(m, turn=[t, d], **x) for m, t in (('NH1', .2), ('NH2', .4), ('Z→NH0', .7)) for d in (45, 90, 135, 180, -45, -90, -135) for w, x in (('', {}), ('・敵', F1))}
for g in G.values():
    for v in g.values():
        if v.get('hz') == 60: v.pop('hz')

deg = math.degrees
def qmul(a, b): x, y, z, w = a; X, Y, Z, W = b; return (w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W, w*W-x*X-y*Y-z*Z)
def qinv(a): return (-a[0], -a[1], -a[2], a[3])
def rot(q, v): x = qmul(qmul(q, (*v, 0)), qinv(q)); return x[:3]
def yaw(q): f = rot(q, (0, 0, 1)); return deg(math.atan2(f[0], f[2]))
def ang(a, b): return deg(2*math.acos(min(1, abs(sum(u*v for u, v in zip(a, b))))))
wrap = lambda a: (a+540) % 360-180
JT = ('pelvis', 'chest', 'head', 'elL', 'haL', 'elR', 'haR', 'knL', 'ftL', 'knR', 'ftR', 'grip', 'tip')
LIM = {k: {'胴': 6.5, '右手': 22.5, '左手': 16, '足': 13.6, '刃先': 60}[g] for g, L in {'胴': ('pelvis', 'chest', 'head'), '右手': ('grip', 'haL', 'elL'), '左手': ('haR', 'elR'), '足': ('knL', 'ftL', 'knR', 'ftR'), '刃先': ('tip',)}.items() for k in L}  # 採用済みの技の、始まりの3コマの値から決めた（docs/par/cf1h.md §1 の追記）
def world(r):
    c, s, g = math.cos(r['fa']), math.sin(r['fa']), r.get('gy', 0); return {k: (r['x']+v[0]*c+v[2]*s, v[1]+g, r['z']-v[0]*s+v[2]*c) for k, v in r['B'].items()}
def measure(R, mode):
    """強攻撃ごと（1回の入力に何回出ても、初めの1回）の数"""
    i0 = next((i for i, r in enumerate(R) if r['id'] and r['id'].startswith('NH') and r['id'] != 'NHX'), None)
    if i0 is None: return None
    id_ = R[i0]['id']; i1 = next((i for i in range(i0, len(R)) if R[i]['id'] != id_ or i > i0 and R[i]['t'] < R[i-1]['t']), len(R)); new = mode.startswith('new'); iT = i1
    while new and iT < len(R) and R[iT]['h'] and R[iT]['h']['tail'] and R[iT]['h']['id'] == id_: iT += 1
    W = [world(r) for r in R]; o = {'id': id_, 'frames': i1-i0, 'from': R[i0-1]['id'] if i0 else None}; x0, z0, f0 = R[i0-1]['x'], R[i0-1]['z'], R[i0]['fa']; fs, fc = math.sin(f0), math.cos(f0); fwd = lambda p: (p[0]-x0)*fs+(p[2]-z0)*fc
    g0 = R[i0].get('gy', 0)
    hip = []
    for i in range(max(0, i0-1), iT):
        r = R[i]; w = W[i]; m = tuple((a+b)/2 for a, b in zip(w['hipL'], w['hipR'])); hip.append((r['t'] if r['id'] == id_ else 0 if i < i0 else R[i1-1]['t']+r['f']-R[i1-1]['f'], fwd(m), m[1]-g0, (r['x']-x0)*fs+(r['z']-z0)*fc, r['f']))
    o['off'] = round(max(abs(h[1]-h[3]) for h in hip[1:]), 3); o['off0'] = round(abs(hip[0][1]-hip[0][3]), 3); o['offEnd'] = round(abs(hip[-1][1]-hip[-1][3]), 3); o['hipTop'] = round(max(h[2] for h in hip), 3); o['hipLow'] = round(min(h[2] for h in hip), 3)
    # 腰の上下：1コマだけ落ちる・跳ねる物（60Hz での、速さの1コマの変わり方 cm）
    o['hipKick'] = max([(round(abs((c[2]-b[2])/max(1e-4, c[4]-b[4])-(b[2]-a[2])/max(1e-4, b[4]-a[4]))/60*100, 1), c[0]) for q, (a, b, c) in enumerate(zip(hip, hip[1:], hip[2:])) if min(b[4]-a[4], c[4]-b[4]) > 1e-4 and not any(R[max(0, i0-1)+q+j]['hs'] > 0 for j in range(3))], default=(0, 0))
    # つながり：1つ前の動きの速さから、1コマで跳んだ量（60Hz の時の cm に直す）
    # 命中の停止（時計が進まないコマ）は飛ばして、その前の動きの速さと比べる。独立審査の指摘：前は停止の直後を見ていなかったので、当てた直後の連携を測れていなかった
    mov = [i for i in range(len(R)) if i == 0 or R[i]['f']-R[i-1]['f'] > 1e-4]; pos = {i: q for q, i in enumerate(mov)}
    def jump(a, b):
        best = {}
        for i in range(max(2, a), min(b, len(R))):
            if i not in pos or pos[i] < 2: continue
            h, g = mov[pos[i]-1], mov[pos[i]-2]; d1, d0 = R[i]['f']-R[h]['f'], R[h]['f']-R[g]['f']
            if min(d1, d0) < 1e-4: continue
            # 世界の中での動きと、主人公の位置を引いた動きの、小さい方（主人公の移動そのものは、止まる・出るのが瞬間で、前からの仕様。前は引いた方だけで見ていたので、技の始まりと主人公が止まるコマが重なると、体は続いて動いているのに跳びと数えた）
            for k in JT:
                v = 999
                for r0 in (0, 1):
                    p, q, s = ((W[j][k][0]-R[j]['x']*r0, W[j][k][1], W[j][k][2]-R[j]['z']*r0) for j in (g, h, i)); v = min(v, math.dist(tuple(y+(y-x)*d1/d0 for x, y in zip(p, q)), s)*100*min(1, (1/60)/d1))
                if v/LIM[k] > best.get(k, (0, None, -1))[2]: best[k] = (round(v, 1), R[i]['t'], round(v/LIM[k], 2))
        return best
    o['jumpIn'] = jump(i0, i0+2); o['jumpOut'] = jump(iT, iT+3) if iT < len(R)-3 else None
    # 鉈を持つ手（haL＝体の右手）
    o['hand'] = round(max(min(math.dist(r['B']['grip'][:3], r['B']['haL'][:3]), 9) for r in R[i0:iT]), 3); o['vanish'] = sum(not r['vis'] for r in R[i0:iT]); o['nan'] = sum(any(v is None or v != v for b in r['B'].values() for v in b) for r in R[i0:iT])
    # 首：始まりの 0.1秒は、前の技の首の向きから移る間なので除く
    nk = [(wrap(yaw(r['B']['head'][3:7])-yaw(r['B']['chest'][3:7]))) for r in R[i0:iT]]; o['neck'] = round(max([abs(v) for v, r in zip(nk, R[i0:iT]) if r['id'] is None or r['t'] > .1] or [0]), 1); o['neck0'] = round(abs(nk[0]), 1); o['ankle'] = round(max((ang(R[i]['B'][k][3:7], R[i-1]['B'][k][3:7])*min(1, (1/60)/max(1e-4, R[i]['f']-R[i-1]['f'])) for i in range(i0+1, iT) for k in ('ftL', 'ftR')), default=0), 1)
    if new:
        slip = ik = air = 0; back = 0; low = lift = 0; root = {}; drift = 0  # drift＝着いてから離れるまでに、着いた所から動いた累計の最大（独立審査2回目の指摘：1コマ 20mm だけだと、60Hz では毎秒 1.2m の滑りまで見逃す）
        for i in range(i0, iT):
            r, h = R[i], R[i]['h']
            if not h or not r['ft']: o['noState'] = o.get('noState', 0)+1; continue
            low = max(low, h['low'])
            for j in (0, 1):
                f = r['ft'][j]
                if h['on'][j]: ik = max(ik, f[3]); lift = max(lift, r['so'][j] if r.get('so') else f[2]); back += abs(wrap(f[4]-yaw(r['B']['pelvis'][3:7]))) > 95
                else: air = max(air, f[3])
                if h['on'][j]:
                    if j not in root or root[j][0] != h['k'][j]: root[j] = (h['k'][j], f[5:7])
                    drift = max(drift, math.dist(f[5:7], root[j][1]))
                else: root.pop(j, None)
                p = R[i-1]
                if i > i0 and p['h'] and p['ft'] and h['on'][j] and p['h']['on'][j] and p['h']['k'][j] == h['k'][j]: slip = max(slip, math.dist(f[5:7], p['ft'][j][5:7]))
        # 着く直前（着く1コマ前、高さ 2cm 以内）の足の横の速さ（技の 0.15秒より後。それより前は、始まりの踏み替え）。着いていない扱いの足が、地面すれすれを滑り込むのを数える（独立審査の指摘）
        slam = [(0, None)]
        for i in range(i0+1, iT-1):
            p, q = R[i-1], R[i]
            if not (p['ft'] and q['ft'] and p['h'] and q['h']) or (q['t'] if q['id'] == id_ else 9) < .15 or q['f']-p['f'] < 1e-4 or q['f']-p['f'] > .0185: continue  # 1コマが粗い更新（20・30Hz）では、着く直前の速さにならないので数えない
            for j in (0, 1):
                if not q['h']['on'][j] and q['ft'][j][2] <= .02 and R[i+1]['h'] and R[i+1]['h']['on'][j]: slam.append((round(math.dist(p['ft'][j][5:7], q['ft'][j][5:7])/(q['f']-p['f']), 1), q['t']))
        o['slam'] = max(slam, key=lambda x: x[0])
        o.update(drift=round(drift*1000, 1), slip=round(slip*1000, 1), ik=round(ik*1000, 1), ikAir=round(air*1000, 1), back=back, lift=round(lift*1000, 1), low=round(low*100, 1))
    # 今の版は、始まりの瞬間（0秒）が前の技の最後の姿そのままなので数えない。作り直しは、0秒からもう自分の姿勢を描くので数える
    so = [(min(r['so'][:2]), min(r['so'][2:]), r['t']) for r in R[i0:iT] if r.get('so') and not (not new and r['id'] == id_ and r['t'] < .001)]; o['sole'] = min(((a, t) for a, _, t in so), default=(0, 0), key=lambda q: q[0]); o['shin'] = min(((b, t) for _, b, t in so), default=(0, 0), key=lambda q: q[0])
    az = [deg(math.atan2(w['tip'][0]-w['grip'][0], w['tip'][2]-w['grip'][2])-f0) for w in W[i0:iT]]; tip = [(R[i]['t'] if R[i]['id'] == id_ else 9, math.dist(tuple(a-b for a, b in zip(W[i]['tip'], (R[i]['x'], 0, R[i]['z']))), tuple(a-b for a, b in zip(W[i-1]['tip'], (R[i-1]['x'], 0, R[i-1]['z']))))/max(1e-4, R[i]['f']-R[i-1]['f'])) for i in range(i0+1, i1) if R[i]['t'] > .1 and not R[i]['hs'] > 0 and not R[i-1]['hs'] > 0]
    o['tipTop'] = [round(x, 3) for x in max(tip, key=lambda q: q[1])] if tip else None
    if new and len(hip) > 6:
        v = [((b[0]+a[0])/2, (b[1]-a[1])/(b[4]-a[4]), (b[2]-a[2])/(b[4]-a[4]), i) for i, (a, b) in enumerate(zip(hip, hip[1:])) if b[4]-a[4] > 1e-4 and not R[max(0, i0-1)+i+1]['hs'] > 0]
        if id_ == 'NH0':
            g = hip[-1][2] if iT-i0 > 30 else .78; up = next((h[0] for h in hip if h[2] > .785 and h[0] > .1), None); go = next((q[0] for q in v if q[1] > 1 and q[0] > .09), None); o['up'] = up; o['fwd'] = go and round(go, 3); fl = [i for i in range(i0, i1) if R[i]['h'] and not any(R[i]['h']['on']) and R[i]['t'] > .15]  # 走りから出した時は、始まりの 0.05秒ほど、走りで宙にあった足がまだ着いていない。跳躍の間だけを見る
            if fl: q = [x[1] for x in v if R[fl[0]]['t']+.008 < x[0] < R[fl[-1]]['t']-.004]; o['air'] = [R[fl[0]]['t'], R[fl[-1]]['t']]; o['airV'] = [round(min(q), 2), round(max(q), 2)] if q else None
            ys = []; [ys.append(h[2]) for h in hip if not ys or abs(h[2]-ys[-1]) > .002]; o['peaks'] = sum(1 for a, b, c in zip(ys, ys[1:], ys[2:]) if b > a and b > c and b > .9)
            t = o['tipTop'] and o['tipTop'][0]; o['fall'] = t and round(min(v, key=lambda q: abs(q[0]-t))[2], 2)
            la = next((h for h in hip if o.get('air') and h[0] > o['air'][1]), None); o['sink'] = la and round(la[2]-min(h[2] for h in hip if h[0] >= la[0]), 3)
        if id_ == 'NH1':
            f = [fwd((R[i]['ft'][0][5], 0, R[i]['ft'][0][6])) for i in range(i0, iT) if R[i]['ft']]; o['step'] = round(max(f)-min(f[:f.index(max(f))+1]), 2); s = [q[1] for q in v if q[0] < .5]; k = s.index(max(s)); o['vTop'] = [round(v[k][0], 3), round(s[k], 1)]; o['bump'] = round(max([b-min(s[k:i+1]) for i, b in enumerate(s) if i > k], default=0), 2)
        if id_ == 'NH2':
            def turn(k):
                y = [yaw(r['B'][k][3:7]) if k != 'nata' else a for r, a in zip(R[i0:iT], az)]; u = [y[0]]
                for b in y[1:]: u.append(u[-1]+wrap(b-u[-1]))
                return u
            # 鉈は、溜めた所（0.13秒。体の右後ろ）を −360〜0° にそろえてから数える
            tt = [r['t'] if r['id'] == id_ else 9 for r in R[i0:iT]]; half = {}
            for k in ('pelvis', 'chest', 'nata'):
                u = turn(k); m0 = u[min(range(len(tt)), key=lambda q: abs(tt[q]-.13))] if k == 'nata' else 0; u = [x-360*math.ceil(m0/360) for x in u] if k == 'nata' else u; base = 180; q = next((i for i in range(1, len(u)) if u[i] >= base > u[i-1]), None); half[k] = None if q is None else round(tt[q-1]+(tt[q]-tt[q-1])*(base-u[q-1])/(u[q]-u[q-1]), 4)
                if k == 'pelvis': o['turn'] = round(u[-1]-min(u)); one = best = 0; last = None
                if k == 'pelvis':
                    for i in range(1, len(u)):
                        on = tuple(R[i0+i]['h']['on']) if R[i0+i]['h'] else None; only = on in ((True, False), (False, True)); best = best+(u[i]-u[i-1]) if only and on == last else 0; last = on; one = max(one, best)
                    o['oneFoot'] = round(one); o['float'] = sum(1 for r in R[i0:iT] if r['h'] and not any(r['h']['on']) and (r['id'] is None or r['t'] > .07))  # 走りから続けた時に、始まりで宙にあった足が着くまでの 0.07秒は除く
                    o['support'] = len({tuple(r['h']['on']) for r in R[i0:iT] if r['h']})
            o['half'] = half
    if R[i0].get('mc') is not None:
        w = {}
        for r in R[i0:iT]:
            if not new and r['id'] == id_ and r['t'] < .001: continue  # 今の版の0秒は、前の技の最後の姿そのまま（全部の骨が同じ）
            for k, d in (r['mc'] or {}).items():
                if d > w.get(k, (0,))[0]: w[k] = (round(d, 4), r['t'])
        o['mesh'] = {k: v for k, v in w.items() if v[0] > .012+1e-6}
    return o
# 鉈を左手から右手へ持ち替えて始まる時（回避・反撃・切り替え技の直後）の、始まりの跳びの上限：同じ前の技の直後の、採用済みの第一段（同じ測り方。この比の最大）
REF = {'回避': {'pelvis': 1.33, 'chest': 1.72, 'head': 3.99, 'elL': 3.01, 'haL': 4.59, 'elR': 3.74, 'haR': 5.7, 'knL': 2.82, 'ftL': 2.14, 'knR': 2.1, 'ftR': 1.95, 'grip': 4.3, 'tip': 3.63},
       '反撃': {'pelvis': 7.06, 'chest': 8.3, 'head': 11.02, 'elL': 3.71, 'haL': 4.51, 'elR': 6.37, 'haR': 6.77, 'knL': 3.73, 'ftL': 4.55, 'knR': 2.83, 'ftR': 3.16, 'grip': 5.43, 'tip': 3.02},
       '切り替え技': {'pelvis': 4.56, 'chest': 5.72, 'head': 7.18, 'elL': 1.94, 'haL': 1.96, 'elR': 3.84, 'haR': 3.51, 'knL': 1.95, 'ftL': 2.06, 'knR': 1.88, 'ftR': 2.97, 'grip': 5.18, 'tip': 3.72}}
for _r in REF.values(): _r.update({k: max(x[k] for x in REF.values()) for k in ('elL', 'haL', 'grip', 'tip')})  # 鉈と、鉈を取る右腕は、持ち替えという同じ出来事なので、3つの入口の最大
# 連携で出す時の、始まりの跳びの上限：採用済みの連携（第一段→第二段 D、第二段→第三段 Z。早い・ふつう・遅い・とても遅い、敵の有無の8通り）を、同じ測り方で測った部位ごとの最大の比
CHAIN = {'chest': 2.76, 'head': 2.95, 'elL': 1.93, 'haL': 1.62, 'elR': 1.76, 'haR': 1.85, 'knR': 1.02, 'grip': 1.79, 'tip': 2.5}
BODY = {'monkey': (.1, 1.1, .42), 'boar': (.2, 1.2, .6)}
def hits(r, sc):
    """ゲームの命中の時刻と、見える刃が、その敵が当たる直前に居た所に届いている時刻の差（命中の時刻に一番近いコマ）。敵は命中した瞬間に弾かれて動くので、直前の場所で比べる。届く＝ゲームの決まりと同じ（体の半径＋刃の太さ 0.32m、高さの余裕 0.45m）"""
    out = []
    for t, id_, at, pid, dmg in r['H']:
        if not id_ or not id_.startswith('NH') or pid < 0: continue
        R = [x for x in r['R'] if x['id'] == id_ and abs(x['gt']-t) < 1]; f = sc['foes'][pid]; lo, hi, rad = BODY.get(f[0], BODY['monkey']); pre = [x for x in R if x['t'] < at-1e-6 and x['E'][pid]]
        if not pre: continue
        ex, ez = pre[-1]['E'][pid][0]+r['base'][0], pre[-1]['E'][pid][1]+r['base'][1]; best = None; x = pre[-1]; az = wrap(deg(math.atan2(ex-x['x'], ez-x['z'])-x['fa']))
        for x in R:
            w = world(x); a, b = w['grip'], w['tip']; dx, dz = b[0]-a[0], b[2]-a[2]; u = max(0, min(1, ((ex-a[0])*dx+(ez-a[2])*dz)/max(1e-9, dx*dx+dz*dz))); d = math.hypot(a[0]+dx*u-ex, a[2]+dz*u-ez); y = a[1]+(b[1]-a[1])*u-x.get('gy', 0)
            if d < rad+.32 and lo-.45 < y < hi+.45 and x['t'] >= {'NH0': .36, 'NH1': .16, 'NH2': .18}[id_]-.06 and (best is None or abs(x['t']-at) < abs(best-at)): best = x['t']
        out.append([pid, round(az), at, best, None if best is None else round(best-at, 3)])
    return out
KEY = ('gt', 'x', 'z', 'fa', 'hp', 'st', 'hs', 't')
def same(a, b):
    if len(a['R']) != len(b['R']): return 'コマの数'
    for i, (x, y) in enumerate(zip(a['R'], b['R'])):
        for k in KEY:
            u, v = x[k], y[k]
            if (u is None) != (v is None) or u is not None and abs(u-v) > .0006: return f'{i}コマ目 {k} {u}/{v}'
        for k in ('id', 'n', 'dg', 'sg', 'w'):
            if x[k] != y[k]: return f'{i}コマ目 {k} {x[k]}/{y[k]}'
        for e, f in zip(x['E'], y['E']):
            if e and f and (abs(e[0]-f[0]) > .0006 or abs(e[1]-f[1]) > .0006 or e[-1] != f[-1]): return f'{i}コマ目 敵'
    if a['H'] != b['H']: return '命中'
    s = lambda r: [x for x in r['N'] if x[0] == '音']
    return None if s(a) == s(b) else '音 '+str(next(((x, y) for x, y in zip(s(a)+[0], s(b)+[0]) if x != y), (len(s(a)), len(s(b)))))
def reduce(n, sc, r):
    (mo, a0), (ma, a), (mb, b) = list(r.items()); o = {'old': measure(a['R'], ma), 'new': measure(b['R'], mb), 'game': same(a, b), 'gameNoise': same(a0, a)}
    for x in (a, b): x['base'] = [x['R'][0]['x'], x['R'][0]['z']] if 0 else sc['at'][:2] if not sc.get('move') else None
    o['hit'] = hits(b, sc) if sc.get('foes') and b['base'] else None; o['hitOld'] = hits(a, sc) if sc.get('foes') and a['base'] else None; return o
# 技の始まり 0.1秒までの、前の技から引き継いだ食い込み：採用済みの第一段・第二段を、単独で測った時の最大（m。tools/par-ki20r/mesh.py の「立ち止まりの第一段」と、同じ測り方の第二段）
CARRY = {'loL_torso': .06, 'upL_torso': .06, 'upR_torso': .024, 'weapon_torso': .048, 'blade_arms': .024}
def verdict(R):
    bad = []
    for n, o in R.items():
        b, a = o['new'], o['old']; put = lambda *x: bad.append((n, *x))
        if o['game']: put('A 戦いの中身が違う', o['game'])
        if not b: put('強攻撃が出ていない') if a else None; continue
        if b['vanish'] or b['nan'] or b.get('noState'): put('J 消える・例外', b['vanish'], b['nan'], b.get('noState'))
        if b['slip'] > 20 or b['drift'] > 20: put('B 足の滑り mm（1コマ・着いてからの累計）', b['slip'], b['drift'])
        if b['lift'] > 20: put('B 着いているはずの足が浮いている mm', b['lift'])
        if b['sole'][0] < min(-.02, a['sole'][0] if a else 0) or b['shin'][0] < min(-.005, a['shin'][0] if a else 0): put('L 足・すねが地面に埋まる m', b['sole'], b['shin'], '今の版', a and (a['sole'], a['shin']))
        if b['slam'][0] > 7: put('B 着く直前の足の滑り込み m/秒', b['slam'])
        if b['ik'] > 6: put('C 着いている足の IK mm', b['ik'])
        if b['ikAir'] > 30: put('C 宙の足の IK mm', b['ikAir'])
        run = '走り' in n or '止まり際' in n; lim = 2 if run else 1; ref = next((REF[w] for w in REF if w+'→' in n and n.startswith('前｜')), CHAIN if b['id'] != 'NH0' or 'Z→' in n else {})  # 走りから出す・走りへ移る時は、採用済みの第一段の値（出す時 4.3倍、移る時 1.76倍）（出す時より小さく、移る時と同じくらいの）2倍
        def over(J, K, lim, k2):  # 部位ごとに、上限と、今の版の同じ部位の値で比べる（独立審査の指摘：前は、部位をまたいだ一番大きい比どうしを比べていた）
            return [(k, *v, '今の版', (K or {}).get(k)) for k, v in (J or {}).items() if v[2] > max(lim, (K or {}).get(k, (0, 0, 0))[2]*k2)]
        if n.startswith('向き直し'): lim = 2  # 向きを変えて出す時：採用済みの連携は、同じ条件・同じ測り方で、比の最大が 1.4〜14.9（14条件中13条件が 3 以上）
        x = [q for q in over(b['jumpIn'], a and a['jumpIn'], lim, 1.1) if q[3] > ref.get(q[0], 0)]
        if x: put('E 始まりの跳び cm', *x)
        x = over(b['jumpOut'], a and a['jumpOut'], max(lim, 1.3 if '→第一段' in n or '→強' in n else 1), 1 if '→第一段' in n or '→強' in n else 0)
        # 回避・被弾は、押された・当たった瞬間に、その技の側の姿勢に1コマで変わる（前からの仕様）。行き先の姿勢が決まっているので、どの部位が離れているかは技ごとに違う。部位をまたいだ一番大きい比が、採用済みの第一段・D・Z からの最大（回避 10.17・被弾 3.02）か、今の版の最大の 1.1倍以下なら良い
        cap = 10.17 if '→回避' in n else 3.02 if '→被弾' in n else 0
        if cap: cap = max(cap, 1.1*max([v[2] for v in (a and a['jumpOut'] or {}).values()] or [0])); x = [q for q in x if q[3] > cap]  # 今の版の方が大きい時は、その 1.1倍まで
        if x: put('E 終わりの跳び cm', *x)
        if b['hipKick'][0] > 7: put('E 腰が1コマで落ちる・跳ねる cm', *b['hipKick'], '腰を下げた最大', b['low'], '今の版', a and a['hipKick'])
        if b['hand'] > .2: put('F 鉈が右手から離れた m', b['hand'])
        if b['neck'] > 60.5: put('G 首', b['neck'])
        if b['ankle'] > 90: put('G 足首', b['ankle'])
        if b['back']: put('G 後ろ向きに着いた足', b['back'])
        whole = b['frames'] > 3 and not any(w in n for w in ('回避', '被弾', '→第一段・-'))
        if b['off'] > max(.37, b['off0']+.03): put('I 骨盤と主人公の位置の差 m', b['off'])
        if whole and b['offEnd'] > .03 and '走り' not in n and '歩き' not in n: put('I 終わりの差 m', b['offEnd'])
        for h in o['hit'] or []:
            if abs(h[1]) < 30 and (h[4] is None or abs(h[4]) > .0401): put('H 刃と当たりの時刻の差 秒', h)
        # 横の敵（±30°より外）：NH1 の見える刃は左から右、ゲームの当たりは右から左なので、正面から離れるほど時刻がずれる。今の版で刃が届いていた敵に届かない・0.06秒より大きくずれて今の版より悪い、を数える
        was = {h[0]: h for h in o.get('hitOld') or []}
        for h in o['hit'] or []:
            w = was.get(h[0])
            if abs(h[1]) >= 30 and w and w[4] is not None and (h[4] is None or abs(h[4]) > max(.0601, abs(w[4])+.0101)): put('H 横の敵の刃と当たりの時刻の差 秒', h, '今の版', w)
        slow = '20Hz' in n or '30Hz' in n or 'var' in n
        if whole and b['id'] == 'NH0' and not slow and '壁' not in n:
            if not b.get('up') or not b.get('fwd') or abs(b['up']-b['fwd']) > .05: put('NH0 上がり始めと進み始め', b.get('up'), b.get('fwd'))
            if b.get('airV') and '密着' not in n and b['airV'][0] < .6*b['airV'][1]: put('NH0 空中の前への速さ', b['airV'])
            if b.get('peaks') != 1: put('NH0 頂点の数', b.get('peaks'))
            if b.get('fall') is None or b['fall'] > -1: put('NH0 落ちながら振っていない', b.get('fall'))
            if not b.get('sink') or b['sink'] < .1: put('NH0 着地の沈み', b.get('sink'))
        if whole and b['id'] == 'NH1' and not slow:
            if '壁' not in n and '密着' not in n and b['step'] < (.8 if '向き直し' in n else .9): put('NH1 踏み出し m', b['step'])
            if b['bump'] > 1.0 and '壁' not in n and '密着' not in n and not o['hit']: put('NH1 減速の後にまた加速', b['bump'])
            if not .15 <= b['tipTop'][0] <= .27: put('NH1 刃が速い時刻', b['tipTop'])
        if whole and b['id'] == 'NH2' and not slow:
            h = b['half']
            more = max(0, int(n.split('・')[1][:-1])) if n.startswith('向き直し') else 0  # 左へ向き直して出した分は、1回転に足す（体は前の向きから回り始める）
            if b['turn'] > 400+more or b['turn'] < 330: put('NH2 回った角度', b['turn'])
            if None in h.values() or not h['pelvis'] < h['chest'] < h['nata']: put('NH2 回る順', h)
            if b['oneFoot'] >= 360: put('NH2 片足で回り切った', b['oneFoot'])
            if b['support'] < 3: put('NH2 支える足の切り替え', b['support'])
        if b['id'] == 'NH2' and b.get('float'): put('NH2 両足が宙', b['float'])
        for k, v in (b.get('mesh') or {}).items():
            w = (a or {}).get('mesh', {}).get(k, (0, 0))
            if v[0] > max(.012, w[0], CARRY.get(k, 0) if v[1] is not None and v[1] < .1 else 0)+1e-6: put('D 食い込み', k, v, '今の版', w)
    return bad
async def main():
    J = {f'{g}｜{k}': v for g in A[1].split(',') for k, v in G[g].items()}; t = time.time(); ki = '+' if O['ki'] == '1' else ''
    if 'only' in O: J = {k: v for k, v in J.items() if any(w in k for w in O['only'].split(','))}
    if 'every' in O: J = {k: v for i, (k, v) in enumerate(J.items()) if i % int(O['every']) == int(O.get('from', 0))}
    if 'hz' in O:
        for v in J.values(): h = int(O['hz']); v['lead'] = round(v.get('lead', 40)*h/v.get('hz', 60)); v['hz'] = h
    R, e = await L.run(J, ['old0'+ki, 'old'+ki, 'new'+ki], par=int(O.get('n', 3)), js=L.parts(mesh='mesh' in O), reduce=reduce); bad = verdict(R); Path(A[0]).write_text(json.dumps({'ki': O['ki'], '例外': e, '結果': R, '不合格': bad}, ensure_ascii=False))
    for g in A[1].split(','): v = [k for k in R if k.startswith(g+'｜')]; print(g, len(v), '条件　不合格の条件', len({b[0] for b in bad if b[0] in v}))
    print('不合格', len(bad), '例外', e[:3], '秒', round(time.time()-t)); kinds = {}
    for b in bad: kinds.setdefault(b[1], []).append(b)
    for k, v in kinds.items(): print(' ', k, len(v)); [print('     ', x[0], *x[2:]) for x in v[:int(O.get('show', 5))]]
if __name__ == '__main__': asyncio.run(main())
