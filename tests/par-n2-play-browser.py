#!/usr/bin/env python3
"""PA-R N2-F 緊急修正（2026-12-17）：第二段攻撃の研究版を「ふつうに遊ぶ」操作で確かめる。画面のない Chromium（SwiftShader）。実機ではない。
使い方：source tools/qa/setup.sh; python3 tests/par-n2-play-browser.py

総監督の PC で「B 手首の肘解き」を選んで2段目を出すと「起動できませんでした」の画面になった不具合（09d1f21）の再発を防ぐ。
今までの tests/par-n2-browser.py は F11.hold・tryAttack()・f11Sim() で、決まった刻み（20/30/60/120Hz）で流していた。
このテストは、それを使わない：
- 本物の一時停止の画面（Escape）で A・B・C・D のボタンを押し、「再開」を押す。
- 通常の描画の更新（requestAnimationFrame の frame）のまま、マウスの左クリックで攻撃する。
- 命中・空振り・連打・遅い2回目を、案を何度も切り替えながら行う。
- 2回流す：ブラウザーのふつうの requestAnimationFrame と、約 144Hz の画面のように速く呼ぶ requestAnimationFrame（1コマの時間が短く、揺れる）。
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


BTN = {'parN2CW1P': (7, 'A 現行'), 'parN2B': (10, 'B 手首'), 'parN2Cf': (11, 'C 全身'), 'parN2F': (12, 'D 全身＋手首')}
ORDER = ['parN2CW1P', 'parN2B', 'parN2Cf', 'parN2F', 'parN2B', 'parN2F', 'parN2CW1P', 'parN2Cf', 'parN2F', 'parN2B']
# 例外と致命的な画面を記録する。2段目・手首の肘解き・敵の体力は 4ミリ秒ごとに見る（描画の更新には手を入れない）
WATCH = r"""(()=>{ window.__errs=[]; window.addEventListener('error',e=>{ window.__errs.push(String(e.error&&e.error.stack||e.message).slice(0,600)); });
  window.addEventListener('unhandledrejection',e=>{ window.__errs.push('rejection '+String(e.reason&&e.reason.stack||e.reason).slice(0,600)); });
  window.__seen={};
  setInterval(()=>{ try{ const v=PAR_N2.v, s=window.__seen[v]||(window.__seen[v]={n2:0,fit:0,maxDeg:0}); const id=P.atk&&P.atk.id; if(id==='N2'&&s.last!=='N2') s.n2++; s.last=id;
    const b=pm.par93&&pm.par93.b97; if(b&&b.n2&&b.n2.wristFit&&b.wristFit&&b.wristFit.deg){ s.fit++; s.maxDeg=Math.max(s.maxDeg,Math.abs(b.wristFit.deg)); } }catch(_){} },4);
  return true; })()"""
FAST_RAF = "window.requestAnimationFrame=cb=>setTimeout(()=>cb(performance.now()),7);"  # 約 144Hz の画面（1コマ 7ミリ秒、描く時間しだいで揺れる）
# 敵を目の前（1.9m。空振りの時は 9m）に置いて動けなくし、主人公の体力を戻す。返すのは、敵の方へ向けるクリックの画面の座標
SETUP = r"""((far)=>{ const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead'); if(!e) return null; e.maxHp=e.hp=99999; setState(e,'stun'); e.stunT=999;
  P.hp=P.maxHp||P.hp; P.st=100; const d=far?9:1.9; e.x=P.x+Math.sin(P.facing)*d; e.z=P.z+Math.cos(P.facing)*d; if(e.mesh) e.mesh.position.set(e.x,e.mesh.position.y,e.z);
  // 照準はカーソルの光線と groundPlane（mouseGround）の交点の方向。その平面の上で向きの先の点のうち、画面の内側に映る最初の点を選ぶ
  const y=-groundPlane.constant, scr=a=>{ for(let d=2;d<80;d+=0.5){ const v=new THREE.Vector3(P.x+Math.sin(a)*d,y,P.z+Math.cos(a)*d).project(camera); const sx=(v.x+1)/2*innerWidth, sy=(1-v.y)/2*innerHeight;
    if(v.z<1&&sx>40&&sx<innerWidth-40&&sy>80&&sy<innerHeight-120) return [Math.round(sx),Math.round(sy)]; } return null; };
  return {to:scr(P.facing),hp:e.hp}; })"""


async def state(pg):
    return await ev(pg, "({fatal:!$('fatal').hidden,mode:S.mode,errs:window.__errs.slice(0,3),v:PAR_N2.v})")


async def play(pg, perr, label):
    for k, btn in enumerate(ORDER):
        v, name = BTN[btn]
        tag = f'{label} {k + 1}回目 {name}'
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(250)
        check(await ev(pg, "!$('pause').hidden&&S.mode==='paused'"), f'{tag}：Escape で一時停止の画面が開く')
        await pg.locator('#' + btn).click()
        st = await ev(pg, "({v:PAR_N2.v,st:$('parN2Status').textContent})")
        check(st['v'] == v and name.split()[0] in st['st'], f'{tag}：ボタンで案が切り替わる {st}')
        await pg.locator('#btnResume').click(); await pg.wait_for_timeout(250)
        check(await ev(pg, "S.mode==='playing'&&$('pause').hidden"), f'{tag}：「再開」で遊びに戻る')
        hp0 = None
        for kind in ('命中', '空振り', '連打', '遅い2回目'):
            s = await ev(pg, f"({SETUP})({'true' if kind == '空振り' else 'false'})")
            check(s is not None and s['to'], f'{tag} {kind}：決闘の敵がいて、クリックする所が画面の中にある {s}')
            x, y = s['to']  # 空振りは敵を 9m 先（届かない所）へ置いて、同じく前へ振る
            if kind == '命中':
                hp0 = s['hp']
            top = await ev(pg, f"(document.elementFromPoint({x},{y})||{{}}).id")
            check(top == 'cv', f'{tag} {kind}：クリックする所はゲームの画面 #cv（{top}）')
            await pg.mouse.move(x, y)
            if kind == '連打':
                for _ in range(8):
                    await pg.mouse.click(x, y); await pg.wait_for_timeout(45)
            elif kind == '遅い2回目':
                await pg.mouse.click(x, y); await pg.wait_for_timeout(300); await pg.mouse.click(x, y)
            else:
                await pg.mouse.click(x, y); await pg.wait_for_timeout(110); await pg.mouse.click(x, y)
            await pg.wait_for_timeout(1000)
            if kind == '命中':
                hp1 = await ev(pg, "(enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead')||{}).hp")
                check(hp1 is not None and hp1 < hp0, f'{tag} 命中：敵の体力が減った（{hp0}→{hp1}）')
            r = await state(pg)
            check(not r['fatal'] and r['mode'] == 'playing' and not r['errs'] and not perr,
                  f'{tag} {kind}：例外なし・「起動できませんでした」の画面なし・遊び続けている {r} {perr[:1]}')
    seen = await ev(pg, "JSON.parse(JSON.stringify(window.__seen))")
    for v, name in ((7, 'A'), (10, 'B'), (11, 'C'), (12, 'D')):
        s = seen.get(str(v)) or {}
        check(s.get('n2', 0) >= 4, f'{label} {name}（v{v}）：2段目が出た（{s.get("n2", 0)}回）')
        if v in (10, 12):
            check(s.get('fit', 0) > 0 and s.get('maxDeg', 0) > 5, f'{label} {name}（v{v}）：手首の肘解きが実際に動いた（最大 {s.get("maxDeg")}°）')
        else:
            check(not s.get('fit'), f'{label} {name}（v{v}）：手首の肘解きは動かない')


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=os.environ.get('SHOP_CHROMIUM_SANDBOX') != '0', args=ARGS)
        for label, fast in (('ふつうの描画', False), ('約144Hz の描画', True)):
            ctx, pg, perr = await start(b, ROOT, 1280, 720, 'duel1', preview='par-n2')
            if fast:
                await pg.evaluate(f"()=>{{{FAST_RAF}}}")
            await ev(pg, WATCH)
            check(await ev(pg, "PAR_N2.v===7&&$('parN2Status').textContent.includes('A 現行')"), f'{label}：研究版は A 現行で始まる')
            await play(pg, perr, label)
            await ctx.close()
        await b.close()
    print(f'合格 第二段攻撃の研究版をふつうに遊ぶ（{len(results)}項目。画面のない Chromium・実機ではない）')

asyncio.run(main())
