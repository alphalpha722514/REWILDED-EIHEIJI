#!/usr/bin/env python3
"""CF-1-F：照らす検査（judge.py）の揺れの大きさ。CF-1 の版どうしを3回、同じ条件で動かして、戦いの中身・姿の差を出す。使い方：python3 -B tools/par-cf1f/noise.py"""
import asyncio, sys, importlib.util
from pathlib import Path
sys.argv=['x','x','x']; sp=importlib.util.spec_from_file_location('judge',Path(__file__).resolve().parent/'judge.py'); J=importlib.util.module_from_spec(sp); sp.loader.exec_module(J)
async def main():
    from playwright.async_api import async_playwright
    C={k:v for k,v in J.G['foes'].items() if '敵3' in k or '敵5' in k or '敵6' in k}
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=J.ARGS,chromium_sandbox=False); r=await asyncio.gather(*[J.run(b,J.REF['CF-1'][0],C) for _ in range(3)]); await b.close()
    for i,j in ((0,1),(0,2),(1,2)):
        for k in C:
            A,B=r[i][0][k]['R'],r[j][0][k]['R']; m={x:max(abs(a[x]-c[x]) for a,c in zip(A,B)) for x in ('fa','x','z','hp','st')}; e=max(J.far(a['B'],c['B'])[0][0] for a,c in zip(A,B)); print('CF-1どうし',i,j,k,{x:round(v,4) for x,v in m.items() if v>.001},round(e,1),'cm',next((a['id'],a['t']) for a,c in zip(A,B) if abs(a['fa']-c['fa'])>.001) if m['fa']>.001 else '')
asyncio.run(main())
