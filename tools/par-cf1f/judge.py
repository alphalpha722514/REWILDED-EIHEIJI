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
MORE = {'強→強': [[0, 'H'], [.7, 'H']], '強→構え→強': [[0, 'H'], [1.3, 'H']], '一段→強→一段': [[0, 'L'], [.12, 'H'], [.5, 'L']], '一段→強→強': [[0, 'L'], [.12, 'H'], [.55, 'H']], '強→三連撃': [[0, 'H'], [.7, 'L'], [.85, 'L'], [1.05, 'L']], '強→回避': [[0, 'H'], [.55, 'D']], '回避→強': [[0, 'D'], [.45, 'H']], '一段→回避': [[0, 'L'], [.2, 'D']], '早押し': [[0, 'L'], [.03, 'H']], '連打': [[.09*i, 'H' if i % 3 == 2 else 'L'] for i in range(12)], '三連撃': [[0, 'L'], [.12, 'L'], [.32, 'L']], '一段': [[0, 'L']], '反撃': [[0, 'C']], '一段→反撃': [[0, 'L'], [.2, 'C']]}
fan = lambda n, d=1.7: [['monkey', 0 if n == 1 else -60+120*i/(n-1), d] for i in range(n)]
G = {}
for h in (20, 30, 60, 120, 144, 'var'): G[f'hz{h}'] = {f'{h}Hz・{k}': {'press': v, 'foes': fan(1), 'hz': h, 'secs': 1.7} for k, v in SEQ.items()}
G['foes'] = {f'敵{n}・{k}': {'press': v, 'foes': fan(n), 'secs': 1.9} for n in (0, 1, 3, 5, 6) for k, v in SEQ.items()}
G['more'] = {k: {'press': v, 'foes': fan(1), 'secs': 2.3} for k, v in MORE.items()}
G['place'] = {f'{w}・{k}': {'press': v, 'at': w, 'secs': 1.7} for w in ('壁1', '壁2', '壁3', '坂', '段差') for k, v in SEQ.items()}
G['move'] = {f'{n}・{k}': {'press': [[a+.1, b] for a, b in v], 'secs': 1.9, 'move': 'w', 'lead': 60, **e} for n, e in (('走り', {}), ('歩き', {'walk': True}), ('止まる', {'stopAt': .1})) for k, v in SEQ.items()}
G['types'] = {f'{t}・{k}': {'press': v, 'foes': [[t, 0, 1.9]], 'secs': 1.7} for t in ('weasel', 'boar', 'bear') for k, v in SEQ.items()}
G['c'] = {f'C・敵{n}・{k}': {'press': v, 'foes': fan(n), 'secs': 1.9, 'cf': 'C'} for n in (1, 3, 5, 6) for k, v in SEQ.items()}  # 命中の感じ C のまま：停止・音・火花・敵の反応が CF-1 と同じか
G['quick'] = {**{f'60Hz・{k}': G['hz60'][f'60Hz・{k}'] for k in SEQ}, **{k: G['more'][k] for k in ('強→三連撃', '三連撃', '反撃', '強→回避')}, **{f'C・敵5・{k}': G['c'][f'C・敵5・{k}'] for k in ('単発', '一段→強', '二段→強')}, '走り・単発': G['move']['走り・単発']}
GROUPS = [g for g in G if g != 'quick']
SETUP = "(()=>{ if(window.__ar7Live&&window.__ar7Z) __ar7Live.set(window.__ar7Z,{...window.__ar7Opt,ki18:'fix',ki15:'ar6',fx:{fx:false,stop:false,bal:'A'}}); if(P.weapon!=='nata2'){ if(prog.arms.nata2==null) prog.arms.nata2=WEAPONS.nata2.maxDur; equipArm('nata2'); } return 0; })()"
BRIDGE = {'NH0': .245, 'NH1': .152, 'NH2': .17}  # 右手で持つ技からのつなぎが終わる時刻（next.js）
LIM = {'骨': 1.0, '向き': 2.0, 'ほか': .3, '脚': 30, '元の脚': .06}  # 強攻撃：全部の骨・握り・刃先が 1cm・2° 以内。つなぎの間の脚だけは、つなぎを重ねる前の脚の計算（元の脚）が一致する事を厳しく見て、重ねた後は 30cm まで認める（ほぼ伸びた脚で、小さな計算の誤差がひざの向きを変える。AR-7 の版どうしを続けて測っても、ひざが 21〜23cm 違う）。ほかの動き：0.3cm・2° 以内
LEG = ('knL', 'knR', 'ftL', 'ftR', 'hipL', 'hipR')


