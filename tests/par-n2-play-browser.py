#!/usr/bin/env python3
"""PA-R N2-F 緊急修正（2026-12-17）：第二段攻撃の研究版を「ふつうに遊ぶ」操作で確かめる。画面のない Chromium（SwiftShader）。実機ではない。
使い方：source tools/qa/setup.sh; python3 tests/par-n2-play-browser.py

総監督の PC で「B 手首の肘解き」を選んで2段目を出すと「起動できませんでした」の画面になった不具合（09d1f21）の再発を防ぐ。
今までの tests/par-n2-browser.py は F11.hold・tryAttack()・f11Sim() で、決まった刻み（20/30/60/120Hz）で流していた。
このテストは、それを使わない：
- 本物の一時停止の画面で D・L1 と開発者欄の A・B・C・D＋L1 を選び、「再開」を押す。
- 通常の描画の更新のまま、マウスの左クリックまたはタッチの攻撃ボタンで攻撃する。
- 命中・空振り・連打・遅い2回目を、案を何度も切り替えながら行う。
- 2回流す：ブラウザーのふつうの requestAnimationFrame と、7ミリ秒ごとに呼ぶ requestAnimationFrame。
  注意：画面のない Chromium（SwiftShader）は描くのが遅く、実際の1コマはどちらも約 110〜660ミリ秒（中央 約 140〜150）で揺れる。
  本物の 144Hz にはならない（ゲームは長いコマを 0.05秒以下に分けて進める）。決まった 144Hz と揺れる刻みは tests/par-n2-browser.py の §10 で確かめる。
- JavaScript の例外 0・「起動できませんでした」の画面が出ない・遊び続けられる（S.mode が playing）。
- 空回りで合格しないように：2段目が出たこと、命中で敵の体力が減ったこと、B・D では手首の肘解きが実際に動いたことも確かめる。
準備として ev で行うのは、敵を目の前に置いて動けなくすること（体力を多く）と、主人公の体力を戻すことだけ。攻撃・切り替え・再開は本物の入力。
"""
import asyncio, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'par101'))
from gamepage import ARGS, start, ev
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
results = []


def check(ok, msg):
    results.append((bool(ok), msg))
    print(('ok ' if ok else 'NG ') + msg, flush=True)
    if not ok:
        raise SystemExit(f'不合格 {msg}')


BTN = {'parN2CW1P': (7, 'A 現行'), 'parN2B': (10, 'B 手首'), 'parN2Cf': (11, 'C 全身'),
       'parN2F': (12, 'D 比較基準'), 'parN2L1': (13, 'L1 左腕の改良'), 'parN2L1D': (14, 'D＋L1')}
ORDER = ['parN2CW1P', 'parN2F', 'parN2L1', 'parN2B', 'parN2Cf', 'parN2L1D', 'parN2CW1P',
         'parN2F', 'parN2B', 'parN2F', 'parN2CW1P', 'parN2Cf', 'parN2F', 'parN2B', 'parN2L1D', 'parN2L1']
MAIN = ('parN2F', 'parN2L1')
# 例外と致命的な画面を記録する。2段目・手首の肘解き・敵の体力は 4ミリ秒ごとに見る（描画の更新には手を入れない）
WATCH = r"""(()=>{ window.__errs=[]; window.addEventListener('error',e=>{ window.__errs.push(String(e.error&&e.error.stack||e.message).slice(0,600)); });
  window.addEventListener('unhandledrejection',e=>{ window.__errs.push('rejection '+String(e.reason&&e.reason.stack||e.reason).slice(0,600)); });
  window.__seen={}; window.__act={n2:0,n2hit:0};
  const seenOf=v=>window.__seen[v]||(window.__seen[v]={n2:0,n2hit:0,fit:0,maxDeg:0,cross:0});
  // 2026-12-17（Codex 第108回の指摘）：操作ごとにも数える。画面のない Chromium は1コマが長く、時間ごとに見ると2段目を丸ごと見落とすので、
  // P.atk に入る値を見る（読み書きはそのまま通す。ゲームの動きは変えない）
  let atk=P.atk; Object.defineProperty(P,'atk',{configurable:true,enumerable:true,get(){ return atk; },set(v){ if(v&&v.id==='N2'&&(!atk||atk.id!=='N2')){ seenOf(PAR_N2.v).n2++; window.__act.n2++; } atk=v; }});
  let dodge=P.dodge; window.__dodges=0;
  Object.defineProperty(P,'dodge',{configurable:true,enumerable:true,get(){ return dodge; },
    set(v){ if(v&&!dodge) window.__dodges++; dodge=v; }});
  // 敵の体力も、減った時に2段目の間かどうかを数える（SETUP で付ける）
  window.__hookHp=e=>{ if(e.__hpHook) return; e.__hpHook=1; let hp=e.hp; Object.defineProperty(e,'hp',{configurable:true,enumerable:true,get(){ return hp; },set(v){ if(v<hp&&atk&&atk.id==='N2'){ window.__act.n2hit++; seenOf(PAR_N2.v).n2hit++; } hp=v; }}); };
  setInterval(()=>{ try{ const s=seenOf(PAR_N2.v);
    const b=pm.par93&&pm.par93.b97; if(b&&b.n2&&b.n2.wristFit&&b.wristFit&&b.wristFit.deg){ s.fit++; s.maxDeg=Math.max(s.maxDeg,Math.abs(b.wristFit.deg)); if(b.wristFit.t>=b.n2.wristFit.t[3]) s.cross++; } }catch(_){} },4);
  // 描画の1コマの時間（requestAnimationFrame の間隔）を記録する
  window.__dts=[]; let last=performance.now(); const tick=()=>{ const n=performance.now(); window.__dts.push(n-last); last=n; if(window.__dts.length<4000) requestAnimationFrame(tick); }; requestAnimationFrame(tick);
  return true; })()"""
