#!/usr/bin/env python3
"""採用済みの改善版が、実際のゲームの既定になっているかの確かめ（2026-12-12、総監督の追加指示「採用済み改善版のデフォルト化と比較UIの整理」）。
使い方：source tools/qa/setup.sh; python3 tests/par-default-browser.py   （PD_SHOTS=フォルダ で一時停止の画面を撮る）
- 本編（index.html）・通常の試遊版（previews/p3f-defense）・独立検証版（previews/p3f-defense-check）を画面のない Chromium で開く。
- どれも：新しく始める・つづきから（セーブを読む）・ページの読み直しで、PA-R の移動（PAR.on）と採用の速さ（PAR_SPEED.on）が有効。
- 古い比較の設定が残らない：独立検証版で PA-R を切り、1段目の比較を変えてからセーブ→読み直し→つづきから で、既定（PA-R 有効・1段目 A）に戻る。保存の中身に比較の設定が入らない。
- 比較の画面：通常の比較の欄は「1段目の比較」と「通常猿を出し直す」だけ。ほかの切り替えは開発者用の閉じた欄（details#devCmp）の中。
- 実際の動き：独立検証版の平らな場所で、スティック 0.25 の歩きが採用の速さ（約1.505m/s）になる（読み直しの後）。通常の試遊版で鍛えた鉈を持つと PA-R の動き（pm.par93）が動く。
"""
import asyncio, os, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOTS = os.environ.get('PD_SHOTS')
cap = (ROOT / 'tools/qa/pose-capture.py').read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]
fails = []


