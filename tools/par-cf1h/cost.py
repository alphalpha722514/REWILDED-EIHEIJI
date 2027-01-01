#!/usr/bin/env python3
"""CF-1-H：主人公の姿を作る計算（animatePlayer）の、1コマの時間。今の版と作り直しで比べる（画面のない Chromium。実機の重さではない）。使い方：python3 -B tools/par-cf1h/cost.py"""
import asyncio, json, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.argv = ['x', 'x', 'x']; import lab as L, judge as C
JS = "{ const f=document.createElement('iframe'); document.body.appendChild(f); const N=f.contentWindow.performance, A=animatePlayer; window.__ct={}; animatePlayer=(...x)=>{ const a=N.now(), r=A(...x), k=P.atk?.id||'ほか'; (__ct[k]=__ct[k]||[]).push(N.now()-a); return r; }; } 0"
async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=L.K.J.ARGS, chromium_sandbox=False); ctx, p, at = await L.K.open_page(b, L.parts()); await L.ev(p, JS)
        for m in ('old', 'new', 'old', 'new'):
            await L.ev(p, L.SET(m+'+')); await L.ev(p, 'window.__ct={};0')
            for _ in range(4):
                for k in C.MV: await L.ev(p, f"__pose.go({json.dumps({**C.seq(k), 'at': [*at['開けた所']]})});0")
            r = json.loads(await L.ev(p, 'JSON.stringify(__ct)')); q = lambda v, x: sorted(v)[min(len(v)-1, int(len(v)*x))]
            print({'old': '今の版', 'new': '作り直し'}[m], {k: f'中央 {q(v, .5):.2f}・95% {q(v, .95):.2f}・最大 {max(v):.2f} ms（{len(v)}コマ）' for k, v in r.items() if k.startswith('NH') or k == 'ほか'})
        await b.close()
asyncio.run(main())
