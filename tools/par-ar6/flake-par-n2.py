"""AR-6：tests/par-n2-browser.py の「戦闘と演出の乱数呼び出しが同じ」だけを取り出して、版どうしを比べる（揺れの切り分け）。使い方：python3 -B tools/par-ar6/flake-par-n2.py 作業用の木のフォルダ"""
import sys,asyncio,json
tree=sys.argv[1]; sys.path.insert(0,tree+'/tests'); sys.path.insert(0,tree+'/tools/par101'); src=open(tree+'/tests/par-n2-browser.py',encoding='utf-8').read(); i=src.rindex('asyncio.run(main())'); j=src.rfind('\n',0,i); src=src[:j]
g={'__file__':tree+'/tests/par-n2-browser.py','__name__':'x'}; exec(compile(src,tree+'/tests/par-n2-browser.py','exec'),g)
async def run():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=g.get('ARGS') or ['--use-gl=angle','--use-angle=swiftshader'],chromium_sandbox=False) if 'ARGS' in g else await pw.chromium.launch()
        out={}
        for v in (11,13):
            ctx,pg,errs=await g['start'](b,g['ROOT'],1280,720,'duel1',preview='par-n2',patch=g['l1_random_patch'])
            await g['ev'](pg,g['L1_TEST']); out[v]=await g['ev'](pg,f"{json.dumps(g['L1_CASES'])}.map(c=>window.__n2lTest.pair({v},c))"); await ctx.close()
        for c,x,y in zip(g['L1_CASES'],out[11],out[13]):
            d=[k for k in ('events','rngCalls','fxCalls') if x[k]!=y[k]]
            print(json.dumps(c)[:80],'同じ' if not d else 'ちがう '+str(d),x['rngCalls'],y['rngCalls'],x['fxCalls'],y['fxCalls'],[(p,q) for p,q in zip(x['events'],y['events']) if p!=q][:3],len(x['events']),len(y['events']))
        await b.close()
asyncio.run(run())
