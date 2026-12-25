#!/usr/bin/env python3
"""AR-6：比較研究版（preview.py の出力）を Chromium で開き、画面のボタンから始めて、切り替え・保存のキー・例外を確かめる。使い方：python3 -B tools/par-ar6/preview-check.py Y.html X.html 出力フォルダ"""
import asyncio, json, sys
from pathlib import Path
from play import ARGS, ev, router, SCREENS, ROOT


async def one(b, kind, html, screen, out):
    live = '__ar6Live' if kind == 'Y' else '__ar5Live'; R = {'kind': kind, 'screen': screen, 'errors': []}; ctx = await b.new_context(service_workers='block', **SCREENS[screen]); src = Path(html).read_text(encoding='utf-8')
    await ctx.route('**/*', router(ROOT, patch=lambda _: src)); page = await ctx.new_page(); page.set_default_timeout(200000); page.on('pageerror', lambda e: R['errors'].append(str(e)[:300]))
    await page.add_init_script("localStorage.setItem('eiheiji_vs_beasts_v010','本編の保存の代わり');localStorage.setItem('eiheiji_parN2_x','ほかの試遊版の代わり');")
    await page.goto('http://game.local/index.html'); await page.wait_for_function("window.__ev && window.__ev(\"S.mode==='title' && $('fatal').hidden\")"); await page.wait_for_function("document.getElementById('parN3')")
    R['title'] = await page.evaluate('()=>document.title'); R['titleButtons'] = await page.evaluate("()=>[...document.querySelectorAll('button')].filter(b=>b.getBoundingClientRect().width>20).map(b=>b.textContent.trim().slice(0,30)).slice(0,12)"); await page.screenshot(path=f'{out}/{kind}-{screen}-title.jpg', type='jpeg', quality=80)
    R['clicked'] = await page.evaluate("()=>{ const L=[...document.querySelectorAll('button')].filter(b=>b.getBoundingClientRect().width>20&&!b.disabled), b=L.find(x=>/始/.test(x.textContent))||L[0]; b.click(); return b.textContent.trim().slice(0,30); }")
    await page.wait_for_timeout(2500); R['mode'] = await ev(page, 'S.mode'); R['weapon'] = await ev(page, 'P.weapon'); R['region'] = await ev(page, "REG.cur")
    await ev(page, "(()=>{ dlgQueue.length=0; dlgOnEnd=null; nextDialog(); prog.arms.nata2=WEAPONS.nata2.maxDur; equipArm('nata2'); return 0; })()"); await page.wait_for_timeout(800)
    async def combo(tag):
        n0 = await ev(page, f'{live}.log().length'); ids = []
        for _ in range(9):
            if screen == 'pc': await page.mouse.click(700, 300)
            else: await ev(page, "tryAttack('light',P.facing);0")
            await page.wait_for_timeout(140); ids.append(await ev(page, "P.atk?P.atk.id:null"))
        await page.wait_for_timeout(900); R[tag] = {'技': sorted({i for i in ids if i}), '第三段の部品': await ev(page, f'JSON.stringify({live}.log().slice({n0}).filter(l=>"N3from" in l).length)'), '壊れた': await ev(page, 'pm.skin.skeleton.bones.some(b=>!b.quaternion.toArray().every(isFinite))')}
    await combo('候補'); await ev(page, "togglePause&&togglePause();0") if await ev(page, "typeof togglePause==='function'") else await page.keyboard.press('Escape')
    await page.wait_for_timeout(500); await page.evaluate("document.getElementById('parN3').scrollIntoView({block:'center'})"); await page.wait_for_timeout(200); R['panel'] = await page.evaluate("()=>[...document.querySelectorAll('#parN3 button')].map(b=>b.textContent)"); await page.screenshot(path=f'{out}/{kind}-{screen}-panel.jpg', type='jpeg', quality=85)
    R['link'] = await page.evaluate("()=>document.querySelector('#parN3 a').getAttribute('href')"); R['panelVisible'] = await page.evaluate("()=>{ const r=document.getElementById('n3Sel').getBoundingClientRect(); return r.width>20&&r.height>10&&document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)?.id==='n3Sel'; }")
    await page.click('#n3Sel'); R['after'] = await page.evaluate("()=>document.getElementById('n3Sel').textContent")
    await ev(page, "togglePause&&togglePause();0") if await ev(page, "typeof togglePause==='function'") else await page.keyboard.press('Escape')
    await page.wait_for_timeout(400); await combo('旧'); await ev(page, "saveGame&&saveGame();0") if await ev(page, "typeof saveGame==='function'") else None
    K = await page.evaluate("()=>Object.fromEntries(Object.keys(localStorage).map(k=>[k,String(localStorage[k]).slice(0,20)]))"); R['keys'] = sorted(K); R['本編の保存は無事'] = K.get('eiheiji_vs_beasts_v010') == '本編の保存の代わり'; R['ほかの試遊版は無事'] = K.get('eiheiji_parN2_x') == 'ほかの試遊版の代わり'; await ctx.close(); return R


async def main():
    from playwright.async_api import async_playwright
    out = sys.argv[3]; Path(out).mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); r = [await one(b, k, h, s, out) for k, h, s in (('Y', sys.argv[1], 'pc'), ('X', sys.argv[2], 'pc'), ('Y', sys.argv[1], 'sp'))]; await b.close()
    Path(out, 'check.json').write_text(json.dumps(r, ensure_ascii=False, indent=1)); print(json.dumps(r, ensure_ascii=False, indent=0))

asyncio.run(main())
