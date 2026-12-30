#!/usr/bin/env python3
"""CF-1-F：同じ改良版（AR-7 の版）でも、立つ場所・敵の数で強攻撃の姿がどれだけ変わるか（つなぎの後。始めの場所との差、cm）。check.py の上限の根拠。使い方：python3 -B tools/par-cf1f/place.py"""
import asyncio, sys, importlib.util, math
from pathlib import Path
sys.argv=['x','x','x']; sp=importlib.util.spec_from_file_location('judge',Path(__file__).resolve().parent/'judge.py'); J=importlib.util.module_from_spec(sp); sp.loader.exec_module(J)
KEY=('haL','haR','head','elL','elR','chest','pelvis','tip')
async def main():
    from playwright.async_api import async_playwright
    seq={k:J.SEQ[k] for k in ('単発','一段→強','二段→強')}
    C={f'始め・{k}':{'press':v,'foes':J.fan(1),'secs':1.5} for k,v in seq.items()}
    for w in ('坂','段差','壁1','壁2'): C.update({f'{w}・{k}':{'press':v,'at':w,'secs':1.5,'foes':J.fan(1)} for k,v in seq.items()})
    for d in (2.4,3.2): C.update({f'敵{d}m・{k}':{'press':v,'foes':J.fan(1,d),'secs':1.5} for k,v in seq.items()})
    C.update({f'敵5体・{k}':{'press':v,'foes':J.fan(5,1.5),'secs':1.5} for k,v in seq.items()})
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=J.ARGS,chromium_sandbox=False); r=(await J.run(b,J.REF['AR-7'][0],C))[0]; await b.close()
    B={}
    for k in seq:
        for x in r[f'始め・{k}']['R']:
            if (x['id'] or '')[:2]=='NH': B[(x['id'],round(x['t']*60))]=x['B']
    for k in C:
        d={}
        for x in r[k]['R']:
            q=B.get((x['id'],round((x['t'] or 0)*60)))
            if (x['id'] or '')[:2]=='NH' and q and x['t']>J.BRIDGE[x['id']]+.02:
                for j in KEY: d[j]=max(d.get(j,0),round(math.dist(x['B'][j][:3],q[j][:3])*100,1))
        print('AR-7 だけ',k,d)
asyncio.run(main())
