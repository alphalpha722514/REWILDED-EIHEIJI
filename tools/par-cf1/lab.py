#!/usr/bin/env python3
"""CF-1：集団戦の停止の原因を調べる計測。試遊版の HTML をそのまま開き（本物の画面・操作で始めた後）、lab.js で1コマずつ進める。
使い方：python3 -B tools/par-cf1/lab.py 調べる.html 出力.json 組み合わせ名 [--opt=…]。組み合わせ：matrix（敵 0〜6体 × 並べ方 × 段 × 更新の速さ × 設定）ほか、下の PLANS"""
import asyncio, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT/'tools/par101')); from gamepage import ARGS, ev, router
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')); LAB = (HERE/'lab.js').read_text(encoding='utf-8'); RUN = (HERE/'run.js').read_text(encoding='utf-8')


async def page(b, html, name='par-n3-ar7f', view=(640, 400), dsf=.4, touch=False, clean=True):
    ctx = await b.new_context(service_workers='block', viewport={'width': view[0], 'height': view[1]}, device_scale_factor=dsf, **({'is_mobile': True, 'has_touch': True} if touch else {})); await ctx.route('**/*', router(ROOT, patch=lambda _: html)); p = await ctx.new_page(); p.set_default_timeout(150000); p.errs = []; p.on('pageerror', lambda e: p.errs.append(str(e)[:200]))
    await p.goto(f'http://game.local/previews/{name}/index.html', timeout=150000); await p.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'&&$('fatal').hidden\")"); await p.wait_for_timeout(500)
    await p.evaluate("()=>{ const q=document.getElementById('shopCheckCase'); q.value='duel1'; q.dispatchEvent(new Event('change',{bubbles:true})); document.getElementById('btnNew').click(); }"); await p.wait_for_function("window.__ev(\"S.mode==='playing'\")"); await p.wait_for_timeout(1500)
    if O.get('inject'): await ev(p, Path(O['inject']).read_text(encoding='utf-8')+'\n;0')
    if clean: await ev(p, LAB+'\n;'+RUN+'\n;0'); await ev(p, '__lab.start();0'); await p.wait_for_timeout(400)  # 本編の次のコマの予約を受け取るまで待つ
    return ctx, p


async def main():
    from playwright.async_api import async_playwright
    html = Path(A[0]).read_text(encoding='utf-8'); name = O.get('page', 'par-n3-ar7f'); par = int(O.get('n', 4))
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        async def one(k):
            ctx, p = await page(b, html, name); jobs = json.loads(await ev(p, f"JSON.stringify(__run.plan({json.dumps(A[2])},{json.dumps(O.get('opt', ''))}))")); mine = [{**j, 'mode': O['mode']} if 'mode' in O else j for j in jobs[k::par]]; out = []
            for j in mine: out.append(json.loads(await ev(p, f'JSON.stringify(__run.go({json.dumps(j)}))')))
            e = p.errs; await ctx.close(); return out, e
        R = await asyncio.gather(*[one(k) for k in range(par)]); await b.close()
    rows = [x for r, _ in R for x in r]; errs = [x for _, e in R for x in e]; Path(A[1]).write_text(json.dumps({'html': A[0], 'plan': A[2], '例外': errs, '結果': rows}, ensure_ascii=False)); print(len(rows), '件', '例外', errs[:3])

if __name__ == '__main__': asyncio.run(main())
