#!/usr/bin/env python3
"""CF-1-F：強攻撃の復元の合否。配った版の HTML そのものを同じ入力・同じ時計で並べて動かし、描いた瞬間の全部の骨・鉈・主人公・敵を、全コマ照らす。
正しい基準（保存した数ではなく、配った HTML そのもの。sha256 を確かめる）
  強攻撃の3つの技（NH0・NH1・NH2）＝ AR-7 の試遊版（第87〜92回の改良版が出ていた最後の版）
  それ以外の全部（第一段・第二段 D・第三段 Z・歩き・走り・構え・回避・反撃）と、戦いの中身（位置・体力・スタミナ・命中・時計）＝ CF-1 の試遊版
使い方：python3 -B tools/par-cf1f/judge.py 調べる.html 出力.json --group=組 [--n=3]　組は GROUPS"""
import asyncio, hashlib, importlib.util, json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')); sys.path.insert(0, str(ROOT/'tools/par101')); from gamepage import ARGS, ev
sys.argv = ['x', 'x', 'x']; sp = importlib.util.spec_from_file_location('lab', ROOT/'tools/par-cf1/lab.py'); lab = importlib.util.module_from_spec(sp); sp.loader.exec_module(lab); POSE = (HERE/'pose.js').read_text(encoding='utf-8')
REF = {'AR-7': ('previews/par-n3-ar7/index.html', None), 'CF-1': ('previews/par-cf1/index.html', '98de6c5b7415f7dcd1bd')}
SEQ = {'単発': [[0, 'H']], '一段→強': [[0, 'L'], [.12, 'H']], '二段→強': [[0, 'L'], [.12, 'L'], [.32, 'H']], '三段→強': [[0, 'L'], [.12, 'L'], [.32, 'L'], [.62, 'H']]}
MORE = {'強→強': [[0, 'H'], [.7, 'H']], '強→構え→強': [[0, 'H'], [1.3, 'H']], '一段→強→一段': [[0, 'L'], [.12, 'H'], [.5, 'L']], '一段→強→強': [[0, 'L'], [.12, 'H'], [.55, 'H']], '強→三連撃': [[0, 'H'], [.7, 'L'], [.85, 'L'], [1.05, 'L']], '強→回避': [[0, 'H'], [.55, 'D']], '回避→強': [[0, 'D'], [.45, 'H']], '一段→回避': [[0, 'L'], [.2, 'D']], '早押し': [[0, 'L'], [.03, 'H']], '連打': [[.09*i, 'H' if i % 3 == 2 else 'L'] for i in range(12)], '三連撃': [[0, 'L'], [.12, 'L'], [.32, 'L']], '一段': [[0, 'L']], '反撃': [[0, 'C']], '一段→反撃': [[0, 'L'], [.2, 'C']], '強→反撃': [[0, 'H'], [.7, 'C']], '一段→強→反撃': [[0, 'L'], [.12, 'H'], [.55, 'C']], '強→被弾': [[0, 'H'], [.4, 'X']], '強→被弾→強': [[0, 'H'], [.4, 'X'], [1.1, 'H']]}
fan = lambda n, d=1.7: [['monkey', 0 if n == 1 else -60+120*i/(n-1), d] for i in range(n)]
G = {}
for h in (20, 30, 60, 120, 144, 'var'): G[f'hz{h}'] = {f'{h}Hz・{k}': {'press': v, 'foes': fan(1), 'hz': h, 'secs': 1.7} for k, v in SEQ.items()}
G['foes'] = {f'敵{n}・{k}': {'press': v, 'foes': fan(n), 'secs': 1.9} for n in (0, 1, 3, 5, 6) for k, v in SEQ.items()}
G['more'] = {k: {'press': v, 'foes': fan(1), 'secs': 2.3} for k, v in MORE.items()}
G['place'] = {f'{w}・{k}': {'press': v, 'at': w, 'secs': 1.7} for w in ('壁1', '壁2', '壁3', '坂', '段差') for k, v in SEQ.items()}
RUNS = {'自由に走る28': {'lead': 28, 'at': '開けた所'}, '自由に走る52': {'lead': 52, 'at': '開けた所', 'dir': 90}, '自由に走る36': {'lead': 36, 'at': '開けた所', 'dir': 225}, '走り寄る': {'lead': 30, 'at': '開けた所', 'foes': [['monkey', 0, 6]], 'hold': True}, '走り寄る52': {'lead': 52, 'at': '開けた所', 'foes': [['monkey', 0, 8.4]], 'hold': True}, '門柱に当たる': {'lead': 60}, '歩き': {'lead': 60, 'walk': True}, '止まり際': {'lead': 36, 'at': '開けた所', 'stopAt': .1}}  # 初めは始めの場所から走る条件だけで、全部が門柱に当たって進めない状態だった（独立審査3回目の指摘）。押す直前の1コマの移動量も出す
G['move'] = {f'{n}・{k}': {'press': [[a+.1, b] for a, b in v], 'secs': 1.9, 'move': 'w', **e} for n, e in RUNS.items() for k, v in SEQ.items()}
G['types'] = {f'{t}・{k}': {'press': v, 'foes': [[t, 0, 1.9]], 'secs': 1.7} for t in ('weasel', 'boar', 'bear') for k, v in SEQ.items()}
G['c'] = {f'C・敵{n}・{k}': {'press': v, 'foes': fan(n), 'secs': 1.9, 'cf': 'C'} for n in (1, 3, 5, 6) for k, v in SEQ.items()}  # 命中の感じ C のまま：停止・音・火花・敵の反応が CF-1 と同じか
G['old'] = {f'前の版・{k}': {'press': v, 'foes': fan(1), 'secs': 1.7, 'hv': 'cf1'} for k, v in SEQ.items()}  # 「前の版」を選んだ時は、CF-1 と全部同じか
G['quick'] = {**{f'前の版・{k}': G['old'][f'前の版・{k}'] for k in ('単発', '一段→強')}, **{k: G['more'][k] for k in ('強→反撃', '強→被弾')}, **{k: G['move'][k] for k in ('自由に走る28・一段→強', '走り寄る・二段→強', '門柱に当たる・一段→強')}, **{f'60Hz・{k}': G['hz60'][f'60Hz・{k}'] for k in SEQ}, **{k: G['more'][k] for k in ('強→三連撃', '三連撃', '反撃', '強→回避')}, **{f'C・敵5・{k}': G['c'][f'C・敵5・{k}'] for k in ('単発', '一段→強', '二段→強')}, '自由に走る36・単発': G['move']['自由に走る36・単発']}
GROUPS = [g for g in G if g != 'quick']
SETUP = "(()=>{ if(window.__ar7Live&&window.__ar7Z) __ar7Live.set(window.__ar7Z,{...window.__ar7Opt,ki18:'fix',ki15:'ar6',fx:{fx:false,stop:false,bal:'A'}}); if(P.weapon!=='nata2'){ if(prog.arms.nata2==null) prog.arms.nata2=WEAPONS.nata2.maxDur; equipArm('nata2'); } return 0; })()"
BRIDGE = {'NH0': .245, 'NH1': .152, 'NH2': .17}  # 右手で持つ技からのつなぎが終わる時刻（next.js）
LIM = {'骨': .2, '向き': .5, 'ほか': .1, '元の脚': .005}  # 強攻撃：全部の骨・握り・刃先が 0.2cm・0.5° 以内、つなぎを重ねる前の脚の計算（元の脚）も 0.005 以内。ほかの動き：0.1cm・0.5° 以内。CF-1 の版どうしの比較（noise.py）では、差は 0
LEG = ('knL', 'knR', 'ftL', 'ftR', 'hipL', 'hipR')
AFTER = .075  # 強攻撃の後、本編が書き直さない骨（空いた手など）に強攻撃の形が残る時間（秒）。実測は、回避で2コマ・のけぞりで4コマ（60Hz）。この間だけ「AR-7 の版と同じ」でもよい
# つなぎ（AR-7 の next.js）は、両足の動く距離を比べて先に踏み替える足を決める。立ち姿などでは2つの差が 0.0001mm 未満で、計算の誤差で足の順番が入れ替わり、ひざが 21〜24cm 違って見える（AR-7 の版どうしでも起きる）。
# 照らす時だけ、3つの HTML すべてで比べ方を 0.01mm だけずらし、同じ足から始まるようにする（本当の差がある時（一段→強は 2.2mm）は、実物と同じ足から始まる）。つなぎの間の脚を見るのは、この検査だけ（check.py は、つなぎの後の上半身と鉈だけを見る）
TIE = ('X.first=X.far[0]>=X.far[1]?0:1', 'X.first=X.far[0]>=X.far[1]-1e-5?0:1')


