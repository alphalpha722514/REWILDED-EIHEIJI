#!/usr/bin/env python3
"""前庭の小襲撃と本隊の敗北・再挑戦・勝利をPCとタッチで通す。P3F_SHOTS で撮影。"""
import asyncio
import os
from pathlib import Path
import runpy
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
FARM = runpy.run_path(str(ROOT / 'tests/p3e3-farm-browser.py'))


async def scenario(browser, width, height, touch, route, shots):
    context = await browser.new_context(viewport={'width': width, 'height': height},
                                        has_touch=touch, is_mobile=touch)
    await context.route('**/*', route)
    page = await context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))

    async def ev(code):
        return await page.evaluate('s => window.__ev(s)', code)

    async def wait(code):
        await page.wait_for_function('s => window.__ev(s)', arg=code, timeout=180000)

    async def act(label):
        await wait(f"curInter?.label.includes('{label}')")
        if touch:
            await page.locator('#tbAct').tap()
        else:
            await page.keyboard.press('e')
        choice = page.locator('#defenseChoice button').filter(has_text=label)
        if await choice.count():
            if touch:
                await choice.first.tap()
            else:
                await choice.first.click()

    async def shot(tag):
        if shots:
            await page.screenshot(path=str(shots / f'{tag}-{width}x{height}.png'))

    try:
        await page.goto('http://game.local/', timeout=300000)
        await page.locator('#btnNew').click()
        for _ in range(18):
            if await ev("S.mode==='playing'"):
                break
            await page.locator('#dialog').click()
            await page.wait_for_timeout(200)
        await wait("S.mode==='playing'")
        await ev(FARM['BASE'])
        await ev("""prog.chapter2.progress.mutantMet=true; prog.p3.hq.plan=1; prog.p3.hq.beasts=1;
          prog.p3c.lv=2; p3cFac().defense.done=1; prog.p3c.req.trace={r:1,a:1,s:[1,1,1]};
          inv.wood=10; inv.rope=4; inv.trapKit=1;""")
        if not touch:
            await ev("prog.p3c.req.bell={r:1,a:1,s:[1]}")
        await ev("regionTravel('kamishihi',null,{force:true})")
        await wait("REG.cur==='kamishihi'&&!REG.busy&&S.mode==='playing'")
        await ev("""P.x=P3F_SITE.tower.x;P.z=P3F_SITE.tower.z;P.facing=-Math.PI/2;setCam(P.facing);
          window.waveCounts=[];window.waveSpawns=[];window.mainPeaks=[0,0,0];
          const spawn=spawnEnemy;spawnEnemy=function(...args){const e=spawn(...args);
            if(e.mode==='p3f'){waveSpawns.push(e.type);waveCounts.push(enemies.filter(x=>x.mode==='p3f'&&x.state!=='dead').length);}return e;};
          const deploy=p3fDeploy;p3fDeploy=function(b){deploy(b);if(b.main){
            const n=enemies.filter(e=>e.mode==='p3f'&&e.state!=='dead').length+Number(b.loading);
            const w=p3fState().fight.wave;mainPeaks[w]=Math.max(mainPeaks[w],n);
          }};""")
        await wait("pm.g.visible&&P3C.defG.done.visible&&!P3C.defG.cover.visible&&P3C.defG.sections.tower.visible")
        await shot('tower-under')
        await ev("P.x=P3F_SITE.tower.x-5;P.z=P3F_SITE.tower.z;P.facing=Math.PI/2;setCam(P.facing)")
        await wait("P3C.defG.cover.visible")
        await shot('tower-outside')
        await ev("P.x=P3F_SITE.tower.x;P.z=P3F_SITE.tower.z;P.facing=-Math.PI/2;setCam(P.facing)")
        for number, total in [(1, 3), (2, 4)]:
            await act('見張りの報告')
            await wait("p3fState()?.encounter==='prep'&&p3fState().left>0")
            assert '準備' in await ev('objective()[0]')
            await shot(f'prepare-{number}')
            # 既存の休息時計で予告を早送りし、出現・道順・接敵は通常のフレームで進める。
            await ev('waveSpawns.length=0; p3bAdvance(1)')
            await wait('!!p3fBattle')
            assert ('見張りの声' if touch else '半鐘') in await page.locator('#banner').inner_text()
            side = 'left' if number == 1 else 'right'
            await wait(f"p3fBattle?.members.length==={total}&&p3fState().damage.{side}>0")
            assert await ev('waveSpawns.slice()') == ['monkey'] * 3 + (['mutant'] if number == 2 else [])
            assert await ev('Math.max(...waveCounts)') <= total
            await shot(f'raid-{number}')
            # 倒すまでの入力回数には依存させず、本編の被弾・撃破処理を通す。
            await ev("for(const e of p3fBattle.members) damageEnemy(e,10000,'heavy',0,{dot:true})")
            await wait('!p3fBattle')
            assert await ev("enemies.filter(e=>e.mode==='p3f').length") == 0
            await ev(f'P.x=P3F_SITE.{side}.x;P.z=P3F_SITE.{side}.z')
            wood, damage = await ev(f'[inv.wood,p3fState().damage.{side}]')
            await act('左柵' if number == 1 else '右柵')
            await wait(f'p3fState().damage.{side}<{damage}')
            assert await ev('inv.wood') < wood
            assert await ev(f'readSave().chapter2.progress.p3f.damage.{side}===p3fState().damage.{side}')
            await shot(f'repair-{number}')
            await ev('P.x=P3F_SITE.tower.x; P.z=P3F_SITE.tower.z')
        await act('見張りの報告')
        await wait("p3fState().step==='main'&&p3fState().left>0")
        await ev('P.x-=100; p3bAdvance(3);')
        await wait("p3fState().left===0")
        assert await ev("!p3fBattle&&p3fState().encounter==='prep'")
        await ev('P.x=P3F_SITE.tower.x;P.z=P3F_SITE.tower.z')
        await wait("p3fBattle?.main&&p3fState().fight.wave===0")
        # 無防備の入口を実際の敵が攻撃するまで待ち、以後は同じAIの時計を早送りする。
        await wait("p3fState().fight?.gate<P3F_MAIN.gate&&p3fBattle.members.some(e=>e.p3fPastFence&&dist(e.x,e.z,P3F_MAIN.entry.x,P3F_MAIN.entry.z)<=2)")
        await ev("""const e=p3fBattle.members.find(e=>e.p3fPastFence&&dist(e.x,e.z,P3F_MAIN.entry.x,P3F_MAIN.entry.z)<=2);
          for(let i=0;i<1500&&p3fState().fight.gate>0;i++){e.st+=0.05;p3fEnemy(e,0.05)}""")
        await wait("S.mode==='dead'&&p3fState().encounter==='retry'")
        assert '本部入口' in await page.locator('#deadReason').inner_text()
        assert await ev("enemies.filter(e=>e.mode==='p3f').length") == 0
        wear = await ev('p3fState().damage')
        assert wear['left'] + wear['right'] > 0
        if touch:
            await page.locator('#btnRetry').tap()
        else:
            await page.locator('#btnRetry').click()
        await wait("S.mode==='playing'&&!P.dead&&p3fState().encounter==='prep'")
        assert await ev('p3fState().damage') == wear
        # 敗北の代償は体力半分（厳密な値は tests/death-penalty.cjs）。画面の待ち時間の自然回復だけ許す。
        assert await ev('P.hp>=Math.ceil(P.maxHp*0.5)&&P.hp<=Math.ceil(P.maxHp*0.5)+2')
        await ev("waveSpawns.length=0;P.x=P3F_SITE.tower.x;P.z=P3F_SITE.tower.z;p3bAdvance(3)")
        for wave, count in enumerate([3, 4, 4]):
            await wait(f"p3fState().fight?.wave==={wave}&&p3fBattle?.members.length==={count}")
            assert set(await ev('p3fBattle.members.map(e=>e.p3fSide)')) == {'left', 'right'}
            if wave == 1:
                # 敵が前庭に来てから撮る。主人公の足元は見張り台のまま。
                await wait("p3fBattle.members.some(e=>e.climbT>0||e.p3fPastFence)")
                await ev("""const e=p3fBattle.members.find(e=>e.climbT>0||e.p3fPastFence);
                  P.facing=Math.atan2(e.x-P.x,e.z-P.z);setCam(P.facing)""")
                await wait("cam.init&&!P3C.defG.cover.visible&&pm.g.visible")
                await shot('main-wave-2')
            await ev("for(const e of p3fBattle.members) damageEnemy(e,10000,'heavy',0,{dot:true})")
        await wait("!p3fBattle&&p3fState().step==='postwar'")
        assert await ev("readSave().chapter2.progress.p3f.step") == 'postwar'
        assert await ev("enemies.filter(e=>e.mode==='p3f').length") == 0
        assert await ev('mainPeaks') == [3, 4, 4]
        assert await ev('waveSpawns.length') == 11
        assert not errors, errors
        print(f'合格 {width}×{height}　見張り台の下と外・小襲撃2回・修理・本隊突破・再挑戦・3波勝利・同時最大4・戦闘後の敵0・ページエラー0')
    finally:
        await context.close()


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()
    shots = Path(os.environ['P3F_SHOTS']) if os.environ.get('P3F_SHOTS') else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)

    async def route(r):
        url = urlsplit(r.request.url)
        if url.path.endswith('/three.min.js'):
            return await r.fulfill(body=three, content_type='application/javascript')
        if url.netloc == 'game.local':
            if url.path in ('/', '/index.html'):
                return await r.fulfill(body=FARM['HTML'], content_type='text/html; charset=utf-8')
            file = (ROOT / url.path.lstrip('/')).resolve()
            if file.is_relative_to(ROOT) and file.is_file():
                return await r.fulfill(path=str(file))
            return await r.fulfill(status=404, body='')
        await r.abort()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=os.environ.get('SHOP_CHROMIUM_SANDBOX') != '0',
                                            args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        try:
            for width, height, touch in [(1280, 720, False), (390, 844, True)]:
                await scenario(browser, width, height, touch, route, shots)
        finally:
            await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
