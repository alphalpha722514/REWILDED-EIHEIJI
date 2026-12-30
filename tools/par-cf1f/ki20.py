#!/usr/bin/env python3
"""KI-20：本物の W キーで走りながら左クリックで第一段を出し、描かれた股関節の高さの最低を測る（読むだけ）。続けて右クリックで強攻撃も出し、強攻撃の間の最低も測る。使い方：python3 -B tools/par-cf1f/ki20.py 名前=調べる.html …"""
import asyncio, importlib.util, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ARGV = sys.argv; sys.argv = ['x', 'x', 'x']; sp = importlib.util.spec_from_file_location('cf1fcheck', HERE/'check.py'); X = importlib.util.module_from_spec(sp); sp.loader.exec_module(X); sys.argv = ARGV; K = X.K; ev = X.ev


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=K.ARGS, chromium_sandbox=False)
        async def one(a):
            n, f = a.split('=', 1); f, _, run = f.partition('+'); html = Path(f).read_text(encoding='utf-8'); ctx = await b.new_context(service_workers='block', **K.PC); u = K.User(b, ctx, html, X.HOME, n, False); await ctx.route('**/*', K.router(X.ROOT, patch=lambda _: html)); await u.open(); await u.begin(case='duel1'); await ev(u.p, X.J.POSE+'\n;0'); await ev(u.p, '__pose.live();0')
            if run: await ev(u.p, "__cf1f.set('fix',{run:true});0")
            out = []
            for i in range(10):
                await ev(u.p, "for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); window.__h||=[P.x,P.z,P.facing]; [P.x,P.z,P.facing]=__h; setCam(P.facing); __pose.take(); 0"); await u.wait(500); await u.p.keyboard.down('w'); await u.wait(420+i*47); await u.p.mouse.click(380, 165); await u.wait(110); await u.p.mouse.click(380, 165, {'button': 'right'}); await u.wait(60); await u.p.keyboard.up('w'); await u.wait(700)
                R = json.loads(await ev(u.p, 'JSON.stringify(__pose.take())'))['R']; h = lambda i: [round((r['B']['hipL'][1]+r['B']['hipR'][1])/2, 2) for r in R if (r['id'] or '')[:len(i)] == i]; out.append([min(h(i), default=None) for i in ('N1', 'NH')])
            await ctx.close(); [print(n, w, 'の間の股関節の高さの最低 m', [x[k] for x in out], '0.35m 未満', sum(x[k] is not None and x[k] < .35 for x in out), '/', sum(x[k] is not None for x in out), flush=True) for k, w in enumerate(('第一段', '続けて出した強攻撃'))]
        await asyncio.gather(*[one(a) for a in ARGV[1:]]); await b.close()

asyncio.run(main())
