#!/usr/bin/env python3
"""生成した防衛試遊版を同一オリジンで開き、PCとタッチでタイトルから各状態を開始する。"""
import asyncio
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
TOWER = 'dist(P.x,P.z,P3F_SITE.tower.x,P3F_SITE.tower.z)<2.5'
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
}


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
                await wait("S.mode==='playing'&&p3fState().encounter==='prep'&&p3fState().damage.left===50")
            assert not errors, (stage, errors)
        await open_title('defense')
        await press(page.locator('#btnContinue'))
        await wait(ready + "&&p3fState()?.encounter==='prep'&&p3cLevel()===2&&SZ.order==='wait'")
        assert not errors, errors
        print(f'合格 {width}×{height}　通常版・11状態・通常版の続き・ページエラー0')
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
