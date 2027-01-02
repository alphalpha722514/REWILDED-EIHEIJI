#!/usr/bin/env python3
"""KI-20R の合否（計画：docs/par/ki20r-plan.md）。土台（切）と直した版を同じ入力で流し、条件ごとに数える。土台は2回流し、その差を「揺れ」とする。
使い方：python3 -B tools/par-ki20r/check.py 出力.json 組[,組…] [--mode=B] [--step=別の部品.js] [--n=4] [--again=1＝測った結果を読み直して、判定だけをやり直す]   組：再現 位相 向き 更新 走り方 場所 敵 続き"""
import asyncio, json, math, sys, time
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent)); import lab
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')); MODE = O.get('mode', 'B')
L1 = [[.1, 'L']]; RUN = {'press': L1, 'secs': .8, 'move': 'w', 'at': '開けた所'}; P12 = range(38, 74, 3); HIP = .45
KEYS = {'前': 'w', '右前': 'wd', '右': 'd', '右後ろ': 'sd', '後ろ': 's', '左後ろ': 'sa', '左': 'a', '左前': 'wa'}
G = {}
G['再現'] = {**{f'走り{n}': {**RUN, 'lead': n} for n in range(16, 61)}, **{f'歩き{n}': {**RUN, 'walk': True, 'lead': n} for n in range(16, 41)}, '立ち止まり': {'press': L1, 'secs': .8, 'at': '開けた所'}}
G['位相'] = {f'{k}・{n}': {**RUN, 'move': m, 'lead': n} for k, m in KEYS.items() for n in range(36, 72)}
G['向き'] = {f'{d}°・{n}': {**RUN, 'dir': d, 'lead': n} for d in range(0, 360, 45) for n in P12}
HZ = {20: 1/20, 30: 1/30, 60: 1/60, 120: 1/120, 144: 1/144, 'var': .0195}
G['更新'] = {f'{h}Hz・{i}': {**RUN, 'hz': h, 'lead': round((.64+.6*i/12)/dt)} for h, dt in HZ.items() for i in range(12)}
G['走り方'] = {**{f'曲がりながら・{n}': {**RUN, 'lead': n, 'turn': [n-8, 'wd']} for n in P12}, **{f'止まり際・{n}': {**RUN, 'lead': n, 'stopAt': .05} for n in P12}, **{f'折り返し・{n}': {**RUN, 'lead': n, 'turn': [n-6, 's']} for n in P12}, **{f'歩きから走り・{n}': {**RUN, 'walk': True, 'lead': n, 'runAt': n-14} for n in P12}}
G['場所'] = {**{f'{w}・{n}': {**RUN, 'at': w, 'lead': n} for w in ('坂', '段差', '壁1', '壁2', '壁3') for n in P12}, **{f'門柱・{n}': {'press': L1, 'secs': .8, 'move': 'w', 'lead': n} for n in range(44, 92, 4)}}
# 壁・建物に斜めに当たり、沿って滑りながら走る（独立審査で見つかった、体の向きと進む向きがずれる場合）
G['沿う'] = {**{f'{w}・{d}°・{n}': {**RUN, 'at': w, 'dir': d, 'lead': n} for w in ('壁1', '壁2', '壁3') for d in (-65, -45, -25, 25, 45, 65) for n in range(38, 74, 6)}, **{f'沿いB・{n}': {**RUN, 'press': [[0, 'L']], 'move': 'wa', 'at': [6382.85, 785.38, 4.37], 'lead': n} for n in range(67, 84, 2)}, **{f'沿いC・{n}': {**RUN, 'press': [[0, 'L']], 'move': 'wd', 'at': [6379.53, 784.01, .99], 'lead': n} for n in range(55, 72, 2)}}
# 走って、キーを離してから少し後（独立審査の2回目で見つかった。走りの足の形のまま止まりかけている間）。後ろへ走って離すと、狙いの向きへ体が回りながら止まる
G['離した後'] = {**{f'{d}秒・{n}': {**RUN, 'lead': n, 'stopAt': 0, 'press': [[d, 'L']]} for d in (.05, .1, .15, .2, .25, .3, .4) for n in range(38, 74, 3)}, **{f'{h}Hz・{d}秒・{i}': {**RUN, 'hz': h, 'lead': round((.64+.6*i/6)*h), 'stopAt': 0, 'press': [[d, 'L']]} for h in (20, 30, 120) for d in (.1, .2, .3) for i in range(6)}, **{f'後ろへ・{d}秒・{n}': {**RUN, 'move': 's', 'lead': n, 'stopAt': 0, 'press': [[d, 'L']]} for d in (.05, .15, .25) for n in range(38, 74, 6)}}
# 第一段の前に、強攻撃・回避・被弾がある。立っている所からの物は「直してはいけない」
G['前の技'] = {**{f'立ち・{w}の後・{t}': {'press': [[.1, k], [.1+t, 'L']], 'secs': 2.0, 'at': '開けた所'} for w, k, L in (('強攻撃', 'H', (.5, .62, .74, .86, .98, 1.1)), ('回避', 'D', (.3, .38, .42, .5, .6)), ('被弾', 'X', (.45, .6, .75))) for t in L}, **{f'走り・回避の後・{n}・{t}': {**RUN, 'lead': n, 'press': [[.1, 'D'], [.1+t, 'L']], 'secs': 1.3} for n in range(40, 76, 6) for t in (.3, .42, .6)}, **{f'走り・強攻撃の後・{n}': {**RUN, 'lead': n, 'press': [[.1, 'H'], [.75+n*.004, 'L']], 'secs': 2.0} for n in range(40, 76, 6)}}
# 走りの足に変わった前後の数コマで出す（独立審査の3回目で、被弾の後に走り出した次のコマで見つかった）
G['走り出し'] = {**{f'被弾の後・{h}Hz・{i}': {**RUN, 'hz': h, 'lead': round(.83*h), 'press': [[.1, 'X'], [round(.5+i/60, 4), 'L']], 'secs': 1.5} for h in (30, 60) for i in range(20)}, **{f'走りをやめて被弾し、また走り出す・{n}・{b}コマ': {**RUN, 'move': 'sd', 'hz': 30, 'lead': n, 'stopAt': 0, 'press': [[.0667, 'X'], [.3667, 'W'], [round(.6+b/30, 4), 'L']], 'secs': 1.6} for n in (22, 26) for b in range(4, 12)},
          **{f'止まった所から・{n}コマ': {**RUN, 'lead': n} for n in range(2, 16)}, **{f'止まった所から・30Hz・{n}コマ': {**RUN, 'hz': 30, 'lead': n} for n in range(1, 9)}}
