#!/usr/bin/env python3
"""CF-1-H：比較研究版を、利用者と同じ操作（画面のボタン・右クリック・K・左クリック・W キー・スマホの「攻撃」「強攻撃」）だけで動かし、**本当に描かれた物**で確かめる。
①強攻撃の4種が、選んだ版で描かれたか（作り直し＝鉈がずっと体の右手・前の版＝途中で左手へ移る。部品の自己申告とも合うか） ②画面の表示が、描かれた物と合うか ③走りながらの第一段の腰の沈み（KI-20R の入・切） ④命中の停止が一振り1回 ⑤CF-1-F の版の保存を写して使い、元の保存を変えない ⑥倒れて立て直す・ホイール・数字キー・スマホ
頭が c_ の場面は、CF-1 の検査（第一段 F2・第二段 D・第三段 Z・歩き・走り・命中の感じ。基準は元のまま）をそのまま流す。使い方：python3 -B tools/par-cf1h/page.py 調べる.html 出力.json [--only=場面,…] [--n=2]"""
import asyncio, importlib.util, json, math, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; ARGV = sys.argv; A = [a for a in ARGV[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in ARGV[1:] if a.startswith('--')); sys.argv = [ARGV[0], 'x', 'x']
def load(n, p): sp = importlib.util.spec_from_file_location(n, ROOT/p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
Q = load('cf1fcheck', 'tools/par-cf1f/check.py'); L = load('cf1hlab', 'tools/par-cf1h/lab.py'); sys.argv = ARGV; C1, K = Q.C1, Q.K; ev = K.ev; HOME = 'http://game.local/previews/par-cf1h/index.html'; C1.HOME = HOME; URL = [HOME]
NAME = {'new': '作り直し', 'fix': '前の版'}; IDS = ('NH0', 'NH1', 'NH2', 'NH0')
def groups(R):
    G = []; last = None
    for x in R:
        if (x['id'] or '')[:2] == 'NH':
            if last is None or last['id'] != x['id'] or x['t'] < last['t']-1e-6: G.append([])
            G[-1].append(x)
        last = x if x['id'] else None
    return G
class User(K.User if 0 else C1.User):
    async def begin(s, *a, **k): await super().begin(*a, **k); await ev(s.p, L.pose()+'\n;0'); await ev(s.p, '__pose.live();0')
    raw = C1.K.User.texts
    async def texts(s):  # CF-1 の検査が読む形に直す。元の表示も確かめる
        t = await s.raw(); w = C1.WHO[await ev(s.p, '__cf1.mode()')]; n = '作り直し' if await ev(s.p, '__cf1h.on()') else '前の版'
        if t['hud'] and t['hud'].startswith(f'強攻撃：{n}'): t['hud'] = '比較中：'+w+t['hud']
        if t['stat'] and f'強攻撃は {n}' in t['stat'] and f'命中の感じは {w}' in t['stat']: t['stat'] = f'実際に働いているのは {w}。'+t['stat']
        return t
    async def tap(s, label): x = await s.p.evaluate("q=>{ const e=[...document.querySelectorAll('#touch button,#touch div')].find(x=>x.textContent.trim()===q&&x.getBoundingClientRect().width>20); if(!e) return null; const r=e.getBoundingClientRect(); return [r.left+r.width/2,r.top+r.height/2]; }", label); assert x, f'「{label}」のボタンが無い'; await s.p.touchscreen.tap(*x)
    async def light(s): await (s.tap('攻撃') if s.touch else s.p.mouse.click(380, 165))
    async def strong(s, key=False): await (s.tap('強攻撃') if s.touch else s.p.keyboard.press('k') if key else s.p.mouse.click(380, 165, {'button': 'right'}))
    async def heavy(s, want, where, foe='s1', rounds=2):
        bad = []; rows = []; await s.press('ar7_hv_'+want, 'ar7f_'+foe)
        for k, (r, c) in enumerate([(r, c) for r in range(rounds) for c in range(4)]):
            await ev(s.p, '__pose.take();0')
            for _ in range(c): await s.light(); await s.wait(235)
            await s.strong(key=bool(r)); await s.wait(1500); G = groups(json.loads(await ev(s.p, 'JSON.stringify(__pose.take())'))['R'])
            if len(G) != 1 or G[0][0]['id'] != IDS[c]: bad.append(f'通常{c}回の後の強攻撃が {[g[0]["id"] for g in G]}（{IDS[c]} が1回のはず）'); continue
            g = G[0]; far = max(math.dist(x['B']['grip'][:3], x['B']['haL'][:3]) for x in g); part = sum(bool(x['h'] and x['h']['id'] == x['id']) for x in g); stops = 0; on = False
            for a, b in zip(g, g[1:]): z = b['gt']-a['gt'] < 1e-6 and not b['sg']; stops += z and not on; on = z
            hit = g[-1]['n']-g[0]['n']; rows.append({'技': g[0]['id'], 'コマ': len(g), '握りと右手の一番離れた所m': round(far, 3), '部品が描いたコマ': part, '命中': hit, '停止': stops})
            if (far < .2) != (want == 'new') or (part == len(g)) != (want == 'new'): bad.append(f"{g[0]['id']}：{NAME[want]}で描かれていない（握りと右手 {far:.2f}m・部品 {part}/{len(g)}コマ）")
            if any(x['w'] != 'nata2' or not x['vis'] for x in g): bad.append(f"{g[0]['id']}：武器が違う・見えないコマがある")
            if stops > 1: bad.append(f"{g[0]['id']}：停止が {stops}回")
            if foe[0] == 's' and c == r == 0 and not hit: bad.append('単発の強攻撃が当たらない')
            await s.wait(250)
        t = await s.raw(); hud, st = t['hud'] or '', t['stat'] or ''
        if not hud.startswith('強攻撃：'+NAME[want]): bad.append(f'遊ぶ画面の表示が違う：{hud}')
        if f'強攻撃は {NAME[want]}' not in st or f'直前に出た強攻撃は {NAME[want]}' not in st or '命中の感じは C' not in st or '走りの足は ②' not in st: bad.append(f'パネルの表示が違う：{st[:120]}')
        await ev(s.p, '__pose.live();0'); s.log.append({'所': where, '版': want, '敵': foe, '強攻撃': rows, '画面': t, '不合格': sorted(set(bad)), '振り': []}); s.ng += [f'{where}・{NAME[want]}・{foe}：{b}' for b in sorted(set(bad))]
    async def dash(s, on, n=12):  # W で走りながら左クリック。走る長さを少しずつ変えて、走りの足の位置を1周ぶん当てる
        await s.press(f'ar7_ki_{str(on).lower()}', 'ar7f_s1'); await ev(s.p, "window.__o||=__pose.spots().開けた所; 0"); low = []
        for i in range(n):
            await ev(s.p, f'for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); [P.x,P.z]=[__o[0],__o[1]]; P.facing={i*.523:.3f}; setCam(P.facing); 0'); await s.wait(450); await ev(s.p, '__pose.take();0'); await s.p.keyboard.down('w'); await s.wait(620+i*52); await s.light(); await s.wait(260); await s.p.keyboard.up('w'); await s.wait(700)
            R = json.loads(await ev(s.p, 'JSON.stringify(__pose.take())'))['R']; N = [x for x in R if x['id'] == 'N1']; i0 = next((q for q, x in enumerate(R) if x['id'] == 'N1'), None)
            if not N: s.ng.append(f'走り・直し {on}：第一段が出ない'); continue
            low.append([round(min(min(x['B']['hipL'][1], x['B']['hipR'][1]) for x in N), 2), round(math.hypot(R[i0-1]['x']-R[i0-2]['x'], R[i0-1]['z']-R[i0-2]['z']), 3)])
        t = await s.raw(); sink = sum(x[0] < .45 for x in low); w = '入' if on else '切'
        if on and sink: s.ng.append(f'直しが入なのに、{sink}/{len(low)}回沈んだ {low}')
        if not on and not sink: s.ng.append(f'直しが切なのに、1回も沈まない（試験が、沈む走り方になっていない） {low}')
        if min(x[1] for x in low) < .05: s.ng.append(f'走っていない {low}')
        if f'沈みの直し：{w}' not in (t['hud'] or '') or f'（KI-20R）は {w}' not in (t['stat'] or ''): s.ng.append(f'沈みの直しの表示が違う：{t["hud"]}')
        await ev(s.p, '__pose.live();0'); s.log.append({'所': '走りながら', '直し': on, '腰の最低と1コマの移動': low, '振り': [], '画面': t}); print(f'      走りながら第一段・直し {w}：沈み {sink}/{len(low)} {[x[0] for x in low]}', flush=True)
    async def dodged(s, want, rounds=6):  # 回避（スペース・スマホは「回避」）の途中から終わりに、強攻撃を押す。独立審査の指摘：前は、ここだけ旧い動きで出て、表示は「作り直し」のままだった
        await s.press('ar7_hv_'+want, 'ar7f_s1'); bad = []; rows = []
        for i in range(rounds):
            await ev(s.p, '__pose.take();0'); await (s.tap('回避') if s.touch else s.p.keyboard.press(' ')); await s.wait(130+i*70); await s.strong(key=bool(i % 2)); await s.wait(1700); G = groups(json.loads(await ev(s.p, 'JSON.stringify(__pose.take())'))['R'])
            if not G: bad.append(f'回避の {130+i*70}ミリ秒後の強攻撃が出ない'); continue
            g = G[0]; part = sum(bool(x['h'] and x['h']['id'] == x['id']) for x in g); rows.append({'技': g[0]['id'], 'コマ': len(g), '部品が描いたコマ': part}); t = await s.raw()
            if (part == len(g)) != (want == 'new'): bad.append(f'回避の {130+i*70}ミリ秒後の強攻撃：{NAME[want]}で描かれていない（部品 {part}/{len(g)}コマ）')
            if not (t['hud'] or '').startswith('強攻撃：'+NAME[want]): bad.append(f'回避の後の表示が違う：{t["hud"]}')
        await ev(s.p, '__pose.live();0'); s.log.append({'所': '回避の後', '版': want, '強攻撃': rows, '画面': await s.raw(), '振り': [], '不合格': bad}); s.ng += bad
H0 = lambda: C1.HTML[0]
async def fresh(u): await u.open(H0(), URL[0]); await u.begin(case='duel1'); t = await u.raw(); u.ng += [] if (t['hud'] or '').startswith('強攻撃：作り直し・沈みの直し：入') else [f'始めの設定が違う：{t["hud"]}']; await u.heavy('new', '始めてすぐ')
async def both(u): await u.open(H0(), URL[0]); await u.begin(case='duel1'); await u.heavy('fix', '選ぶ', rounds=1); await u.heavy('new', '選ぶ', 's3', rounds=1); await u.heavy('fix', '選ぶ', 's5', rounds=1); await u.heavy('new', '選ぶ', 's5', rounds=1)
async def run(u): await u.open(H0(), URL[0]); await u.begin(case='duel1'); await u.dash(False); await u.dash(True)
async def wheel(u): await u.open(H0(), URL[0]); await u.begin(case='duel1'); await u.p.mouse.move(330, 200); await u.p.mouse.wheel(0, 120); await u.wait(400); await u.p.keyboard.press('1'); await u.wait(300); await u.p.keyboard.press('r'); await u.wait(400); await u.heavy('new', 'ホイール・1・R の後', 's3', rounds=1)
async def dodge(u): await u.open(H0(), URL[0]); await u.begin(case='duel1'); await u.dodged('new'); await u.dodged('fix', 2)
async def phone(u): await u.open(H0(), URL[0]); await u.begin(case='duel1'); await u.heavy('new', 'スマホ縦', rounds=1); await u.heavy('fix', 'スマホ縦', 's3', rounds=1); await u.heavy('new', 'スマホ縦', 's5', rounds=1)
async def dead(u): await u.open(H0(), URL[0]); await u.begin(case='retry'); await u.p.wait_for_timeout(600); await u.click('#btnRetry'); await u.p.wait_for_function("window.__ev(\"S.mode==='playing'&&!P.dead\")"); await u.p.wait_for_timeout(1500); await u.heavy('new', '倒れて立て直した後', rounds=1)
async def live(u): await u.open(H0(), URL[0]); await u.begin(case='duel1'); await u.heavy('new', '動く敵', 'm3', rounds=2); u.ng = [x for x in u.ng if 'が1回のはず' not in x]  # 動く敵には途中で攻撃されるので、回数は見ない
async def again(u):  # CF-1-F の版で遊んだ保存 → この版で「つづきから」→ 読み込み直し → また「つづきから」
    f = (ROOT/'previews/par-cf1f/index.html').read_text(encoding='utf-8'); url = 'http://game.local/previews/par-cf1f/index.html'; C1.HTML[1][u.name] = f; await u.open(f, url); await K.User.begin(u, case='duel1'); await ev(u.p, 'saveGame();0'); a = await u.p.evaluate("()=>localStorage['eiheiji_parCF1F_save']"); assert a; await u.p.close(); C1.HTML[1][u.name] = H0()
    await u.open(H0(), URL[0]); await u.begin('#btnContinue'); await u.heavy('new', 'CF-1-F の保存から', rounds=1); await u.shut(True); await u.click('#btnSave'); await u.p.wait_for_timeout(300); k = await u.p.evaluate("()=>Object.keys(localStorage).filter(k=>!k.startsWith('eiheiji_parCF1H_')&&!k.startsWith('eiheiji_parCF1F_'))"); await u.reload(); await u.begin('#btnContinue'); await u.heavy('new', '読み込み直して、つづきから', 's5', rounds=1)
    if a != await u.p.evaluate("()=>localStorage['eiheiji_parCF1F_save']"): u.ng.append('CF-1-F の版の保存が変わった')
    if k: u.ng.append(f'ほかの保存のキーに触れた：{k}')
CASES = {'fresh': (fresh, K.PC), 'both': (both, K.PC), 'run': (run, K.PC), 'wheel': (wheel, K.PC), 'phone': (phone, K.SP), 'dodge': (dodge, K.PC), 'dodge_sp': (dodge, K.SP), 'dead': (dead, K.PC), 'live': (live, K.PC), 'again': (again, K.PC), **{'c_'+k: v for k, v in C1.CASES.items() if k not in ('quick', 'again')}}
async def main():
    from playwright.async_api import async_playwright
    C1.HTML[0] = Path(A[0]).read_text(encoding='utf-8'); names = O.get('only', ','.join(CASES)).split(','); sem = asyncio.Semaphore(int(O.get('n', 2)))
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=K.ARGS, chromium_sandbox=False)
        async def one(k):
            async with sem:
                f, scr = CASES[k]; t = time.time(); ctx = await b.new_context(service_workers='block', **scr); u = User(b, ctx, H0(), HOME, k, scr is K.SP); u.home = HOME; C1.HTML[1][k] = H0(); await ctx.route('**/*', K.router(ROOT, patch=lambda _: C1.HTML[1][k]))
                try: await f(u)
                except Exception as e: u.ng.append('試験が止まった：'+repr(e)[:300])
                if u.errs: u.ng.append('例外：'+u.errs[0])
                print(f"{'合格  ' if not u.ng else '不合格'} {k}（{time.time()-t:.0f}秒、強攻撃 {sum(len(l.get('強攻撃', [])) for l in u.log)}回・通常の振り {sum(len(l['振り']) for l in u.log)}回）", flush=True); [print('     ', x[:260], flush=True) for x in u.ng[:6]]; await ctx.close(); return {'場面': k, '不合格': u.ng, '例外': u.errs, '記録': u.log}
        r = await asyncio.gather(*[one(k) for k in names]); await b.close()
    ng = sum(bool(x['不合格']) for x in r); Path(A[1]).write_text(json.dumps({'html': A[0], '結果': r}, ensure_ascii=False)); print(f'場面 {len(r)-ng}/{len(r)} 合格'); sys.exit(1 if ng else 0)
if __name__ == '__main__': asyncio.run(main())
