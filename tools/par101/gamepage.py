#!/usr/bin/env python3
"""PA-R Phase 1〜2（2026-12-14）の検証の共通部品：独立検証版をブラウザーで開き、「設備とスズキの近くで戦う」（mixed）か決闘（duel1）で始める。
QA 専用で本編に入れない。画面のない Chromium（SwiftShader）。実機ではない。"""
import os
from pathlib import Path
from urllib.parse import urlsplit

ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']


def router(root, preview='p3f-defense-check', patch=None):
    three = Path(os.environ['THREE_JS']).read_bytes()
    root = Path(root).resolve()

    async def route(request):
        url = urlsplit(request.request.url)
        if url.path.endswith('/three.min.js'):
            return await request.fulfill(body=three, content_type='application/javascript')
        if url.netloc != 'game.local':
            return await request.abort()
        file = (root / url.path.lstrip('/')).resolve()
        if not file.is_relative_to(root) or not file.is_file():
            return await request.fulfill(status=404, body='')
        if file.suffix == '.html':
            html = file.read_text(encoding='utf-8'); anchor = 'function updateNPCs(dt){'
            if patch:
                html = patch(html)
            return await request.fulfill(body=html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor, 1), content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))
    return route


async def start(browser, root, w, h, case='mixed', touch=False, preview='p3f-defense-check', patch=None):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, has_touch=touch, is_mobile=touch)
    await ctx.route('**/*', router(root, preview, patch))
    pg = await ctx.new_page(); pg.set_default_timeout(900000)
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    await pg.goto(f'http://game.local/previews/{preview}/index.html', timeout=600000)
    await pg.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'&&$('fatal').hidden\")")
    if case:
        await pg.evaluate(f"()=>window.__ev(\"$('shopCheckCase').value='{case}'; 0\")")
    await pg.locator('#btnNew').click(force=True)
    if case == 'mixed':
        await pg.wait_for_function("window.__ev(\"REG.cur==='kamishihi'&&!REG.busy&&!P3A.busy&&S.mode==='playing'&&szHere()&&enemies.filter(e=>e.mode==='duel'&&!e.removed&&e.state!=='dead').length===2\")")
    else:
        await pg.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy\")")
    return ctx, pg, errors


def ev(pg, s):
    return pg.evaluate('(s)=>window.__ev(s)', s)