# 走りながら向きを急に変えた、ちょうどその時（1〜4コマ後）に出す（同じ審査で見つかった、残りのある所）
G['振り向き'] = {f'{m}・{k}コマ・{n}': {**RUN, 'lead': n, 'press': [[0, 'L']], 'turn': [n-k, m]} for m in ('s', 'sa') for k in (1, 2, 4) for n in P12}
mk = lambda *f: {'foes': [list(x) for x in f], 'hold': True}
G['敵'] = {**{f'走り寄る・{n}': {**RUN, 'lead': n, **mk(('monkey', 0, round(2.4+.103*(n+6), 2)))} for n in P12}, **{f'体を当てる・{n}': {**RUN, 'lead': n, **mk(('monkey', 0, 2.2))} for n in P12}, **{f'3体・{n}': {**RUN, 'lead': n, **mk(*[('monkey', a, round(2.2+.103*(n+6), 2)) for a in (-9, 0, 9)])} for n in P12}, **{f'届かない敵・{n}': {**RUN, 'lead': n, **mk(('monkey', 0, round(4.5+.103*(n+6), 2)))} for n in P12}}
T = {'早い': 0, 'ふつう': .08, '遅い': .2}
def chain(k, n, d):
    s = {'→D→Z': [[.1, 'L'], [.22+d, 'L'], [.44+d*2, 'L']], '→NH1': [[.1, 'L'], [.22+d, 'H']], '→D→NH2': [[.1, 'L'], [.22+d, 'L'], [.44+d*2, 'H']], '→D→Z→NH0': [[.1, 'L'], [.22+d, 'L'], [.44+d*2, 'L'], [.74+d*3, 'H']], '→回避': [[.1, 'L'], [.25+d, 'D']], '→見切り反撃': [[.1, 'L'], [.45+d, 'C']], '→被弾': [[.1, 'L'], [.2+d, 'X']]}
    if k == '→歩き・走り': return {**RUN, 'lead': n, 'secs': 1.4, 'press': L1}
    return {**RUN, 'lead': n, 'secs': 1.5+d*3+(.4 if 'NH0' in k else 0), 'press': s[k], 'stopAt': .1 if d == .08 else None}
