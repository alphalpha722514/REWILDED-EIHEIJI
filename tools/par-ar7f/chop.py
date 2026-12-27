#!/usr/bin/env python3
"""AR-7-F：木・岩のそばで左クリックした時に、第一段が「切る」旧来の動きにならないか（独立審査で見つかった、武器とは別の「最初期に見える」経路）。案内の E では今までどおり切れるか。第三段の直後に切り始めても止まらないか。
立つ場所だけは試験の側で用意する（木・岩のすぐそばへ移す）。攻撃は左クリックだけ。使い方：python3 -B tools/par-ar7f/chop.py 調べる.html"""
import asyncio, json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT/'tools/par101')); from gamepage import ARGS, ev, router
SEE = "(()=>{ window.__n=[]; let p=null; const f=animatePlayer; animatePlayer=(...a)=>{ const r=f(...a), x=P.atk; if(x&&x!==p&&x.t>0){ p=x; __n.push([x.id,x.chop?x.chop.type:'',P.weapon==='nata2'&&!!pm.par93?'改良版':'最初期']); } return r; }; })();0"
TREE = "(()=>{ for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); const L=gridQuery(P.x-220,P.x+220,P.z-220,P.z+220).filter(o=>o.k==='c'&&o.active&&o.ktree&&!o.ktree.felled).sort((a,b)=>Math.hypot(a.x-P.x,a.z-P.z)-Math.hypot(b.x-P.x,b.z-P.z)); const o=L[0]; if(!o) return null; P.x=o.x; P.z=o.z-o.r-.75; P.facing=0; setCam(0); return L.length; })()"
ROCK = "(()=>{ for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); const n=F5.rock.find(n=>rockLeft(n)>0); if(!n) return null; P.x=n.x; P.z=n.z-1.9; P.facing=0; setCam(0); return F5.rock.length; })()"


async def main():
    from playwright.async_api import async_playwright
    html = Path(sys.argv[1]).read_text(encoding='utf-8'); new = 'par-n3-ar7f' if 'eiheiji_parN3ar7f_' in html else 'par-n3-ar7'; bad = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        async def one(kind):
            ctx = await b.new_context(service_workers='block', viewport={'width': 640, 'height': 400}, device_scale_factor=.4); await ctx.route('**/*', router(ROOT, patch=lambda _: html)); p = await ctx.new_page(); p.set_default_timeout(150000); errs = []; p.on('pageerror', lambda e: errs.append(str(e)[:160])); await p.goto(f'http://game.local/previews/{new}/index.html', timeout=150000); await p.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'&&$('fatal').hidden\")"); await p.wait_for_function("document.getElementById('ar7Panel')"); await p.wait_for_timeout(300)
            await p.evaluate("()=>{ document.getElementById('shopCheckCase').value='duel1'; document.getElementById('btnNew').click(); }"); await p.wait_for_function("window.__ev(\"S.mode==='playing'\")"); await p.wait_for_timeout(1500)
            if kind == '岩': await ev(p, "(()=>{ window.__g=0; regionTravel('komyoji',null,{force:true}).then(()=>{ window.__g=1; }); })();0"); await p.wait_for_function("window.__ev(\"window.__g===1&&REG.cur==='komyoji'&&!REG.busy\")"); await p.wait_for_timeout(800)
            await ev(p, SEE); n = await ev(p, TREE if kind == '木' else ROCK); await p.wait_for_timeout(900)
            async def clicks(k=4, g=420):
                await ev(p, '__n.length=0;0')
                for _ in range(k): await p.mouse.click(380, 165); await p.wait_for_timeout(g)
                await p.wait_for_timeout(500); return json.loads(await ev(p, 'JSON.stringify(__n)'))
            A = await clicks(); r = {'近くの数': n, '左クリック': A, '例外': errs[:]}
            if not A or any(x[1] or x[2] != '改良版' for x in A if x[0] != 'N3'): r['判定'] = '左クリックで、切る動き・最初期の動きになった'
            # 三連撃のすぐ後に、案内の E で切る（木だけ。敵がいない所）
            await ev(p, '__n.length=0;0')
            for _ in range(5): await p.mouse.click(380, 165); await p.wait_for_timeout(200)
            for _ in range(3): await p.keyboard.press('e'); await p.wait_for_timeout(500)
            r['三連撃→E'] = json.loads(await ev(p, 'JSON.stringify(__n)')); r['止まった'] = not await p.evaluate("()=>document.getElementById('fatal').hidden"); r['画面'] = await p.evaluate("()=>document.getElementById('ar7HudT')?.textContent||''"); r['例外'] = errs[:3]
            if errs or r['止まった']: r['判定'] = (r.get('判定', '')+' 例外・停止').strip()
            await ctx.close(); return kind, r
        for k, r in await asyncio.gather(one('木'), one('岩')): print('合格  ' if '判定' not in r else '不合格', k, json.dumps(r, ensure_ascii=False)); bad += [k] if '判定' in r else []
        await b.close()
    sys.exit(bool(bad))

asyncio.run(main())