def ang(p, q): return math.degrees(2*math.acos(min(1, abs(sum(x*y for x, y in zip(p[3:], q[3:]))))))
def far(a, b):  # 2つの姿の、一番ずれた骨（cm）と、一番回ったずれ（度）
    m = (0, ''); r = (0, '')
    for j, p in a.items():
        q = b.get(j)
        if q is None: return (999, j), (999, j)
        d = math.dist(p[:3], q[:3])*100; m = max(m, (d, j))
        if len(p) > 3: r = max(r, (ang(p, q), j))
    return m, r


def judge(name, sc, T, H, C):
    bad = []; after = False; s = {'強攻撃のコマ': 0, '強攻撃 cm': 0, '強攻撃 度': 0, 'つなぎの間の脚 cm': 0, 'ほか cm': 0, '前の版との差 cm': 0}; heavy = [r for r in T['R'] if (r['id'] or '')[:2] == 'NH']
    if len(T['R']) != len(C['R']): return [f'コマの数が違う {len(T["R"])}/{len(C["R"])}'], s
    if any(b == 'H' for _, b in sc['press']) and not heavy: bad.append('強攻撃が出ていない')
    for i, (t, h, c) in enumerate(zip(T['R'], H['R'], C['R'])):
        k = [x for x, u in (('gt', .002), ('x', .01), ('z', .01), ('fa', .02), ('hp', .002), ('st', .002), ('hs', .002)) if abs(t[x]-c[x]) > u]+[x for x in ('id', 'n', 'vis', 'dg', 'sg', 'w') if t[x] != c[x]]+(['技の時刻'] if t['t'] is not None and c['t'] is not None and abs(t['t']-c['t']) > .002 else [])
        if k: bad.append(f'{i}コマ目 {t["id"]} t={t["t"]}：戦いの中身が CF-1 と違う {k}'); break
        e = max((abs(x-y) for p, q in zip(t['E'], c['E']) if p and q for x, y in zip(p, q)), default=0)
        if e > .02: bad.append(f'{i}コマ目 {t["id"]}：敵の位置・傾き・体力が CF-1 と違う {e:.3f}'); break
        hv = (t['id'] or '')[:2] == 'NH'; after = after or hv; m, r = far(t['B'], (h if hv or RUN and sc.get('move') else c)['B'])  # --run：走りから出す第一段も AR-7 と同じにする切り替えを入れた時
        if not hv and after and m[0] > LIM['ほか']: m, r = far(t['B'], h['B'])  # 強攻撃の直後は、本編が書き直さない骨（空いた手など）に強攻撃の形が1〜2コマ残る。AR-7 の版と同じなら正しい
        if hv:
            s['強攻撃のコマ'] += 1; s['前の版との差 cm'] = max(s['前の版との差 cm'], round(far(t['B'], c['B'])[0][0], 1))
            if sc.get('move') and sc['press'][0][1] == 'L' and not RUN and t['t'] < BRIDGE[t['id']]: continue  # 走り・歩きから出した第一段は、AR-7 と CF-1 で元の姿が違う（KI-20）。つなぎの間は比べられない
            if t['t'] < BRIDGE[t['id']]:
                B = lambda b, leg: {j: v for j, v in b.items() if (j in LEG) == leg}; (l, a) = far(B(t['B'], True), B(h['B'], True)); m, r = far(B(t['B'], False), B(h['B'], False))
                s['つなぎの間の脚 cm'] = max(s['つなぎの間の脚 cm'], round(l[0], 1)); z = max((abs(x-y) for x, y in zip(t['core'], h['core'])), default=9) if t['core'] and h['core'] else 9
                if l[0] > LIM['脚'] or z > LIM['元の脚']: bad.append(f'{t["id"]} t={t["t"]}：脚が改良版と違う（つなぎの後 {l[0]:.1f}cm・{l[1]}、つなぎの前の計算の差 {z:.3f}）'); break
            s['強攻撃 cm'] = max(s['強攻撃 cm'], round(m[0], 2)); s['強攻撃 度'] = max(s['強攻撃 度'], round(r[0], 2))
            if m[0] > LIM['骨'] or r[0] > LIM['向き']: bad.append(f'{t["id"]} t={t["t"]}：改良版と {m[0]:.1f}cm（{m[1]}）・{r[0]:.0f}°（{r[1]}）違う'); break
        else:
            s['ほか cm'] = max(s['ほか cm'], round(m[0], 2))
            if m[0] > LIM['ほか'] or r[0] > LIM['向き']: bad.append(f'{t["id"] or "構え・移動"} t={t["t"]}：CF-1 と {m[0]:.1f}cm（{m[1]}）・{r[0]:.0f}° 違う'); break
    if T['H'] != C['H'] and any(abs(a-b) > .002 if isinstance(a, float) else a != b for p, q in zip(T['H'], C['H']) for a, b in zip(p, q)) or len(T['H']) != len(C['H']): bad.append('命中の時刻・相手・ダメージが CF-1 と違う')
    f = lambda N: [[x if not isinstance(x, float) else round(x, 2) for x in n] for n in N if n[0] != '打撃音の大きさ']  # C の2体目からの音の大きさは、本物の音の時計で決まるので、ここでは比べない（tools/par-cf1/check.py で見る）
    if f(T['N']) != f(C['N']): bad.append(f'鳴らした音・出した粒が CF-1 と違う（{len(T["N"])}/{len(C["N"])}）')
    if heavy and s['前の版との差 cm'] < 25: bad.append(f'前の版（旧い強攻撃）と {s["前の版との差 cm"]}cm しか違わない')
    return bad, s