G['続き'] = {**{f'{k}・{t}・{n}': chain(k, n, d) for k in ('→D→Z', '→NH1', '→D→NH2', '→D→Z→NH0', '→回避', '→見切り反撃', '→被弾') for t, d in T.items() for n in range(38, 74, 6)}, **{f'→歩き・走り・{n}': chain('→歩き・走り', n, 0) for n in P12}, **{f'走りから単独NH0・{n}': {**RUN, 'lead': n, 'secs': 1.3, 'press': [[.1, 'H']]} for n in P12}, **{f'連打・{n}': {**RUN, 'lead': n, 'secs': 1.8, 'press': [[.1+.07*i, 'L'] for i in range(14)]} for n in P12}}
for v in G['続き'].values():
    if v.get('stopAt') is None: v.pop('stopAt', None)

BONE = lambda r: r['B']
def dist(a, b):
    m = (0, '', 0)
    for i, (x, y) in enumerate(zip(a, b)):
        for j, p in x['B'].items():
            q = y['B'].get(j)
            if q is None: return (999, j, i)
            d = math.dist(p[:3], q[:3])*100
            if d > m[0]: m = (d, j, i)
    return m
def qd(p, q): return math.degrees(2*math.acos(min(1, abs(sum(u*v for u, v in zip(p[3:7], q[3:7]))))))
hip = lambda r: min(r['B']['hipL'][1], r['B']['hipR'][1])
def measure(R):
    o = {}; i0 = next((i for i, r in enumerate(R) if r['id'] == 'N1'), None)
    if i0 is None: return {'n1': 0}
    i1 = next((i for i in range(i0, len(R)) if R[i]['id'] != 'N1' or R[i]['t'] < (R[i-1]['t'] or 0) and i > i0), len(R)); n1 = R[i0:i1]  # 走りから出した、初めの第一段だけ。連打で第三段の後に出る第一段は「あとの第一段」として土台と比べる（第三段の部品が姿を上書きするので、足の目標との差は測れない）
    later = [r for r in R[i1:] if r['id'] == 'N1']; o['later'] = round(min((hip(r) for r in later), default=9), 3); o['toe'] = round(min(f[7] for r in n1 if r.get('ft') for f in r['ft']), 3)
    k = min(n1, key=hip); o.update(n1=len(n1), hip=round(hip(k), 3), at=k['t'], low=sum(hip(r) < HIP for r in n1), back=round(min(r['B']['pelvis'][2] for r in n1), 3)); rest = [r for r in R if r['id'] and r['id'] != 'N1']
    o['hipNext'] = {i: round(min(hip(r) for r in rest if r['id'] == i), 3) for i in dict.fromkeys(r['id'] for r in rest)}
    F = [r for r in R if r.get('ft')]; o['ik'] = round(max((f[3] for r in n1 for f in r['ft']), default=0)*1000, 2); slip = spd = 0; ank = flip = 0
    for a, b in zip(R[max(0, i0-1):i1], R[max(0, i0-1)+1:i1]):
        if not a.get('ft') or not b.get('ft') or b['id'] != 'N1': continue
        dt = max(1e-4, b['t']-a['t'] if a['id'] == 'N1' else b['f']-a['f'])  # 変動する更新では、画面の時刻と攻撃の時計が1コマずれるので、攻撃の時計で割る
        for i in (0, 1):
            d = math.dist(a['ft'][i][:2], b['ft'][i][:2])
            if a['id'] == 'N1' and a['ft'][i][2] < .0015 and b['ft'][i][2] < .0015: slip = max(slip, d)
            spd = max(spd, math.dist(a['ft'][i][5:8], b['ft'][i][5:8])/dt)  # 描かれたつま先の速さ（上下も入れる）
        for j in ('ftL', 'ftR'): v = qd(a['B'][j], b['B'][j]); ank = max(ank, v); flip += v > 90
    o.update(slip=round(slip*1000, 2), speed=round(spd, 2), ankle=round(ank, 1), flip=flip, vanish=sum(not r['vis'] for r in R), gap=round(max(math.dist(r['ft'][0][:2], r['ft'][1][:2]) for r in n1 if r.get('ft')), 3), air=sum(min(r['ft'][0][2], r['ft'][1][2]) > .03 for r in n1 if r.get('ft')))
    o['fly'] = sum(min(r['ft'][0][2], r['ft'][1][2]) > .012 for r in n1 if r.get('ft') and .116 < r['t'] < .28); o['rev'] = sum(any(abs(f[4]) > 100 and f[2] < .02 for f in r['ft']) for r in n1 if r.get('ft')); o['drop'] = round(max([abs(hip(b)-hip(a)) for a, b in zip(R[max(0, i0-1):i1], R[max(0, i0-1)+1:i1]) if b['id'] == 'N1'], default=0), 3); return o
