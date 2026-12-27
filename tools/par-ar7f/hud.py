#!/usr/bin/env python3
"""AR-7-F：遊んでいる画面の「比較中／切り替え待ち／比較できません」の表示が、画面の大きさ9種類で、ほかの表示・ボタンと重ならず、画面の中に収まるか。使い方：python3 -B tools/par-ar7f/hud.py 調べる.html [画像のフォルダ]"""
import asyncio, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT/'tools/par101')); from gamepage import ARGS, ev, router
SIZES = [(1280, 720, 0), (1920, 1080, 0), (1366, 768, 0), (1024, 600, 0), (390, 844, 1), (360, 640, 1), (430, 932, 1), (844, 390, 1), (820, 1180, 1)]
RECT = """()=>{ const h=document.getElementById('ar7Hud').getBoundingClientRect(), hit=[], ok=e=>{ const c=getComputedStyle(e), b=e.getBoundingClientRect(); return b.width>4&&b.height>4&&c.visibility!=='hidden'&&c.opacity!=='0'&&!e.closest('[hidden]'); }; for(const e of [...['stats','notice','objective','res','coreBar','bossBar','mini','help','items','prompt'].map(i=>document.getElementById(i)).filter(Boolean),...document.querySelectorAll('#touch button')]) if(ok(e)){ const b=e.getBoundingClientRect(); if(h.left<b.right-1&&b.left<h.right-1&&h.top<b.bottom-1&&b.top<h.bottom-1) hit.push(e.id||e.textContent.trim()); } return [document.getElementById('ar7HudT').textContent.slice(0,40),[h.left,h.top,h.width,h.height].map(Math.round),hit,h.left>=0&&h.top>=0&&h.right<=innerWidth&&h.bottom<=innerHeight]; }"""


async def main():
    from playwright.async_api import async_playwright
    html = Path(sys.argv[1]).read_text(encoding='utf-8'); bad = 0; sem = asyncio.Semaphore(3)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        async def one(w, h, t):
            async with sem:
                ctx = await b.new_context(service_workers='block', viewport={'width': w, 'height': h}, device_scale_factor=.5, **({'is_mobile': True, 'has_touch': True} if t else {})); await ctx.route('**/*', router(ROOT, patch=lambda _: html)); p = await ctx.new_page(); p.set_default_timeout(150000); await p.goto('http://game.local/previews/par-n3-ar7f/index.html', timeout=150000); await p.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'&&$('fatal').hidden\")"); await p.wait_for_function("document.getElementById('ar7Panel')"); await p.wait_for_timeout(300); await p.evaluate("()=>document.getElementById('btnNew').click()"); await p.wait_for_function("window.__ev(\"S.mode==='playing'\")"); await p.wait_for_timeout(2500); r = [await p.evaluate(RECT)]
                await ev(p, "(()=>{ __ar7Preview.lock().on=false; equipArm('nata1'); })();0"); await p.wait_for_timeout(700); r.append(await p.evaluate(RECT))
                if len(sys.argv) > 2: Path(sys.argv[2]).mkdir(parents=True, exist_ok=True); await p.screenshot(path=f'{sys.argv[2]}/hud-{w}x{h}.jpg', type='jpeg', quality=80)
                await ctx.close(); return (w, h), r
        for s, r in await asyncio.gather(*[one(*z) for z in SIZES]):
            for x in r: ok = not x[2] and x[3]; bad += not ok; print('合格  ' if ok else '不合格', s, x)
        await b.close()
    print('全部合格' if not bad else f'不合格 {bad}'); sys.exit(bool(bad))

asyncio.run(main())