FAST_RAF = "window.requestAnimationFrame=cb=>setTimeout(()=>cb(performance.now()),7);"  # 7ミリ秒ごとに呼ぶ（実際の1コマは描く時間しだい。記録を出す）
# 敵を目の前（1.9m。空振りの時は 9m）に置いて動けなくし、主人公の体力を戻す。返すのは、敵の方へ向けるクリックの画面の座標
SETUP = r"""((far)=>{ const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead'); if(!e) return null; window.__hookHp&&window.__hookHp(e); e.maxHp=e.hp=99999; setState(e,'stun'); e.stunT=999;
  P.hp=P.maxHp||P.hp; P.st=100; const d=far?9:1.9; e.x=P.x+Math.sin(P.facing)*d; e.z=P.z+Math.cos(P.facing)*d; if(e.mesh) e.mesh.position.set(e.x,e.mesh.position.y,e.z);
  // 照準はカーソルの光線と groundPlane（mouseGround）の交点の方向。その平面の上で向きの先の点のうち、画面の内側に映る最初の点を選ぶ
  const y=-groundPlane.constant, scr=a=>{ for(let d=2;d<80;d+=0.5){ const v=new THREE.Vector3(P.x+Math.sin(a)*d,y,P.z+Math.cos(a)*d).project(camera); const sx=(v.x+1)/2*innerWidth, sy=(1-v.y)/2*innerHeight;
    if(v.z<1&&sx>40&&sx<innerWidth-40&&sy>80&&sy<innerHeight-120) return [Math.round(sx),Math.round(sy)]; } return null; };
  return {to:scr(P.facing),hp:e.hp}; })"""


async def state(pg):
    return await ev(pg, "({fatal:!$('fatal').hidden,mode:S.mode,errs:window.__errs.slice(0,3),v:PAR_N2.v})")