def check(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg, flush=True)
    if not cond: fails.append(msg)


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()

    async def route(request):
        url = urlsplit(request.request.url)
        if url.path.endswith('/three.min.js'):
            return await request.fulfill(body=three, content_type='application/javascript')
        if url.netloc != 'game.local':
            return await request.abort()
        path = url.path.lstrip('/') or 'index.html'
        file = (ROOT / path).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file():
            return await request.fulfill(status=404, body='')
        if file.suffix == '.html':
            html = file.read_text(encoding='utf-8'); anchor = 'function updateNPCs(dt){'
            return await request.fulfill(body=html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor), content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await browser.new_context(viewport={'width': 1280, 'height': 720})
        await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(600000)
        errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
        ev = lambda s: page.evaluate('(s)=>window.__ev(s)', s)
        flags = "({par:PAR.on,sp:PAR_SPEED.on,bodyE:PAR_BODYE.on,hitE:PAR_HITE.on,atk:ATK_PROTO.on,snd:ATK_PROTO.snd,cp:COMBAT_PROTO.on})"

        async def title(url):
            await page.goto(url, timeout=600000)
            await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'&&$('fatal').hidden\")")

        async def stored():
            return await page.evaluate("()=>{ const o={}; for(let i=0;i<localStorage.length;i++){ const k=localStorage.key(i); o[k]=localStorage.getItem(k); } return o; }")

        # ---- 1. 本編 ----
        await title('http://game.local/index.html')
        await page.evaluate("()=>localStorage.clear()")
        await title('http://game.local/index.html')
        f = await ev(flags); check(f['par'] and f['sp'] and not f['bodyE'] and not f['hitE'] and not f['atk'] and not f['cp'], f'本編・タイトル：PA-R と採用の速さが有効、ほかの試作は無効 {f}')
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode!=='title'\")")
        await page.wait_for_timeout(1500)
        f = await ev(flags); check(f['par'] and f['sp'], f'本編・新しく始める：PA-R と採用の速さが有効 {f}')
        await ev("PAR.on=false; PAR_SPEED.on=false; saveGame(); 0")  # 実行中に切っても保存されない
        st = await stored(); check(not any('PAR' in (v or '') or 'parProto' in (v or '') or 'n1Cmp' in (v or '') for v in st.values()), '本編・保存の中身に比較の設定が入らない')
        await title('http://game.local/index.html')
        f = await ev(flags); check(f['par'] and f['sp'], f'本編・読み直し：PA-R と採用の速さに戻る {f}')
        if await page.locator('#btnContinue').is_visible():
            await page.locator('#btnContinue').click(); await page.wait_for_function("window.__ev(\"S.mode!=='title'\")"); await page.wait_for_timeout(1000)
            f = await ev(flags); check(f['par'] and f['sp'], f'本編・つづきから：PA-R と採用の速さが有効 {f}')
        else:
            check(False, '本編・つづきからのボタンが出ない')

        # ---- 2. 通常の試遊版 ----
        url = 'http://game.local/previews/p3f-defense/index.html'
        await title(url); await page.evaluate("()=>localStorage.clear()"); await title(url)
        ui = await ev("({dev:!!$('devCmp'),n1:!!$('n1Cmp'),par:!!$('parProto')})")
        check(ui == {'dev': False, 'n1': False, 'par': False}, f'通常の試遊版：比較の切り替えは無い {ui}')
        f = await ev(flags); check(f['par'] and f['sp'] and not f['atk'], f'通常の試遊版・タイトル：PA-R と採用の速さが有効 {f}')
        await page.locator('#btnNew').click(); await page.wait_for_function("window.__ev(\"S.mode==='playing'\")"); await page.wait_for_timeout(1500)
        f = await ev(flags); check(f['par'] and f['sp'], f'通常の試遊版・新しく始める {f}')
        act = await ev("(()=>{ P.weapon='nata2'; refreshWeaponMesh(); for(let i=0;i<20;i++) f11Sim(1/60); return {par93:!!pm.par93,classic:!!pm.classic,mount:weaponPivot.parent===pm.armL.userData.hand}; })()")
        check(act['par93'] and act['mount'], f'通常の試遊版：鍛えた鉈を持つと PA-R の動きが動き、鉈は体の右手 {act}')
        await ev("saveGame(); 0"); await title(url)
        await page.locator('#btnContinue').click(); await page.wait_for_function("window.__ev(\"S.mode==='playing'\")"); await page.wait_for_timeout(1000)
        f = await ev(flags); check(f['par'] and f['sp'], f'通常の試遊版・読み直し→つづきから {f}')

        # ---- 3. 独立検証版 ----
        url = 'http://game.local/previews/p3f-defense-check/index.html'
        await title(url); await page.evaluate("()=>localStorage.clear()"); await title(url)
        f = await ev(flags); check(f['par'] and f['sp'] and f['atk'] and f['snd'] == 'C' and not f['bodyE'], f'独立検証版・タイトル：PA-R・採用の速さ（音 案C の比較試作は今までどおり開いた時から有効）{f}')
        await ev("$('shopCheckCase').value='duel1'; 0")
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await page.keyboard.press('Escape'); await page.wait_for_function("window.__ev(\"S.mode==='paused'\")")
        ui = await ev("({open:$('devCmp').open,n1:$('n1Cmp').checkVisibility(),resp:$('combatRespawn').checkVisibility(),hidden:['parProto','parSpeed','hitViz','combatProto','atkProto','atkMove','atkStance','n1Old','audioRec'].filter(id=>$(id)&&!$(id).checkVisibility()).length,lab:$('n1Cmp').textContent})")
        check(ui['open'] is False and ui['n1'] is True and ui['resp'] is True and ui['hidden'] == 9 and 'A（' in ui['lab'], f'独立検証版・一時停止：通常の欄は1段目の比較と出し直しだけ・ほか9つは閉じた開発者用の欄 {ui}')
        if SHOTS:
            Path(SHOTS).mkdir(parents=True, exist_ok=True)
            await page.screenshot(path=f'{SHOTS}/pause-1280-closed.png')
        await page.locator('#n1Cmp').click(); lab = await page.locator('#n1Cmp').inner_text()
        check('F0' in lab and await ev("PAR_BODYE.on&&PAR_BODYE.v===1&&!PAR_HITE.on"), f'1段目の比較：A → F0（E1）{lab}')
        await page.locator('#devCmp > summary').click()
        if SHOTS:
            await page.screenshot(path=f'{SHOTS}/pause-1280-open.png', full_page=True)
        await page.locator('#parSpeed').click(); await page.locator('#parProto').click()  # 速さは PA-R が有効な時だけ押せる
        f = await ev(flags); check(not f['par'], f'開発者用の欄で PA-R を旧仕様に切り替えられる {f}')
        await ev("saveGame(); 0")
        st = await stored(); check(not any('PAR' in (v or '') or 'parProto' in (v or '') or 'n1Cmp' in (v or '') for v in st.values()), '独立検証版・保存の中身に比較の設定が入らない')
        await title(url)
        f = await ev(flags); check(f['par'] and f['sp'] and not f['bodyE'], f'独立検証版・読み直し：PA-R・採用の速さ・1段目 A に戻る {f}')
        await page.locator('#btnContinue').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy\")"); await page.wait_for_timeout(800)
        f = await ev(flags); check(f['par'] and f['sp'] and not f['bodyE'], f'独立検証版・つづきから：既定のまま {f}')
        await page.keyboard.press('Escape'); await page.wait_for_function("window.__ev(\"S.mode==='paused'\")")
        ui = await ev("({open:$('devCmp').open,lab:$('n1Cmp').textContent})")
        check(ui['open'] is False and 'A（' in ui['lab'], f'独立検証版・読み直しの後：開発者用の欄は閉じ、1段目は A {ui}')
        await page.locator('#btnResume').click()
        # 実際の歩きの速さ（独立検証版の決闘の場所。par-speed-browser と同じ平らな地点）
        await ev("window.__proto=true; window.__move=false; window.__site=[18,-25]; 0"); await ev(SETUP)
        spd = await ev("""(()=>{ const e=window.__foe; e.x=P.x+40; e.z=P.z+40; setState(e,'stun'); e.stunT=99; joy.id=99; joy.x=0; joy.y=-.25; P.facing=Math.PI*.5; setCam(P.facing);
          for(let i=0;i<60;i++) f11Sim(1/60); const x0=P.x,z0=P.z; for(let i=0;i<30;i++) f11Sim(1/60); joy.id=null; joy.x=0; joy.y=0; return +(Math.hypot(P.x-x0,P.z-z0)/0.5).toFixed(3); })()""")
        check(abs(spd - 1.505) <= 0.03, f'独立検証版・読み直しの後の歩き（スティック 0.25）：{spd} m/s（採用 1.505）')
        if SHOTS:
            for (w, h, name) in [(390, 844, 'pause-390x844'), (844, 390, 'pause-844x390')]:
                c2 = await browser.new_context(viewport={'width': w, 'height': h}, has_touch=True, is_mobile=True, device_scale_factor=1)
                await c2.route('**/*', route); p2 = await c2.new_page(); p2.set_default_timeout(600000)
                await p2.goto(url, timeout=600000); await p2.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
                await p2.evaluate("()=>window.__ev(\"$('shopCheckCase').value='duel1'; 0\")"); await p2.locator('#btnNew').tap()
                await p2.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy\")")
                await p2.locator('#tbPause').tap(); await p2.wait_for_function("window.__ev(\"S.mode==='paused'\")")
                await p2.screenshot(path=f'{SHOTS}/{name}.png')
                await c2.close()
        check(not errs, f'エラーなし {errs[:2]}')
        await browser.close()
    print('PASS: par-default' if not fails else f'FAILED {len(fails)}')
    sys.exit(1 if fails else 0)

asyncio.run(main())