RUN = 'run' in O


async def run(b, f, C):
    p0 = ROOT/f if not str(f).startswith('/') else Path(f); html = p0.read_text(encoding='utf-8'); ctx, p = await lab.page(b, html, 'par-cf1', clean=False); await ev(p, POSE+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, SETUP); await ev(p, "window.__cf1f?.set('fix',{run:%s});0" % str(RUN).lower())
    if not await ev(p, '!!window.__cf1'): await ev(p, (ROOT/'tools/par-cf1/cf1.js').read_text(encoding='utf-8')+'\n;0')  # AR-7 の版には命中の感じの部品が無い。止まる時間をそろえるため、同じ部品（CF-1 の版に入っている物）を載せる
    for _ in range(2): await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0')  # 起動直後の1回目は、ひざの形が前の姿の履歴で変わる（AR-7 の版でも同じ）。そろえてから測る
    at = json.loads(await ev(p, 'JSON.stringify(__pose.spots())')); r = {}
    for k, sc in C.items():
        await ev(p, f"window.__cf1?.set('{sc.get('cf', 'A')}');0"); r[k] = json.loads(await ev(p, f"JSON.stringify(__pose.go({json.dumps({**sc, **({'at': at[sc['at']]} if 'at' in sc else {})})}))"))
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
    w = lambda q: max((v[q] for v in out.values()), default=0); print('合格' if not ng else '不合格', O['group'], f'{len(out)-ng}/{len(out)}条件', '強攻撃', sum(v['強攻撃のコマ'] for v in out.values()), 'コマ 最大', w('強攻撃 cm'), 'cm', w('強攻撃 度'), '度（つなぎの間の脚', w('つなぎの間の脚 cm'), 'cm）／ほか最大', w('ほか cm'), 'cm／前の版との差', w('前の版との差 cm'), 'cm 例外', len(e), next((f'{k}：{v["不合格"][0]}' for k, v in out.items() if v['不合格']), ''))

if __name__ == '__main__': asyncio.run(main())