KEY = ('gt', 'x', 'z', 'fa', 'hp', 'st', 'hs', 't')
def same_game(a, b):
    if len(a['R']) != len(b['R']): return 'コマの数'
    for i, (x, y) in enumerate(zip(a['R'], b['R'])):
        for k in KEY:
            u, v = x[k], y[k]
            if (u is None) != (v is None) or u is not None and abs(u-v) > .0021: return f'{i}コマ目 {k} {u}/{v}'
        for k in ('id', 'n', 'vis', 'dg', 'sg', 'w', 'sla'):
            if x[k] != y[k]: return f'{i}コマ目 {k} {x[k]}/{y[k]}'
        for e, f in zip(x['E'], y['E']):
            if e and f and (abs(e[0]-f[0]) > .0021 or abs(e[1]-f[1]) > .0021 or e[-1] != f[-1]): return f'{i}コマ目 敵'
    return None if [h[:1]+h[1:4] for h in a['H']] == [h[:1]+h[1:4] for h in b['H']] else '命中'
def band(a, b):  # 斬撃の帯が違うコマの数。帯は見える刃から作るので、腰が沈んで刃が遅れると1コマ遅く出る
    return sum(x['slf'] != y['slf'] for x, y in zip(a['R'], b['R']))
def reduce(n, sc, r):
    a, b, c = r['off0'], r['off'], r[MODE]; ki = next((x['ki'] for x in c['R'] if x.get('ki')), None); i = next((i for i, x in enumerate(b['R']) if x['id']), 0); f = b['R'][max(0, i-1)]
    o = {'noise': round(dist(a['R'], b['R'])[0], 3), 'off': measure(b['R']), 'fix': measure(c['R']), 'ki': ki, 'game': same_game(b, c), 'gameNoise': same_game(a, b), 'band': band(b, c), 'bandNoise': band(a, b), 'phase': f.get('ph'), 'move': round(math.hypot(b['R'][i-1]['x']-b['R'][max(0, i-2)]['x'], b['R'][i-1]['z']-b['R'][max(0, i-2)]['z']), 3)}
    d = dist(b['R'], c['R']); o['diff'] = [round(d[0], 3), d[1], c['R'][d[2]]['id'], c['R'][d[2]]['t']]; return o

