#!/usr/bin/env python3
"""生成した防衛試遊版を同一オリジンで開き、PCとタッチでタイトルから各状態を開始する。"""
import asyncio
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
TOWER = 'dist(P.x,P.z,P3F_SITE.tower.x,P3F_SITE.tower.z)<2.5'
COMPLETE = ("p3fState()?.step==='main'&&p3fState().encounter==='none'&&p3fState().trap==='armed'&&!p3fCanReport(p3fState())"
            "&&p3cLevel()===3&&['housing','defense','farm','garage','haul','works','storage','workshop'].every(p3cDone)"
            "&&f10Phase()==='day'&&dist(P.x,P.z,P3F_MAIN.entry.x,P3F_MAIN.entry.z)<4")
CASES = {
    'legacy': "!Object.hasOwn(readSave().chapter2.progress,'p3f')&&p3fCanReport()&&" + TOWER,
    'small': "p3fState()?.step==='small1'&&p3fCanReport(p3fState())&&" + TOWER,
    'prep': "p3fState()?.step==='main'&&p3fState().left>0&&p3fState().left<=1.5*P3B.hour",
    'wave1': "p3fBattle?.main&&p3fState().fight.wave===0&&p3fBattle.members.length>0",
    'wave3': "p3fBattle?.main&&p3fState().fight.wave===2&&p3fState().fight.kills.filter(Boolean).length===8&&p3fBattle.members.length>0",
    'retry': "S.mode==='dead'&&p3fState()?.encounter==='retry'&&!$('dead').hidden",
    'postwar': "p3fState()?.step==='postwar'&&curInter?.label.includes('無事')",
    'council': "p3fState()?.step==='council'&&P3A.inId==='hq'&&p3cSzNear()&&curInter?.label.includes('話を続ける')",
    'counter': "p3fState()?.step==='counter'&&journalRecords().some(r=>r.id==='base:counter')",
    'steel': "p3cLevel()===3&&inv.steel===2&&p3fCanReinforce('left',p3fState())&&curInter?.label.includes('左柵')",
    'absent': "p3fState()?.step==='council'&&P3A.inId==='hq'&&!szHere()&&curInter?.label.includes('話を続ける')",
    'duel1': "!szHere()&&p3fState()?.step==='main'&&!p3fCanReport(p3fState())&&enemies.filter(e=>e.mode==='duel'&&!e.removed&&e.state!=='dead').length===1",
    'duel2': "!szHere()&&p3fState()?.step==='main'&&!p3fCanReport(p3fState())&&enemies.filter(e=>e.mode==='duel'&&!e.removed&&e.state!=='dead').length===2",
    'mixed': "szHere()&&SZ.order==='follow'&&p3fState()?.step==='main'&&!p3fCanReport(p3fState())&&p3fState().damage.left>0&&enemies.filter(e=>e.mode==='duel'&&!e.removed&&e.state!=='dead').length===2",
    'complete': COMPLETE + "&&!p3fState().reinforced.left&&!p3fState().reinforced.right",
    'complete-steel': COMPLETE + "&&p3fState().reinforced.left&&p3fState().reinforced.right",
}
# 拠点の中（本部入口の前）で起きた・残った敵がいない・体力は半分
BASE_SPOT = ("dist(P.x,P.z,P3F_MAIN.entry.x,P3F_MAIN.entry.z)<8&&dist(P.x,P.z,REG.live.arrival.x,REG.live.arrival.z)>30"
             "&&!p3fBattle&&!enemies.some(e=>e.mode==='p3f'&&!e.removed&&e.state!=='dead')&&P.hp===Math.ceil(P.maxHp*0.5)")
SHOTS = os.environ.get('P3F_SHOTS')


