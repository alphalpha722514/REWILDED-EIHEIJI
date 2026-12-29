#!/usr/bin/env python3
"""CF-1：三連撃の「次を押す時刻」を1コマずつずらし、次の技が出るか・いつ出るかを A・B・C と敵の数で比べる。使い方：C=記録を置くフォルダ WT=作業コピー python3 -B tools/par-cf1/input.py 比較版.html"""
import sys,os,asyncio,json
sys.path.insert(0,os.environ['WT']+'/tools/par-cf1'); H=sys.argv[1]; sys.argv=['x','x','x','x']; import lab as L
from playwright.async_api import async_playwright
JS=open(os.environ['WT']+'/tools/par-cf1/input.js',encoding='utf-8').read()
async def main():
    html=open(H,encoding='utf-8').read()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=L.ARGS,chromium_sandbox=False)
        async def one(m):
            c,p=await L.page(b,html,'par-cf1'); await L.ev(p,JS+'\n;0'); return json.loads(await L.ev(p,f"JSON.stringify(__input.sweep({{modes:['{m}'],ns:[0,1,5]}}))"))
        R=[x for r in await asyncio.gather(*[one(m) for m in 'ABC']) for x in r]; await b.close()
    json.dump(R,open(os.environ['C']+'/input.json','w'))
    D={(r['mode'],r['n'],round(r['press'][0]*60/1000)):r for r in R}
    for n in (0,1,5):
        for m in 'ABC': v=[D[(m,n,g)] for g in range(3,49)]; print(n,'体',m,'三段目まで出た押し方',sum('N3' in r['order'] for r in v),'/46','二段目',sum('N2' in r['order'] for r in v),'停止ms の最大',max(r['freeze'] for r in v),'止まったまま',sum(r['stuck'] for r in v))
    print('単体と5体で、次の技が出た時刻が同じか（押し方46通り）',{m:sum(D[(m,1,g)]['at']==D[(m,5,g)]['at'] for g in range(3,49)) for m in 'ABC'})
    print('A と B が同じか：空振り',sum(D[('A',0,g)]['at']==D[('B',0,g)]['at'] for g in range(3,49)),'単体',sum(D[('A',1,g)]['at']==D[('B',1,g)]['at'] and D[('A',1,g)]['order']==D[('B',1,g)]['order'] for g in range(3,49)))
    bad=[(g,D[('A',5,g)]['order'],D[('B',5,g)]['order'],D[('B',1,g)]['order']) for g in range(3,49) if D[('A',5,g)]['order']!=D[('B',5,g)]['order']]; print('5体で A と B の技の並びが違う押し方',len(bad),bad[:8])
asyncio.run(main())