def ang(p, q): return math.degrees(2*math.acos(min(1, abs(sum(x*y for x, y in zip(p[3:], q[3:]))))))
def far(a, b):  # 2つの姿の、一番ずれた骨（cm）と、一番回ったずれ（度）
    m = (0, ''); r = (0, '')
    for j, p in a.items():
        q = b.get(j)
        if q is None: return (999, j), (999, j)
        d = math.dist(p[:3], q[:3])*100; m = max(m, (d, j))
        if len(p) > 3: r = max(r, (ang(p, q), j))
    return m, r


hips = lambda r: (r['B']['hipL'][1]+r['B']['hipR'][1])/2


def judge(name, sc, T, H, C):
    bad = []; last = None; s = {'強攻撃のコマ': 0, '厳しく比べたコマ': 0, '分かっている差': 0, '強攻撃 cm': 0, '強攻撃 度': 0, 'ほか cm': 0, '前の版との差 cm': 0, '持ち越し': None}; heavy = [r for r in T['R'] if (r['id'] or '')[:2] == 'NH']; old = sc.get('hv') == 'cf1'
    if len(T['R']) != len(C['R']): return [f'コマの数が違う {len(T["R"])}/{len(C["R"])}'], s
    if any(b == 'H' for _, b in sc['press']) and not heavy: bad.append('強攻撃が出ていない')
    carry = sc.get('move') and not sc.get('walk') and sc['press'][0][1] == 'L' and not RUN and not old  # 走りから出した第一段は、AR-7 と CF-1 で元の姿が違う（KI-20。歩きからは同じ）。続く強攻撃も、その姿と足の置き場所から始まる → 「持ち越し」：つなぎの間は「始まりの差より広がらない」、つなぎの後は脚のほかは厳しく、脚は 0.17秒（実測で最大10コマ）を過ぎたら厳しく比べる。数字は必ず出す
    D0 = None; now = None; seen_h = before = False  # before＝この強攻撃の前に、もう1回強攻撃を出している
    for i, (t, h, c) in enumerate(zip(T['R'], H['R'], C['R'])):
        k = [x for x, u in (('gt', .002), ('x', .002), ('z', .002), ('fa', .002), ('hp', .002), ('st', .002), ('hs', .002)) if abs(t[x]-c[x]) > u]+[x for x in ('id', 'n', 'vis', 'dg', 'sg', 'w') if t[x] != c[x]]+(['技の時刻'] if t['t'] is not None and c['t'] is not None and abs(t['t']-c['t']) > .002 else [])
        if k: bad.append(f'{i}コマ目 {t["id"]} t={t["t"]}：戦いの中身が CF-1 と違う {k}'); break
        if (t['slf'], t['sla']) != (c['slf'], c['sla']): bad.append(f'{i}コマ目 {t["id"]} t={t["t"]}：斬撃の帯が CF-1 と違う {t["slf"], t["sla"]}/{c["slf"], c["sla"]}'); break
        e = max((abs(x-y) for p, q in zip(t['E'], c['E']) if p and q for x, y in zip(p, q)), default=0)
        if e > .004: bad.append(f'{i}コマ目 {t["id"]}：敵の位置・傾き・体力が CF-1 と違う {e:.3f}'); break
        hv = (t['id'] or '')[:2] == 'NH'; last = t['gt'] if hv else last; back = last is not None and not hv and not old and (t['gt']-last < AFTER or t['id'] == 'NC' and t['t'] < .1)  # 強攻撃の直後の数コマと、強攻撃からつながる反撃の「つなぎ」の間（始まりの姿が違うので、CF-1 とは合わない）
        if hv and t['id'] != now: before, seen_h = seen_h, True
        now = t['id']
        if hv: s['強攻撃のコマ'] += 1; s['前の版との差 cm'] = max(s['前の版との差 cm'], round(far(t['B'], c['B'])[0][0], 1))
        if hv and carry:
            part = lambda leg: far({k: v for k, v in t['B'].items() if (k in LEG) == leg}, h['B']); (ml, rl), (mu, ru) = part(True), part(False); mb, rb = far({k: t['B'][k] for k in ('pelvis', 'chest', 'head')}, h['B']); ma = far({k: t['B'][k] for k in ('haL', 'haR', 'elL', 'elR')}, h['B'])[0]; D0 = D0 or (ml[0], mb[0], rb[0]); e = t['t']-BRIDGE[t['id']]; full = e > .17
            if e <= .02 and (mb[0] > min(D0[1]*1.05+1, 90) or rb[0] > min(D0[2]+3, 12) or ma[0] > 95 or mu[0] > 190): bad.append(f'{t["id"]} t={t["t"]}：走りからのつなぎの間の崩れが、始まりの差より大きい。胴 {mb[0]:.0f}cm・{rb[0]:.0f}°（始まりは {D0[1]:.0f}cm・{D0[2]:.0f}°）、腕 {ma[0]:.0f}cm、鉈 {mu[0]:.0f}cm'); break  # 胴（腰・胸・頭）は、始まりの差から減るだけ（実測18条件。始まりの差の最大は 80cm・7° なので、90cm・12° も超えない）。腕と鉈は、腕の回り方が違うので振りの途中で広がる（実測の最大：腕 82cm・鉈 186cm）
            if e > .02 and (mu[0] > LIM['骨'] or ru[0] > LIM['向き']): bad.append(f'{t["id"]} t={t["t"]}：走りからのつなぎの後なのに、上半身・腰・鉈が改良版と {mu[0]:.1f}cm（{mu[1]}）・{ru[0]:.0f}° 違う'); break
            if not full and ml[0] > max(D0[0], 75)*1.15: bad.append(f'{t["id"]} t={t["t"]}：走りからの強攻撃の脚が {ml[0]:.0f}cm（{ml[1]}）違う'); break
            if full and (ml[0] > LIM['骨'] or rl[0] > LIM['向き']): bad.append(f'{t["id"]} t={t["t"]}：走りからの強攻撃の脚が、いつまでも改良版と {ml[0]:.1f}cm（{ml[1]}）違う'); break
            s['厳しく比べたコマ'] += full; continue
        m, r = far(t['B'], (h if hv and not old or RUN and sc.get('move') else c)['B'])  # --run：走りながらの足を AR-7 と同じにした時
        if hv:
            z = 0 if old else max((abs(x-y) for x, y in zip(t['core'], h['core'])), default=9) if t['core'] and h['core'] else 9
            s['強攻撃 cm'] = max(s['強攻撃 cm'], round(m[0], 2)); s['強攻撃 度'] = max(s['強攻撃 度'], round(r[0], 2))
            s['厳しく比べたコマ'] += 1
            # 分かっている差：強攻撃 → 第一段 → 第二段 → 強攻撃と切れ目なく続けた時、改良版は前の強攻撃のかかとの傾き（約7°）を次の始まりへ引き継ぐ。今回の部品では引き継がない（足の記録が第一段で消える）。始めの2コマだけで、描かれる姿は 0.1cm・0.5° 以内
            if LIM['元の脚'] < z <= .06 and t['t'] < .03 and m[0] <= .1 and r[0] <= .5 and before: s['分かっている差'] = max(s['分かっている差'], round(z, 3)); z = 0
            if m[0] > LIM['骨'] or r[0] > LIM['向き'] or z > LIM['元の脚']: bad.append(f'{t["id"]} t={t["t"]}：{"CF-1" if old else "改良版"}と {m[0]:.1f}cm（{m[1]}）・{r[0]:.0f}°（{r[1]}）・元の脚 {z:.3f} 違う'); break
        else:
            u = 6 if back and t['id'] == 'NC' else LIM['ほか']
            if (m[0] > LIM['ほか'] or r[0] > LIM['向き']) and back: m, r = far(t['B'], h['B']); r = (0, '') if t['id'] == 'NC' else r
            if not (back and t['id'] == 'NC'): s['ほか cm'] = max(s['ほか cm'], round(m[0], 2))
            if m[0] > u or r[0] > LIM['向き']: bad.append(f'{t["id"] or "構え・移動"} t={t["t"]}：{"AR-7" if back else "CF-1"} と {m[0]:.1f}cm（{m[1]}）・{r[0]:.0f}° 違う'); break
    if sc.get('move'): i = next((n for n, x in enumerate(T['R']) if x['id']), 2); s['押す直前の1コマの移動 m'] = round(math.hypot(T['R'][i-1]['x']-T['R'][i-2]['x'], T['R'][i-1]['z']-T['R'][i-2]['z']), 3) if i > 1 else None
    if carry and heavy:  # 持ち越し：合否には「CF-1 より悪くない」だけを使い、数字は必ず出す
        q = lambda X: round(min(hips(r) for r in X['R'] if (r['id'] or '')[:2] == 'NH'), 2); w = lambda X, a, b: round(max((far({j: v for j, v in r['B'].items() if j not in LEG}, h['B'])[0][0] for r, h in zip(X['R'], H['R']) if (r['id'] or '')[:2] == 'NH' and a <= r['t']-BRIDGE[r['id']] < b), default=0), 1); f = lambda X: round(max(far({j: r['B'][j] for j in LEG}, h['B'])[0][0] for r, h in zip(X['R'], H['R']) if (r['id'] or '')[:2] == 'NH' and r['t'] > BRIDGE[r['id']]), 1)
        s['持ち越し'] = {'股関節の高さの最低 m': {'AR-7': q(H), 'CF-1': q(C), '今回': q(T)}, 'つなぎの間の AR-7 との差 cm（上半身・腰・鉈）': w(T, -9, .02), 'つなぎの後の AR-7 との差 cm': {'上半身・腰・鉈': w(T, .02, 9), '脚': f(T)}}
        if q(T) < q(C)-.03: bad.append(f'走りからの強攻撃が、CF-1 より沈む {s["持ち越し"]}')
    if T['H'] != C['H'] and any(abs(a-b) > .002 if isinstance(a, float) else a != b for p, q in zip(T['H'], C['H']) for a, b in zip(p, q)) or len(T['H']) != len(C['H']): bad.append('命中の時刻・相手・ダメージが CF-1 と違う')
    f = lambda N: [[x if not isinstance(x, float) else round(x, 2) for x in n] for n in N if n[0] != '打撃音の大きさ']  # C の2体目からの音の大きさは、本物の音の時計で決まるので、ここでは比べない（tools/par-cf1/check.py で見る）
    if f(T['N']) != f(C['N']): bad.append(f'鳴らした音・出した粒が CF-1 と違う（{len(T["N"])}/{len(C["N"])}）')
    if heavy and not old and s['前の版との差 cm'] < 25: bad.append(f'前の版（旧い強攻撃）と {s["前の版との差 cm"]}cm しか違わない')
    if old and s['前の版との差 cm'] > 1: bad.append(f'「前の版」を選んだのに、CF-1 と {s["前の版との差 cm"]}cm 違う')
    return bad, s


