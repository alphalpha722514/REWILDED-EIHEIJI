#!/usr/bin/env python3
"""CF-1：比較研究版を、利用者と同じ操作（画面のボタン・左クリック・ホイール・キー・タッチ）だけで動かし、**本当に描かれた物**で判定する。
①画面が止まっていた時間：描くたびにゲームの時計が進んだか・描かれた刃先が動いたかを見る（部品の自己申告は使わない。自己申告と画面の表示が、それと合うかも見る）
②動き：第一段＝採用版 F2、第二段＝D、第三段＝Z、歩き・走り＝PA-R に、描かれた手・刃先が合うか（tools/par-ar7f/check.py と refs.json をそのまま使う。基準は緩めない）③武器 ④敵の見た目の反応（C だけにある傾き・食い込み）⑤敵の本当の位置は変えていないか（見た目との差が 1.3m 以内・0.3秒で戻る）
使い方：python3 -B tools/par-cf1/check.py 調べる.html 出力.json [--only=場面,…] [--n=3]　公開 URL は public.py"""
import asyncio, json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; ARGV = sys.argv; sys.path.insert(0, str(ROOT/'tools/par-ar7f')); sys.argv = [ARGV[0], 'x', 'x']; import check as K; sys.argv = ARGV
A = [a for a in ARGV[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in ARGV[1:] if a.startswith('--')); ev = K.ev; HOME = 'http://game.local/previews/par-cf1/index.html'
WHO = {'A': 'A（今のまま）', 'B': 'B（停止は一振り1回）', 'C': 'C（B＋敵ごとの反応）'}
# 描くたびの記録：試験の時計・ゲームの時計・技・刃先・命中の数・敵の見た目と本当の位置の差と傾き
REC = """window.__rec=(()=>{ const R=[], O=renderer.render, v=new THREE.Vector3(), U=new THREE.Vector3(), UP=new THREE.Vector3(0,1,0); let hits=0, sw=0, pa=null, dmg=[], hs=0; const D=damageEnemy; damageEnemy=(e,d,k,a,i)=>{ const hp=e.hp, r=D(e,d,k,a,i); if(P.atk&&!i?.sz){ hits++; hs=sw+(P.atk!==pa?1:0); dmg.push([hs,e.id,+(hp-e.hp).toFixed(2),P.atk.id]); } return r; }; let n=0;
  renderer.render=(s,c)=>{ const o=O(s,c); if(s===scene&&c===camera&&S.mode==='playing'){ n++; const a=P.atk; if(a!==pa){ if(a) sw++; pa=a; } let off=0, lean=0; for(const e of enemies) if(!e.removed&&e.m?.g&&dist(e.x,e.z,P.x,P.z)<6){ off=Math.max(off,Math.hypot(e.m.g.position.x-e.x,e.m.g.position.z-e.z)); if(e.state!=='dead'&&e.state!=='broken'&&!(e.poise!=null&&e.poise<e.poiseMax*.3)) lean=Math.max(lean,U.set(0,1,0).applyQuaternion(e.m.g.quaternion).angleTo(UP)); }
      if(weaponMesh) weaponMesh.getWorldPosition(v); const r=[+performance.now().toFixed(3),+S.time.toFixed(6),a?.id||null,sw,hits,+v.x.toFixed(4),+v.y.toFixed(4),+v.z.toFixed(4),+off.toFixed(3),+lean.toFixed(3),P.weapon,+(P.stagger||0).toFixed(3),__cf1.mode(),hs]; if(R.length<30000) R.push(r); } return o; }; return {take:()=>({R:R.splice(0),dmg:dmg.splice(0)})}; })();0"""
LIMIT = .05+1/60+.002  # 1回の停止の上限（秒）：設定の 0.05 と、終わりのコマの端数


def swings(q):  # 描いたコマ → 一振りごとの、止まった時間・回数・命中。命中と停止は、当てた時の振りの分に数える（次の技が同じコマで始まる事がある）
    R, S = q['R'], {}
    for w, e, d, i in q['dmg']: s = S.setdefault(w, {'技': i, '停止秒': 0., '停止回': 0, '命中': 0, '長い停止': 0., '武器': None, '刃も止まった': True, '敵': []}); s['命中'] += 1; s['敵'].append(e)
    on = None; now = 0.
    for a, b in zip(R, R[1:]):
        dt, gt = (b[0]-a[0])/1000, b[1]-a[1]
        for w in (a[3], b[3]):
            if w in S and S[w]['武器'] is None: S[w]['武器'] = b[10]
        o = S.get(b[13])
        if gt < dt*.5 and dt > 0 and b[11] <= 0 and o:
            o['停止秒'] += dt-gt; now = now+dt-gt if on == b[13] else dt-gt
            if on != b[13]: o['停止回'] += 1
            on = b[13]; o['長い停止'] = max(o['長い停止'], now)
            if sum((x-y)**2 for x, y in zip(a[5:8], b[5:8]))**.5 > .002: o['刃も止まった'] = False
        else: on = None
    for s in S.values(): s['停止秒'] = round(s['停止秒'], 4); s['長い停止'] = round(s['長い停止'], 4); s['二重の命中'] = len(s['敵']) != len(set(s.pop('敵')))
    return [s for s in S.values() if s['技'] in ('N1', 'N2', 'N3')]


class User(K.User):
    async def begin(s, *a, **k): await super().begin(*a, **k); await ev(s.p, REC); await ev(s.p, '__rec.take();0')
    async def fight(s, mode, foe, where, moves=False, rounds=2):
        bad, M = [], []; await s.press('ar7_cf_'+mode, 'ar7f_'+foe)
        if moves: M = [m for m in [await s.walk(1300, True), await s.walk(900)] if m]; await s.press('ar7f_'+foe)
        await ev(s.p, '__draw.again();__rec.take();0'); s.px = {}; H, W, Q = [], [], []
        for r in range(rounds): H += await s.hit(9, (300, 350, 420)) if r % 2 == 0 else await s.hit(12, 130); q = json.loads(await ev(s.p, 'JSON.stringify(__rec.take())')); W += swings(q); Q += q['R']
        n = {'s1': 1, 's3': 3, 's5': 5, 's6': 6}.get(foe, 0)
        if not W: bad.append('命中した振りが無い')
        for m in M:
            if m['描かれた動き'] != '改良版PA-R' or min(m['ずれcm'].values()) > .6*max(m['ずれcm'].values()): bad.append(f"{m['動き']}が改良版でない {m['ずれcm']}")
        for i, good in (('N1', '採用版F2'), ('N2', 'D'), ('N3', 'Z')):  # 描かれた動き（AR-7-F と同じ基準・同じ上限）
            L = [h for h in H if h['技'] == i]
            if not L: bad.append(i+' が描かれていない'); continue
            for h in L:
                x = sorted(h['ずれcm'].values()); d = h['混ざり終わった後のずれcm']
                if h['描かれた動き'] != good or x[0] > .6*x[1]: bad.append(f"{i} が「{h['描かれた動き']}」で描かれた（期待 {good}、ずれ {h['ずれcm']}、武器 {h['武器']}）")
                elif h['武器'] != 'nata2': bad.append(f"{i}：武器が {h['武器']}")
                elif d is not None and d > K.LIM[good]: bad.append(f"{i}：基準「{good}」から {d}cm")
            if any(h['帯'] is False for h in L): bad.append(i+'：斬撃の帯が正しく描かれていない')
        for w in W:
            if w['二重の命中']: bad.append(f"{w['技']}：1回の振りで同じ敵に2回当たった")
            if w['武器'] != 'nata2': bad.append(f"武器が {w['武器']}")
            if not w['刃も止まった'] and w['停止秒'] > .03: bad.append(f"{w['技']}：止まっている間に刃が動いた")
            if w['長い停止'] > LIMIT: bad.append(f"{w['技']}：1回の停止が {w['長い停止']}秒")
            if mode != 'A' and (w['停止回'] > 1 or w['停止秒'] > LIMIT): bad.append(f"{w['技']}：{w['命中']}体に当てて、停止が {w['停止回']}回・{w['停止秒']}秒（{mode} は1回・{LIMIT:.3f}秒まで）")
            if w['停止回'] < 1: bad.append(f"{w['技']}：当てたのに止まらない（単体と同じ1回は残すはず）")
        multi = max([w['停止回'] for w in W] or [0]); t = max([w['停止秒'] for w in W] or [0])
        if mode == 'A' and n >= 3 and multi < 3: bad.append(f'A なのに、集団での張り直しが起きていない（停止は最大 {multi}回）')
        lean = [r[9] for r in Q]; off = [r[8] for r in Q]
        if mode == 'C' and max(lean or [0]) < .08: bad.append(f'C なのに、敵の傾きが描かれていない（最大 {max(lean or [0])}）')
        if mode != 'C' and max(lean or [0]) > .02: bad.append(f'{mode} なのに、C の敵の傾きが描かれている（{max(lean)}）')
        if max(off or [0]) > 1.35: bad.append(f'敵の見た目が、本当の位置から {max(off)}m 離れた')
        if off and off[-1] > .02: bad.append(f'敵の見た目が、本当の位置へ戻っていない（{off[-1]}m）')
        if any(r[12] != mode for r in Q): bad.append('部品の状態が、選んだ候補と違う')
        x = await s.texts(); say = json.loads(await ev(s.p, 'JSON.stringify(__cf1.last())'))
        if not (x['hud'] or '').startswith('比較中：'+WHO[mode]): bad.append(f"遊ぶ画面の表示が違う：{x['hud']}")
        if f'実際に働いているのは {WHO[mode]}' not in (x['stat'] or '') or '※' in (x['stat'] or ''): bad.append(f"パネルの表示が違う：{(x['stat'] or '')[:70]}")
        if W and say and abs(say['ms']/1000-W[-1]['停止秒']) > .02: bad.append(f"画面の停止の秒数（{say['ms']/1000:.3f}）が、描かれた停止（{W[-1]['停止秒']}）と合わない")
        s.log.append({'所': where, '候補': mode, '敵': foe, '振り': W, '攻撃': H, '歩き・走り': M, '傾き': max(lean or [0]), '見た目の差m': max(off or [0]), '画面': x, '不合格': sorted(set(bad))}); s.ng += [f'{where}・{mode}・{foe}：{b}' for b in sorted(set(bad))]


async def fresh(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); await u.fight('A', 's5', '始めてすぐ'); await u.fight('B', 's5', '選ぶ'); await u.fight('C', 's5', '選ぶ', True)
async def single(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); [await u.fight(m, 's1', '単体', rounds=1) for m in 'ABC']
async def six(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); [await u.fight(m, 's6', '6体', rounds=1) for m in 'CBA']
async def wheel(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); await u.press('ar7_cf_B'); await u.p.mouse.move(330, 200); await u.p.mouse.wheel(0, 120); await u.wait(400); await u.p.keyboard.press('1'); await u.wait(300); await u.p.keyboard.press('r'); await u.wait(400); await u.fight('B', 's5', 'ホイール・1・R の後', rounds=1); await u.fight('C', 's3', 'ホイール・1・R の後', rounds=1)
async def again(u):  # AR-7-F の版で遊んだ保存 → この版で「つづきから」→ 読み込み直し → また「つづきから」
    f = (ROOT/'previews/par-n3-ar7f/index.html').read_text(encoding='utf-8'); url = 'http://game.local/previews/par-n3-ar7f/index.html'; HTML[1][u.name] = f; await u.open(f, url); await K.User.begin(u, case='duel1'); await ev(u.p, 'saveGame();0'); a = await u.p.evaluate("()=>localStorage['eiheiji_parN3ar7f_save']"); assert a; await u.p.close(); HTML[1][u.name] = HTML[0]
    await u.open(HTML[0], HOME); await u.begin('#btnContinue'); await u.fight('B', 's5', 'AR-7-F の保存から', rounds=1); await u.shut(True); await u.click('#btnSave'); await u.p.wait_for_timeout(300); await u.reload(); await u.begin('#btnContinue'); await u.fight('A', 's3', '読み込み直して、つづきから', rounds=1); await u.fight('C', 's5', '読み込み直して、つづきから', rounds=1)
    if a != await u.p.evaluate("()=>localStorage['eiheiji_parN3ar7f_save']"): u.ng.append('AR-7-F の版の保存が変わった')
async def phone(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); [await u.fight(m, 's5', 'スマホ縦', rounds=1) for m in 'ABC']
async def dead(u): await u.open(HTML[0], HOME); await u.begin(case='retry'); await u.p.wait_for_timeout(600); await u.click('#btnRetry'); await u.p.wait_for_function("window.__ev(\"S.mode==='playing'&&!P.dead\")"); await u.p.wait_for_timeout(1500); [await u.fight(m, 's5', '倒れて立て直した後', rounds=1) for m in 'BA']
async def quick(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); [await u.fight(m, 's5', '短い', rounds=1) for m in 'ABC']
CASES = {'fresh': (fresh, K.PC), 'single': (single, K.PC), 'six': (six, K.PC), 'wheel': (wheel, K.PC), 'again': (again, K.PC), 'phone': (phone, K.SP), 'dead': (dead, K.PC), 'quick': (quick, K.PC)}
HTML = [None, {}]


async def main():
    from playwright.async_api import async_playwright
    HTML[0] = Path(A[0]).read_text(encoding='utf-8'); names = O.get('only', ','.join(k for k in CASES if k != 'quick')).split(','); sem = asyncio.Semaphore(int(O.get('n', 3)))
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=K.ARGS, chromium_sandbox=False)
        async def one(k):
            async with sem:
                f, scr = CASES[k]; t = time.time(); ctx = await b.new_context(service_workers='block', **scr); u = User(b, ctx, HTML[0], HOME, k, scr is K.SP); u.home = HOME; HTML[1][k] = HTML[0]; await ctx.route('**/*', K.router(ROOT, patch=lambda _: HTML[1][k]))
                try: await f(u)
                except Exception as e: u.ng.append('試験が止まった：'+repr(e)[:300])
                if u.errs: u.ng.append('例外：'+u.errs[0])
                W = [w for l in u.log for w in l['振り']]; print(f"{'合格  ' if not u.ng else '不合格'} {k}（{time.time()-t:.0f}秒、振り {len(W)}回）", flush=True); [print('     ', x[:230], flush=True) for x in u.ng[:7]]; await ctx.close(); return {'場面': k, '不合格': u.ng, '例外': u.errs, '記録': u.log}
        r = await asyncio.gather(*[one(k) for k in names]); await b.close()
    ng = sum(bool(x['不合格']) for x in r); Path(A[1]).write_text(json.dumps({'html': A[0], '結果': r}, ensure_ascii=False)); print(f'場面 {len(r)-ng}/{len(r)} 合格'); sys.exit(1 if ng else 0)

if __name__ == '__main__': asyncio.run(main())