async def play(pg, perr, label, touch=False, cdp=None):
    order = list(BTN) if touch else ORDER

    async def button(selector):
        if touch:
            await pg.locator(selector).tap()
        else:
            await pg.locator(selector).click()

    for k, btn in enumerate(order):
        v, name = BTN[btn]
        tag = f'{label} {k + 1}回目 {name}'
        if touch:
            await button('#tbPause')
        else:
            await pg.keyboard.press('Escape')
        await pg.wait_for_timeout(250)
        check(await ev(pg, "!$('pause').hidden&&S.mode==='paused'"), f'{tag}：一時停止の画面が開く')
        if btn not in MAIN and not await ev(pg, "$('parN2DevCmp').open"):
            await button('#parN2DevCmp > summary')
        elif btn in MAIN and await ev(pg, "$('parN2DevCmp').open"):
            await button('#parN2DevCmp > summary')
        await button('#' + btn)
        st = await ev(pg, "({v:PAR_N2.v,st:$('parN2Status').textContent})")
        check(st['v'] == v and name.split()[0] in st['st'], f'{tag}：ボタンで案が切り替わる {st}')
        await button('#btnResume'); await pg.wait_for_timeout(250)
        check(await ev(pg, "S.mode==='playing'&&$('pause').hidden"), f'{tag}：「再開」で遊びに戻る')
        for kind in ('命中', '空振り', '連打', '遅い2回目'):
            s = await ev(pg, f"({SETUP})({'true' if kind == '空振り' else 'false'})")
            check(s is not None and (touch or s['to']), f'{tag} {kind}：決闘の敵と攻撃の入力位置 {s}')
            if touch:
                top = await ev(pg, "(()=>{ const r=$('tbAtk').getBoundingClientRect(); return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.id; })()")
                check(top == 'tbAtk', f'{tag} {kind}：タッチ位置は攻撃ボタン（{top}）')
            else:
                x, y = s['to']
                top = await ev(pg, f"(document.elementFromPoint({x},{y})||{{}}).id")
                check(top == 'cv', f'{tag} {kind}：クリックする所はゲームの画面 #cv（{top}）')
                await pg.mouse.move(x, y)
            before = await ev(pg, "(window.__act.n2=0,window.__act.n2hit=0,PAR_N2_FREEL_STAT.applied)")

            if touch:
                # 2026-12-18（Claude）：locator.tap は押す前に要素の準備を待つので、2回の間が 2段目の受付（0.35秒）を越えることがあった。
                # 攻撃ボタンの中心を本物のタッチで直接たたく（押した時刻をページで記録して、間隔も確かめる）
                bx, by = await ev(pg, "(()=>{ const r=$('tbAtk').getBoundingClientRect(); if(!window.__tapHook){ window.__tapHook=1; window.__taps=[]; $('tbAtk').addEventListener('pointerdown',()=>window.__taps.push(performance.now()),true); } return [r.x+r.width/2,r.y+r.height/2]; })()")
                await ev(pg, "(window.__taps=[],0)")

            async def attack():
                if touch:
                    # 本物のタッチ（CDP の Input.dispatchTouchEvent）。pwshim の touchscreen.tap は1回に約 0.3秒かかり、2段目の受付を越えた
                    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': bx, 'y': by}]})
                    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
                else:
                    await pg.mouse.click(x, y)

            if kind == '連打':
                for _ in range(8):
                    await attack()
                    await pg.wait_for_timeout(45)
            elif touch:
                # 2026-12-18（Claude）：タッチは攻撃ボタンを押したままにする（押している間は、攻撃が終わると次の攻撃が出る＝held.atk）。
                # 画面のない Chromium では1回のタッチを送るのに約 0.3秒かかり、2回たたくと2段目の受付を越えることがあった
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': bx, 'y': by}]})
                await pg.wait_for_timeout(700 if kind == '遅い2回目' else 550)
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
            else:
                await attack()
                await pg.wait_for_timeout(300 if kind == '遅い2回目' else 110)
                await attack()
            await pg.wait_for_timeout(1500)
            if touch:
                taps = await ev(pg, "window.__taps.slice()")
                check(len(taps) >= 1, f'{tag} {kind}：攻撃ボタンが押された（{len(taps)}回。{"押したまま" if kind != "連打" else "連打"}）')
            act = await ev(pg, "({n2:window.__act.n2,n2hit:window.__act.n2hit})")
            applied = await ev(pg, "PAR_N2_FREEL_STAT.applied") - before
            check((applied > 0 if v in (13, 14) else applied == 0), f'{tag} {kind}：L1 の実適用コマ {applied}')
            hp1 = await ev(pg, "(enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead')||{}).hp")
            check(act['n2'] >= 1, f'{tag} {kind}：この操作で2段目が出た（{act["n2"]}回）')
            if kind == '空振り':
                check(hp1 == s['hp'] and act['n2hit'] == 0, f'{tag} 空振り：敵の体力は減らない（{s["hp"]}→{hp1}）')
            else:
                # 1段目の当たりで敵が押されたり、画面のない Chromium の1コマが長かったりして、2段目だけ外れることがある（例外とは関係ない）。
                # 操作ごとには体力が減ったこと（どの段でも）を見て、2段目が当たったことは案ごとにまとめて見る（下）
                check(hp1 is not None and hp1 < s['hp'], f'{tag} {kind}：敵の体力が減った（{s["hp"]}→{hp1}・2段目の間に減った回数 {act["n2hit"]}）')
            r = await state(pg)
            check(not r['fatal'] and r['mode'] == 'playing' and not r['errs'] and not perr,
                  f'{tag} {kind}：例外なし・「起動できませんでした」の画面なし・遊び続けている {r} {perr[:1]}')
        if v in (13, 14):
            # 描画の速さで押す時刻が揺れるため、回避入力が受理されたことは状態への書き込みで確認する。
            before = await ev(pg, 'window.__dodges')
            await attack()
            await pg.wait_for_timeout(110)
            await attack()
            if touch:
                await button('#tbDodge')
            else:
                await pg.keyboard.press('Space')
            await pg.wait_for_timeout(1200)
            check(await ev(pg, 'window.__dodges') > before, f'{tag}：ゲーム入力で回避を開始')
            if not touch:
                start = await ev(pg, '[P.x,P.z]')
                await attack()
                await pg.wait_for_timeout(110)
                await attack()
                await pg.keyboard.down('w')
                try:
                    await pg.wait_for_timeout(1000)
                finally:
                    await pg.keyboard.up('w')
                point = await ev(pg, '[P.x,P.z]')
                check(sum((a-b)**2 for a,b in zip(start,point)) > .35**2, f'{tag}：攻撃後に移動入力で歩き出す')
            r = await state(pg)
            check(not r['fatal'] and r['mode'] == 'playing' and not r['errs'] and not perr,
                  f'{tag}：回避・移動の後も例外なし・#fatal なし {r} {perr[:1]}')
    seen = await ev(pg, "JSON.parse(JSON.stringify(window.__seen))")
    dts = await ev(pg, "(()=>{ const d=window.__dts.slice(20).sort((a,b)=>a-b); return d.length?{n:d.length,med:+d[d.length>>1].toFixed(1),p90:+d[Math.floor(d.length*.9)].toFixed(1),max:+d[d.length-1].toFixed(1),min:+d[0].toFixed(1)}:null; })()")
    print(f'記録 {label}：描画の1コマの時間（ミリ秒）{dts}・肘を回したまま 0.30秒を越えたのを見たコマ B {(seen.get("10") or {}).get("cross")}・D {(seen.get("12") or {}).get("cross")}（4ミリ秒ごとに見た数。合否には使わない）', flush=True)
    for v, name in ((7, 'A'), (10, 'B'), (11, 'C'), (12, 'D'), (13, 'L1'), (14, 'D＋L1')):
        s = seen.get(str(v)) or {}
        check(s.get('n2', 0) >= (4 if touch else 8), f'{label} {name}（v{v}）：2段目が出た（{s.get("n2", 0)}回）')
        # タッチの回は案ごとに4つの操作だけで、送るのに約 0.3秒かかり押す間が 0.6〜0.8秒になるので、2段目は1段目で押された敵に届かないことがある。記録だけにする（マウスの2回は必須のまま）
        check(touch or s.get('n2hit', 0) >= 1, f'{label} {name}（v{v}）：2段目が当たった（{s.get("n2hit", 0)}回{"・タッチの回は記録だけ" if touch else ""}）')
        if v in (10, 12) or (v == 14 and not touch):
            check(s.get('fit', 0) > 0 and s.get('maxDeg', 0) > 5, f'{label} {name}（v{v}）：手首の肘解きが実際に動いた（最大 {s.get("maxDeg")}°）')
        elif v not in (10, 12, 14):
            check(not s.get('fit'), f'{label} {name}（v{v}）：手首の肘解きは動かない')


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=os.environ.get('SHOP_CHROMIUM_SANDBOX') != '0', args=ARGS)
        for label, fast in (('ふつうの描画', False), ('速く呼ぶ描画', True)):
            ctx, pg, perr = await start(b, ROOT, 1280, 720, 'duel1', preview='par-n2')
            if fast:
                await pg.evaluate(f"()=>{{{FAST_RAF}}}")
            await ev(pg, WATCH)
            check(await ev(pg, "PAR_N2.v===12&&$('parN2Status').textContent.includes('D 比較基準')"), f'{label}：研究版は D 比較基準で始まる')
            await play(pg, perr, label)
            await ctx.close()
        ctx, pg, perr = await start(b, ROOT, 844, 390, 'duel1', touch=True, preview='par-n2')
        await ev(pg, '(enableTouch(), true)')
        await ev(pg, WATCH)
        await play(pg, perr, 'タッチ横画面', touch=True, cdp=await ctx.new_cdp_session(pg))
        await ctx.close()
        await b.close()
    print(f'合格 第二段攻撃の研究版をふつうに遊ぶ（{len(results)}項目。画面のない Chromium・実機ではない）')

asyncio.run(main())