def verdict(R):
    bad = []; fixed = [n for n, o in R.items() if o['ki']]
    for n, o in R.items():
        a, b = o['off'], o['fix']; on = n in fixed
        if not b.get('n1') and 'NH0' not in n: bad.append((n, '第一段が出ていない')); continue
        if o['game']:  # 1回目の土台は、前の条件の名残（カメラ・敵の置き方）で変わる事があるので、2回目の土台と比べる。揺れがあっても見逃さない
            bad.append((n, '戦いの中身が違う', o['game']))
        if not on and o['diff'][0] > .02: bad.append((n, '直していないのに姿が違う', o['diff'], o['noise']))
        if o['band'] > max(o['bandNoise'], 1 if on else 0): bad.append((n, '斬撃の帯が違うコマ', o['band']))
        if not b.get('n1'): continue
        if on and ('歩き' in n and '走り' not in n.split('｜')[1] or '立ち' in n.split('｜')[1]): bad.append((n, '直してはいけない条件を直した', o['ki']))
        if on and o['ki'].get('L', 0) > .001 and a['hip'] > .54: bad.append((n, '直してはいけない（下がり過ぎていない）条件で、左足を動かした', o['ki'].get('L'), '土台の腰', a['hip']))
        if b['drop'] > a['drop']+.02 and b['drop'] > .2: bad.append((n, '腰が1コマで大きく動く m', b['drop'], '土台', a['drop']))
        if b['speed'] > max(16, a['speed']*1.1): bad.append((n, '足が速すぎる m/s', b['speed'], '土台', a['speed']))
        if b['fly'] > a['fly']: bad.append((n, '着くはずの時に両足が宙', b['fly'], '土台', a['fly']))
        if b['low']: bad.append((n, '沈み', b['hip'], '土台', a['hip']))
        if on and b['hip'] < .495: bad.append((n, '直した後も低い', b['hip']))
        # 後ろへ走って離した時は、体が1コマで大きく回り、もう地面に着いている足が後ろ向きになる（前からある。宙の足ではないので、直す対象の外）。土台より増えない事だけを見る
        about = '後ろへ' in n
        if b['rev'] > (0 if on and not about else a['rev']): bad.append((n, '後ろ向きの足のコマ', b['rev'], '土台', a['rev']))
        if b['slip'] > max(20, a['slip']+1): bad.append((n, '足の滑り mm', b['slip'], '土台', a['slip']))
        if b['later'] < min(a['later'], .5)-.02: bad.append((n, 'あとの第一段の腰が下がった', b['later'], '土台', a['later']))
        if b['ik'] > (6 if on else max(6, a['ik']+1)): bad.append((n, 'IK の残り mm', b['ik'], '土台', a['ik']))
        if b['vanish'] > a['vanish'] or b['ankle'] > (90 if on and o['ki'].get('turn') and not about else max(90, a['ankle']+.5)): bad.append((n, '消える・足首', b['vanish'], b['ankle'], '土台', a['ankle']))
        if b['back'] < a['back']-.01: bad.append((n, '体の取り残しが増えた', b['back'], '土台', a['back']))
        for k, v in b['hipNext'].items():
            if v < a['hipNext'].get(k, 9)-.03 and v < .5: bad.append((n, f'続く {k} の腰が下がった', v, '土台', a['hipNext'].get(k)))
    return fixed, bad

async def main():
    J = {f'{g}｜{k}': v for g in A[1].split(',') for k, v in G[g].items()}; t = time.time(); step = Path(O['step']).read_text(encoding='utf-8') if 'step' in O else lab.STEP
    R, e = (json.loads(Path(A[0]).read_text())['結果'], ['読み直し']) if 'again' in O else await lab.run(J, ['off0', 'off', MODE], par=int(O.get('n', 4)), step=step, reduce=reduce); fixed, bad = verdict(R); 'again' in O or Path(A[0]).write_text(json.dumps({'mode': MODE, '例外': e, '結果': R, '不合格': bad}, ensure_ascii=False))
    for g in A[1].split(','):
        v = {k: o for k, o in R.items() if k.startswith(g+'｜')}; w = [o for o in v.values() if o['off'].get('n1')]; lo = lambda m: sum(o[m]['low'] > 0 for o in w); f = [k for k in v if k in fixed]
        print(f"{g}：{len(v)}条件　沈み 土台 {lo('off')} → 直した版 {lo('fix')}　後ろ向きの足 {sum(o['off']['rev'] > 0 for o in w)} → {sum(o['fix']['rev'] > 0 for o in w)}　腰の最低 {min((o['off']['hip'] for o in w), default=0)} → {min((o['fix']['hip'] for o in w), default=0)}　直した条件 {len(f)}（腰 {sum(bool(v[k]['ki'].get('a')) for k in f)}・足首が1コマで90°超 {sum(o['off']['flip'] > 0 for o in w)}→{sum(o['fix']['flip'] > 0 for o in w)}（最大 {max((o['off']['ankle'] for o in w), default=0)}→{max((o['fix']['ankle'] for o in w), default=0)}°）・足の向き {sum(bool(v[k]['ki'].get('turn')) for k in f)}・左足を寄せた {sum(bool(v[k]['ki']['L']) for k in f)}・右足も手前に {sum(bool(v[k]['ki']['cut']) for k in f)}・帯が1コマ違う {sum(v[k]['band'] for k in f)}）　直していない条件の差の最大 {max((v[k]['diff'][0] for k in v if k not in fixed), default=0)}cm（揺れ {max(o['noise'] for o in v.values())}）　不合格 {sum(b[0].startswith(g+'｜') for b in bad)}")
    print('不合格', len(bad), '例外', e[:2], '秒', round(time.time()-t))
    for b in bad[:int(O.get('show', 14))]: print('  ', *b)
if __name__ == '__main__': asyncio.run(main())
