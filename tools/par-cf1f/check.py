#!/usr/bin/env python3
"""CF-1-F：比較研究版を、利用者と同じ操作（右クリック・K・左クリック・スマホの「攻撃」「強攻撃」・画面のボタン）だけで動かし、**本当に描かれた姿**で判定する。
① 強攻撃の3つの技が、改良版（AR-7 の試遊版の HTML を動かして作った姿）で描かれたか。旧い強攻撃（CF-1 の試遊版）とどちらに近いか ② 命中の感じ C の停止（一振り1回）③ 画面の表示が、描かれた物と合うか ④ 第一段・第二段 D・第三段 Z・歩き・走り（tools/par-cf1/check.py・tools/par-ar7f/check.py の基準と上限をそのまま）
使い方：python3 -B tools/par-cf1f/check.py 調べる.html 出力.json [--only=場面,…] [--n=3]　場面の頭が c_ の物は、CF-1 の検査をそのまま流す（c_fresh など）"""
import asyncio, importlib.util, json, math, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; ARGV = sys.argv; sys.argv = [ARGV[0], 'x', 'x']
def load(n, p): sp = importlib.util.spec_from_file_location(n, ROOT/p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
C1 = load('cf1check', 'tools/par-cf1/check.py'); J = load('cf1fjudge', 'tools/par-cf1f/judge.py'); K = C1.K; ev = K.ev; sys.argv = ARGV
A = [a for a in ARGV[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in ARGV[1:] if a.startswith('--')); HOME = 'http://game.local/previews/par-cf1f/index.html'; C1.HOME = HOME
NAME = {'fix': '修正版', 'cf1': '前の版'}; REFS = {}; KEY = ('haL', 'haR', 'head', 'elL', 'elR', 'chest', 'pelvis', 'tip')  # 普通に遊ぶ時は、足を置いていた場所が毎回違うので、脚は judge.py（同じ条件）で見る。ここは上半身・腰・両手・鉈


async def refs(b):  # 改良版（AR-7）と旧い強攻撃（CF-1）の姿を、配った HTML から作る：技 → 時刻 → 姿の一覧（敵 0・1・5体、離れた1体）。--refs=ファイル で、一度作った物を使い回す
    f = Path(O['refs']) if 'refs' in O else None
    if f and f.exists(): REFS.update({w: {i: {int(k): v for k, v in T.items()} for i, T in x.items()} for w, x in json.loads(f.read_text()).items()}); return
    C = {f'{n}・{d}{k}': {'press': v, 'foes': J.fan(n, d), 'secs': 1.6} for n, d in ((0, 0), (1, 1.7), (5, 1.7), (1, 4)) for k, v in J.SEQ.items()}
    for w, r in zip(('fix', 'cf1'), await asyncio.gather(*[J.run(b, J.REF[k][0], C) for k in ('AR-7', 'CF-1')])):
        T = REFS[w] = {}
        for s in r[0].values():
            for x in s['R']:
                if (x['id'] or '')[:2] == 'NH': T.setdefault(x['id'], {}).setdefault(round(x['t']*60), []).append(x['B'])
    if f: f.write_text(json.dumps(REFS))


# どちらの強攻撃が描かれたか：選んだ動きとのずれが、もう一方とのずれの 35% 以内（中央の値・最大とも）で、中央の値が 20cm 以内。
# 同じ改良版でも、立つ場所で刃の通り道が変わる（AR-7 の版だけで測って、刃先が 囲まれた時 5〜8cm・壁ぎわ 11〜21cm・坂や段差 43〜75cm。place.py）。同じ場所・同じ条件での厳しい一致は judge.py が見る
far_from = lambda g, o: g[0] > 20 or g[0] > .35*o[0] or g[1] > .35*o[1]


def heavies(R):  # 描かれたコマ → 強攻撃ごとに、改良版・旧い動きとのずれ（つなぎの後のコマ。中央と最大、cm）
    G = []; last = None
    for x in R:
        if (x['id'] or '')[:2] == 'NH':
            if last is None or last['id'] != x['id'] or x['t'] < last['t']-1e-6: G.append([])
            G[-1].append(x)
        last = x if x['id'] else None
    out = []
    for g in G:
        i = g[0]['id']; d = {'fix': [], 'cf1': []}; far = {}
        for x in g:
            k = round(x['t']*60)
            if x['t'] < J.BRIDGE[i]+.02 or abs(x['t']*60-k) > .02: continue
            for w in d:
                q = REFS[w].get(i, {}).get(k)
                if q:
                    v, b = min(((max(math.dist(x['B'][j][:3], b[j][:3])*100 for j in KEY if j in b), n) for n, b in enumerate(q))); d[w].append(v)
                    if w == 'fix': far = max(far, {'t': x['t'], 'cm': round(v, 1), '骨': {j: round(math.dist(x['B'][j][:3], q[b][j][:3])*100, 1) for j in (*KEY, 'ftL', 'ftR') if j in q[b]}}, key=lambda z: z.get('cm', 0))
        if len(d['fix']) >= 6: out.append({'技': i, 'コマ': len(g), '武器': g[0]['w'], '見えている': all(x['vis'] for x in g), '一番ずれた所': far, '場所': [g[0]['x'], g[0]['z'], g[0]['fa'], g[-1]['x'], g[-1]['z']], **{w: [round(sorted(v)[len(v)//2], 1), round(max(v), 1)] for w, v in d.items()}})
    return out


class User(C1.User):
    async def begin(s, *a, **k): await super().begin(*a, **k); await ev(s.p, J.POSE+'\n;0'); await ev(s.p, '__pose.live();0')
    async def raw(s): return await C1.K.User.texts(s)
    async def texts(s):  # CF-1 の検査が読む形に直す。元の表示も確かめる
        t = await s.raw(); m = await ev(s.p, '__cf1.mode()'); w = C1.WHO[m]; hv = await ev(s.p, '__cf1f.mode()')
        if t['hud'] and t['hud'].startswith(f'強攻撃：{NAME[hv]}'): t['hud'] = '比較中：'+w+t['hud']
        if t['stat'] and f'強攻撃は {NAME[hv]}' in t['stat'] and f'命中の感じは {w}' in t['stat']: t['stat'] = f'実際に働いているのは {w}。'+t['stat']
        return t
    async def tap(s, label): x = await s.p.evaluate("q=>{ const e=[...document.querySelectorAll('#touch button,#touch div')].find(x=>x.textContent.trim()===q&&x.getBoundingClientRect().width>20); if(!e) return null; const r=e.getBoundingClientRect(); return [r.left+r.width/2,r.top+r.height/2]; }", label); assert x, f'「{label}」のボタンが無い'; await s.p.touchscreen.tap(*x)
    async def light(s): await (s.tap('攻撃') if s.touch else s.p.mouse.click(380, 165))
    async def strong(s, key=False): await (s.tap('強攻撃') if s.touch else s.p.keyboard.press('k') if key else s.p.mouse.click(380, 165, {'button': 'right'}))  # この環境の橋渡しは、名前つきの引数を捨てる
    async def heavy(s, want, where, foe='s1', back=True, whiff=False):
        bad = []; L = []; await s.press('ar7_hv_'+want, 'ar7f_'+foe); n = {'s1': 1, 's3': 3, 's5': 5, 's6': 6}.get(foe, 0)
        if whiff: await s.walk(1000, back=True)
        for k, (c, r) in enumerate([(c, r) for r in range(2) for c in range(4)]):  # c＝先に押す通常攻撃の数（0〜3）
            await ev(s.p, '__rec.take();__pose.take();0')
            for _ in range(c): await s.light(); await s.wait(235)
            await s.strong(key=bool(r)); await s.wait(1500); q = json.loads(await ev(s.p, 'JSON.stringify(__pose.take())')); h = heavies(q['R']); L += h
            if len(h) != 1: bad.append(f'通常{c}回の後の強攻撃が {len(h)}回描かれた（1回のはず）')
            elif h[0]['技'] != ('NH0', 'NH1', 'NH2', 'NH0')[c]: bad.append(f'通常{c}回の後に {h[0]["技"]} が出た')
            R = q['R']; stops = 0; fz = 0; on = False; heavy = [x for x in R if (x['id'] or '')[:2] == 'NH']
            for a, b in zip(heavy, heavy[1:]):
                z = b['gt']-a['gt'] < 1e-6 and not b['sg']; stops += z and not on; fz += z; on = z
            hit = heavy[-1]['n']-heavy[0]['n'] if heavy else 0
            if not whiff and not hit and foe[0] == 's' and c == r == 0: bad.append(f'通常{c}回の後の強攻撃が当たらない')
            if whiff and fz: bad.append(f'空振りなのに {fz}コマ止まった')
            if stops > 1: bad.append(f'C なのに、強攻撃1回で停止が {stops}回（{hit}体に命中）')
            if h: h[0].update({'命中': hit, '停止': [stops, fz]})
            await s.wait(300)
        for h in L:
            g, o = h[want], h['cf1' if want == 'fix' else 'fix']
            if far_from(g, o): bad.append(f"{h['技']}：{NAME[want]}の姿から {g[0]}cm（最大 {g[1]}cm）離れている（もう一方からは {o[0]}cm）")
            if o[0] < 20: bad.append(f"{h['技']}：もう一方の姿と {o[0]}cm しか違わない")
            if h['武器'] != 'nata2' or not h['見えている']: bad.append(f"{h['技']}：武器 {h['武器']}・見えている {h['見えている']}")
        t = await s.raw(); hud, st = t['hud'] or '', t['stat'] or ''
        if not hud.startswith(f'強攻撃：{NAME[want]}'): bad.append(f'遊ぶ画面の表示が違う：{hud}')
        if f'強攻撃は {NAME[want]}' not in st or f'直前に出た強攻撃は {NAME[want]}' not in st or '命中の感じは C' not in st: bad.append(f'パネルの表示が違う：{st[:90]}')
        if t['want'] != [want]: bad.append(f'押されて見えるボタンが違う：{t["want"]}')
        await ev(s.p, '__pose.live();0'); s.log.append({'所': where, '強攻撃': want, '敵': foe, '描かれた強攻撃': L, '振り': [], '攻撃': [], '画面': t, '不合格': sorted(set(bad))}); s.ng += [f'{where}・{NAME[want]}・{foe}：{b}' for b in sorted(set(bad))]


    async def dash(s, run, place):  # W で走りながら、左クリック → 右クリック。続けて出る踏み込み斬りの、つなぎの後の上半身・腰・鉈を見る。腰の高さと、押す直前の1コマの移動量は数字で残す（KI-20）。敵と始めの場所だけ、試験が用意する
        bad = []; L = []; await s.press('ar7_hv_fix', f'ar7_run_{str(run).lower()}', 'ar7f_s1'); await ev(s.p, "window.__h||=[P.x,P.z,P.facing]; window.__o||=__pose.spots().開けた所; 0")
        for i in range(5):
            at = '__h' if place == '門柱に当たる' else f'[__o[0],__o[1],{i*1.257:.3f}]'; foe = "{ const e=spawnEnemy('monkey',P.x+Math.sin(P.facing)*6,P.z+Math.cos(P.facing)*6,'duel',{aggro:true}); e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=1e6; }" if place == '走り寄る' else ''
            await ev(s.p, f'for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); [P.x,P.z,P.facing]={at}; setCam(P.facing); __pose.take();0'); await s.wait(500); await ev(s.p, f'{foe};0'); await s.p.keyboard.down('w'); await s.wait({'門柱に当たる': 900, '自由に走る': 400+i*83, '走り寄る': 560}[place]); await s.light(); await s.wait(110); await s.strong(); await s.wait(60); await s.p.keyboard.up('w'); await s.wait(1100)
            R = json.loads(await ev(s.p, 'JSON.stringify(__pose.take())'))['R']; h = heavies(R); hip = lambda k: round(min((J.hips(r) for r in R if (r['id'] or '')[:2] == k), default=9), 2); n = next((q for q, r in enumerate(R) if r['id']), 2)
            if len(h) != 1 or h[0]['技'] != 'NH1': bad.append(f'{i+1}回目：踏み込み斬りが出ない（{[x["技"] for x in h]}）'); continue
            h[0].update({'股関節の高さの最低（第一段・強攻撃）': [hip('N1'), hip('NH')], '押す直前の1コマの移動 m': round(math.hypot(R[n-1]['x']-R[n-2]['x'], R[n-1]['z']-R[n-2]['z']), 3)}); L.append(h[0]); v = h[0]['押す直前の1コマの移動 m']
            if far_from(h[0]['fix'], h[0]['cf1']): bad.append(f"{i+1}回目：つなぎの後が改良版と {h[0]['fix']}cm 違う（旧い動きとは {h[0]['cf1']}）")
            if (v > .03) == (place == '門柱に当たる'): bad.append(f'{i+1}回目：試験の条件が違う（{place}なのに、1コマの移動が {v}m）')
            # 走り寄る 560ミリ秒は、沈まない足の位置になる長さ（沈むかどうかは走りの長さで決まる。run.py）。ここが沈んだら、何かが変わっている
            if hip('NH') < .35 and (place == '走り寄る' or place == '門柱に当たる' and run): bad.append(f"{i+1}回目：{place}・強攻撃の腰が {hip('NH')}m まで沈んだ")
        t = await s.raw(); w = 'AR-7' if run else 'CF-1'
        if f'走りの足：{w}' not in (t['hud'] or '') or f'走りながらの足は {w}' not in (t['stat'] or ''): bad.append(f'走りの足の表示が違う：{t["hud"]}')
        await ev(s.p, '__pose.live();0'); s.log.append({'所': place, '走りの足': w, '描かれた強攻撃': L, '振り': [], '攻撃': [], '画面': t, '不合格': bad}); s.ng += [f'{place}・走りの足 {w}：{b}' for b in bad]
        print(f"      {place}・走りの足 {w}：股関節の高さの最低 [第一段, 強攻撃] {[x['股関節の高さの最低（第一段・強攻撃）'] for x in L]} 1コマの移動 {[x['押す直前の1コマの移動 m'] for x in L]}", flush=True)


async def run(u):
    await u.open(C1.HTML[0], HOME); await u.begin(case='duel1')
    for on in (False, True):
        for w in ('走り寄る', '自由に走る', '門柱に当たる'): await u.dash(on, w)
async def fresh(u): await u.open(C1.HTML[0], HOME); await u.begin(case='duel1'); await u.heavy('fix', '始めてすぐ')
async def both(u): await u.open(C1.HTML[0], HOME); await u.begin(case='duel1'); await u.heavy('cf1', '選ぶ'); await u.heavy('fix', '選ぶ')
async def group(u): await u.open(C1.HTML[0], HOME); await u.begin(case='duel1'); await u.heavy('fix', '集団', 's5'); await u.heavy('fix', '集団', 's6')
async def whiff(u): await u.open(C1.HTML[0], HOME); await u.begin(case='duel1'); await u.heavy('fix', '空振り', whiff=True)
async def wheel(u): await u.open(C1.HTML[0], HOME); await u.begin(case='duel1'); await u.p.mouse.move(330, 200); await u.p.mouse.wheel(0, 120); await u.wait(400); await u.p.keyboard.press('1'); await u.wait(300); await u.p.keyboard.press('r'); await u.wait(400); await u.heavy('fix', 'ホイール・1・R の後', 's3')
async def phone(u): await u.open(C1.HTML[0], HOME); await u.begin(case='duel1'); await u.heavy('fix', 'スマホ縦'); await u.heavy('fix', 'スマホ縦', 's5')
async def dead(u): await u.open(C1.HTML[0], HOME); await u.begin(case='retry'); await u.p.wait_for_timeout(600); await u.click('#btnRetry'); await u.p.wait_for_function("window.__ev(\"S.mode==='playing'&&!P.dead\")"); await u.p.wait_for_timeout(1500); await u.heavy('fix', '倒れて立て直した後')
async def again(u):  # CF-1 の版で遊んだ保存 → この版で「つづきから」→ 読み込み直し → また「つづきから」
    f = (ROOT/'previews/par-cf1/index.html').read_text(encoding='utf-8'); url = 'http://game.local/previews/par-cf1/index.html'; C1.HTML[1][u.name] = f; await u.open(f, url); await K.User.begin(u, case='duel1'); await ev(u.p, 'saveGame();0'); a = await u.p.evaluate("()=>localStorage['eiheiji_parCF1_save']"); assert a; await u.p.close(); C1.HTML[1][u.name] = C1.HTML[0]
    await u.open(C1.HTML[0], HOME); await u.begin('#btnContinue'); await u.heavy('fix', 'CF-1 の保存から'); await u.shut(True); await u.click('#btnSave'); await u.p.wait_for_timeout(300); await u.reload(); await u.begin('#btnContinue'); await u.heavy('fix', '読み込み直して、つづきから', 's5')
    if a != await u.p.evaluate("()=>localStorage['eiheiji_parCF1_save']"): u.ng.append('CF-1 の版の保存が変わった')
async def quick(u): await u.open(C1.HTML[0], HOME); await u.begin(case='duel1'); await u.heavy('fix', '短い', 's5'); await u.fight('C', 's5', '短い', rounds=1)
CASES = {'run': (run, K.PC), 'fresh': (fresh, K.PC), 'both': (both, K.PC), 'group': (group, K.PC), 'whiff': (whiff, K.PC), 'wheel': (wheel, K.PC), 'phone': (phone, K.SP), 'dead': (dead, K.PC), 'again': (again, K.PC), 'quick': (quick, K.PC), **{'c_'+k: v for k, v in C1.CASES.items() if k not in ('quick', 'again')}}


async def main():
    from playwright.async_api import async_playwright
    C1.HTML[0] = Path(A[0]).read_text(encoding='utf-8'); names = O.get('only', ','.join(k for k in CASES if k != 'quick')).split(','); sem = asyncio.Semaphore(int(O.get('n', 3)))
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=K.ARGS, chromium_sandbox=False)
        if any(not k.startswith('c_') for k in names): await refs(b)
        async def one(k):
            async with sem:
                f, scr = CASES[k]; t = time.time(); ctx = await b.new_context(service_workers='block', **scr); u = User(b, ctx, C1.HTML[0], HOME, k, scr is K.SP); u.home = HOME; C1.HTML[1][k] = C1.HTML[0]; await ctx.route('**/*', K.router(ROOT, patch=lambda _: C1.HTML[1][k]))
                try: await f(u)
                except Exception as e: u.ng.append('試験が止まった：'+repr(e)[:300])
                if u.errs: u.ng.append('例外：'+u.errs[0])
                H = [h for l in u.log for h in l.get('描かれた強攻撃', [])]; W = [w for l in u.log for w in l['振り']]; print(f"{'合格  ' if not u.ng else '不合格'} {k}（{time.time()-t:.0f}秒、強攻撃 {len(H)}回・通常の振り {len(W)}回）"+(f" 改良版とのずれ 中央の最大 {max(h['fix'][0] for h in H if h)}cm" if H else ''), flush=True); [print('     ', x[:230], flush=True) for x in u.ng[:7]]; await ctx.close(); return {'場面': k, '不合格': u.ng, '例外': u.errs, '記録': u.log}
        r = await asyncio.gather(*[one(k) for k in names]); await b.close()
    ng = sum(bool(x['不合格']) for x in r); Path(A[1]).write_text(json.dumps({'html': A[0], '結果': r}, ensure_ascii=False)); print(f'場面 {len(r)-ng}/{len(r)} 合格'); sys.exit(1 if ng else 0)

if __name__ == '__main__': asyncio.run(main())