RUN = 'run' in O


async def run(b, f, C):
    p0 = ROOT/f if not str(f).startswith('/') else Path(f); html = p0.read_text(encoding='utf-8'); assert html.count(TIE[0]) == 1; html = html.replace(*TIE); ctx, p = await lab.page(b, html, 'par-cf1', clean=False); await ev(p, POSE+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, SETUP); await ev(p, "window.__cf1f?.set('fix',{run:%s});0" % str(RUN).lower())
    if not await ev(p, '!!window.__cf1'): await ev(p, (ROOT/'tools/par-cf1/cf1.js').read_text(encoding='utf-8')+'\n;0')  # AR-7 の版には命中の感じの部品が無い。止まる時間をそろえるため、同じ部品（CF-1 の版に入っている物）を載せる
    for _ in range(2): await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0')  # 起動直後の1回目は、ひざの形が前の姿の履歴で変わる（AR-7 の版でも同じ）。そろえてから測る
    at = json.loads(await ev(p, 'JSON.stringify(__pose.spots())')); r = {}
    for k, sc in C.items():
        await ev(p, f"window.__cf1?.set('{sc.get('cf', 'A')}');window.__cf1f?.set('{sc.get('hv', 'fix')}',{{run:{str(RUN).lower()}}});0"); r[k] = json.loads(await ev(p, f"JSON.stringify(__pose.go({json.dumps({**sc, **({'at': [*at[sc['at']][:2], math.radians(sc['dir']) if 'dir' in sc else at[sc['at']][2]]} if 'at' in sc else {})})}))"))
    e = p.errs; await ctx.close(); return r, e, at, hashlib.sha256(p0.read_bytes()).hexdigest()