async def scenario(browser, route, width, height, touch):
    context = await browser.new_context(viewport={'width': width, 'height': height},
                                        has_touch=touch, is_mobile=touch)
    await context.route('**/*', route)
    page = await context.new_page()
    page.set_default_timeout(180000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))

    async def press(locator):
        if touch:
            await locator.tap()
        else:
            await locator.click()

    async def wait(expr):
        await page.wait_for_function('s => window.__ev?.(s)', arg=expr)

    async def act():
        if touch:
            await press(page.locator('#tbAct'))
        else:
            await page.keyboard.press('e')

    async def open_title(variant):
        await page.goto(f'http://game.local/previews/p3f-{variant}/index.html', timeout=300000)
        await wait("S.mode==='title'&&$('fatal').hidden")

    ready = "REG.cur==='kamishihi'&&!REG.busy&&!P3A.busy&&p3fEligible()"
    try:
        await open_title('defense')
        await press(page.locator('#btnNew'))
        await wait(ready + "&&p3fState()?.step==='main'&&p3fState().encounter==='none'&&curInter?.label.includes('見張りの報告')")
        await act()
        choice = page.locator('#defenseChoice button').filter(has_text='見張りの報告')
        if await choice.count():
            await press(choice.first)
        await wait("p3fState().encounter==='prep'&&p3fState().left>2.9*P3B.hour&&inv.steel===0")
        if touch:
            await press(page.locator('#tbPause'))
        else:
            await page.keyboard.press('Escape')
        await press(page.locator('#shopPreviewSuzuki'))
        await wait("readSave().suzuki.order==='wait'")
        clock = page.locator('#shopPreviewTime')
        old_time = await clock.inner_text()
        await press(clock)
        assert await clock.inner_text() != old_time
        await press(page.locator('#btnResume'))
        await open_title('defense-check')
        assert await page.locator('#btnContinue').is_hidden()
        selector = page.locator('#shopCheckCase')
        assert set(await selector.locator('option').evaluate_all('(opts)=>opts.map(o=>o.value)')) == set(CASES)
        for stage, condition in CASES.items():
            # 同じオリジンで前の試遊セーブがある状態からも、新しい状態を選び直す。
            if stage != 'legacy':
                await open_title('defense-check')
            await press(selector)
            await page.keyboard.press('Escape')
            await selector.select_option(stage)
            assert await selector.input_value() == stage
            await press(page.locator('#btnNew'))
            await wait(f"({ready})&&({condition})")
            await wait("readSave().v===1&&$('fatal').hidden")
            if stage in ('absent', 'council'):
                await act()
                await wait("S.mode==='dialog'")
                assert await page.locator('#dlgName').inner_text() == ('澄江' if stage == 'absent' else 'スズキ')
            if stage == 'retry':
                await press(page.locator('#btnRetry'))
                await wait("S.mode==='playing'&&p3fState().encounter==='prep'&&p3fState().damage.left===50&&" + BASE_SPOT)
            if stage == 'wave1':
                # 主人公の体力0と本部入口の守り0が同じ時に起きても、敗北と代償は1回だけ。
                await wait("p3fBattle?.members.length>0")
                before = await page.evaluate("()=>window.__ev(\"JSON.stringify({d:stats.deaths,f:P.full,w:P.dur})\")")
                await page.evaluate("()=>window.__ev(\"P.hp=0;p3fState().fight.gate=0;playerDie('hp');playerDie('p3fGate');p3fTick(0)\")")
                await wait("S.mode==='dead'&&p3fState().encounter==='retry'&&!$('dead').hidden")
                await press(page.locator('#btnRetry'))
                await wait("S.mode==='playing'&&p3fState().encounter==='prep'&&" + BASE_SPOT)
                import json as _json
                b = _json.loads(before)
                after = _json.loads(await page.evaluate("()=>window.__ev(\"JSON.stringify({d:stats.deaths,f:P.full,w:P.dur})\")"))
                assert after['d'] == b['d'] + 1, (b, after)
                # 満腹は時間でも少し減る。代償の −25 が1回だけ（2回なら −50）であることを確かめる。
                assert max(15, b['f'] - 26.5) <= after['f'] <= max(15, b['f'] - 25), (b, after)
                assert abs(after['w'] - (b['w'] - await page.evaluate("()=>window.__ev(\"WEAPONS[P.weapon].maxDur*0.25\")"))) < 0.01, (b, after)
                await page.reload()
                await wait("S.mode==='title'&&$('fatal').hidden")
                await press(page.locator('#btnContinue'))
                await wait(f"({ready})&&p3fState()?.encounter==='prep'&&dist(P.x,P.z,P3F_MAIN.entry.x,P3F_MAIN.entry.z)<8&&!enemies.some(e=>e.mode==='p3f'&&!e.removed&&e.state!=='dead')")
            if stage in ('duel1', 'duel2'):
                if touch:
                    await press(page.locator('#tbPause'))
                else:
                    await page.keyboard.press('Escape')
                await press(page.locator('#devCmp > summary'))  # 2026-12-12：比較の切り替えは開発者用の閉じた欄へ移した
                toggle = page.locator('#combatProto')
                assert '現行' in await toggle.inner_text()
                await press(toggle)
                assert '比較試作' in await toggle.inner_text()
                await wait("COMBAT_PROTO.on===true")
                atk = page.locator('#atkProto')
                assert '比較試作' in await atk.inner_text()  # 2026-12-05 から独立検証版は推薦版で始まる
                await wait("ATK_PROTO.on===true")
                await press(page.locator('#combatRespawn'))
                await press(page.locator('#btnResume'))
                await wait("S.mode==='playing'&&enemies.filter(e=>e.mode==='duel'&&!e.removed&&e.state!=='dead').length===" + ('2' if stage == 'duel2' else '1'))
                # 比較試作：空振りすると、その場で止まる隙（recover）が生まれる
                await page.evaluate("()=>window.__ev(\"const e=enemies.find(e=>e.mode==='duel'&&!e.removed);P.x=e.x+6;P.z=e.z;setState(e,'wind');\")")
                await wait("enemies.some(e=>e.mode==='duel'&&e.state==='recover')||COMBAT_PROTO.whiffs>0")
                # 鉈の一撃の試作：当たった瞬間の体の弾み（見た目）が出て、1回の振りで1回だけ当たる
                await page.evaluate("()=>window.__ev(\"const e=enemies.find(e=>e.mode==='duel'&&!e.removed&&e.state!=='dead');setState(e,'stun');e.stunT=5;P.x=e.x-1.6;P.z=e.z;P.facing=Math.PI/2;window.__hp0=e.hp;tryAttack('light',P.facing);\")")
                await wait("enemies.some(e=>e.mode==='duel'&&e.pk>0)||enemies.some(e=>e.mode==='duel'&&e.hp<window.__hp0)")
                await wait("!P.atk")
                assert await page.evaluate("()=>window.__ev(\"enemies.filter(e=>e.mode==='duel'&&e.hp<window.__hp0).length<=1\")")
                await page.evaluate("()=>window.__ev(\"COMBAT_PROTO.on=false;ATK_PROTO.on=false\")")
            if stage in ('complete', 'complete-steel') and SHOTS:
                await page.wait_for_timeout(1500)
                await page.screenshot(path=f'{SHOTS}/{stage}-{width}x{height}.png')
            assert not errors, (stage, errors)
        await open_title('defense')
        await press(page.locator('#btnContinue'))
        await wait(ready + "&&p3fState()?.encounter==='prep'&&p3cLevel()===2&&SZ.order==='wait'")
        assert not errors, errors
        print(f'合格 {width}×{height}　通常版・15状態（戦闘の比較・施設完成を含む）・拠点の中で起きる・敗北は1回だけ・通常版の続き・ページエラー0')
    finally:
        await context.close()


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()

    async def route(request):
        url = urlsplit(request.request.url)
        if url.path.endswith('/three.min.js'):
            return await request.fulfill(body=three, content_type='application/javascript')
        if url.netloc != 'game.local':
            return await request.abort()
        file = (ROOT / url.path.lstrip('/')).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file():
            return await request.fulfill(status=404, body='')
        if file.suffix == '.html':
            html = file.read_text(encoding='utf-8')
            anchor = 'function updateNPCs(dt){'
            assert html.count(anchor) == 1
            html = html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor)
            return await request.fulfill(body=html, content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=os.environ.get('SHOP_CHROMIUM_SANDBOX') != '0',
                                            args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        try:
            for width, height, touch in [(1280, 720, False), (390, 844, True)]:
                await scenario(browser, route, width, height, touch)
        finally:
            await browser.close()


if __name__ == '__main__':
    asyncio.run(main())