async def main():
    from playwright.async_api import async_playwright
    C = G[O['group']]
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); cache = Path(O['cache']) if 'cache' in O else None  # 同じ組を何度も調べる時、基準の側の記録を使い回す
        if cache and cache.exists(): (T, e, at, sha), (H, _, a2, _), (K, _, a3, cs) = await run(b, A[0], C), *json.loads(cache.read_text())
        else:
            (T, e, at, sha), *ref = await asyncio.gather(*[run(b, f, C) for f in (A[0], REF['AR-7'][0], REF['CF-1'][0])]); (H, _, a2, _), (K, _, a3, cs) = ref
            if cache: cache.write_text(json.dumps(ref))
        await b.close()
    assert cs.startswith(REF['CF-1'][1]), 'CF-1 の版が違う'; assert at == a2 == a3, '場所がそろっていない'
    out = {}; ng = 0
    for k, sc in C.items():
        bad, s = judge(k, sc, T[k], H[k], K[k]); ng += bool(bad); out[k] = {'不合格': bad, **s}
    if e: ng += 1
    Path(A[1]).write_text(json.dumps({'調べた物': sha, '組': O['group'], '例外': e, '結果': out}, ensure_ascii=False, indent=1))
    w = lambda q: max((v[q] for v in out.values()), default=0); L = [v['持ち越し'] for v in out.values() if v['持ち越し']]
    print('合格' if not ng else '不合格', O['group'], f'{len(out)-ng}/{len(out)}条件', '強攻撃', sum(v['強攻撃のコマ'] for v in out.values()), 'コマ（うち全部の骨を厳しく比べた', sum(v['厳しく比べたコマ'] for v in out.values()), '） 最大', w('強攻撃 cm'), 'cm', w('強攻撃 度'), '度／ほか最大', w('ほか cm'), 'cm／前の版との差', w('前の版との差 cm'), 'cm 例外', len(e), (f"／分かっている差：始めの2コマの元の脚 {w('分かっている差')}" if w('分かっている差') else '')+(f"／★持ち越し（KI-20）{len(L)}条件：股関節の最低 今回 {min(x['股関節の高さの最低 m']['今回'] for x in L)}m・AR-7 {min(x['股関節の高さの最低 m']['AR-7'] for x in L)}m、脚の差 最大 {max(x['つなぎの後の AR-7 との差 cm']['脚'] for x in L)}cm" if L else ''), next((f'{k}：{v["不合格"][0]}' for k, v in out.items() if v['不合格']), ''))

if __name__ == '__main__': asyncio.run(main())
