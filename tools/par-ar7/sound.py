#!/usr/bin/env python3
"""AR-7：命中の音を、本編の関数のまま波形にして比べる（第一段・第二段の命中、第三段の今の音、第三段専用の音、空振り、同時に3体）。使い方：python3 -B tools/par-ar7/sound.py 表.json.gz 出力フォルダ"""
import asyncio
from play import *


async def one(b, tab, out, name, fx, foes, miss):
    async with game(b, 'sound', 'pc', note=name, extra=('tools/par-ar7/sound.js',), scenario={'distance': 9 if miss else 1.9, 'targetX': 0, 'follow': False}) as page:
        await page.evaluate('t=>{window.__ar7Table=t}', table(tab)); await ev(page, "__ar7Live.set(window.__ar7Table,{hand:{torso:.12,arm:.1,head:.08,free:.12},ki15:'ar6',ki18:'fix',next:'all',fx:"+json.dumps(fx)+"});0")
        r = await page.evaluate("s=>window.__ev(s)", """(async()=>{ const n=%d, f=P.facing; for(let i=1;i<n;i++){ const s=(i%%2?1:-1)*.75*Math.ceil(i/2); const e=spawnEnemy('monkey',P.x+Math.sin(f)*1.75+Math.cos(f)*s,P.z+Math.cos(f)*1.75-Math.sin(f)*s,'duel',{aggro:true}); e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=99; } for(let i=0;i<20;i++) __ar7Stage.tick();
          const calls=[]; const o=damageEnemy; damageEnemy=(...a)=>{ calls.push([+(k/60).toFixed(3),P.atk?.id]); return o(...a); }; let k=0; __ar7Sound.begin(2.2); __ar7Stage.begin([['N1',.10],['N2',.32]]); let n3=null; for(;k<120;k++){ __ar7Sound.at(k/60); const r=__ar7Stage.step(); if(r.id==='N3'&&n3==null) n3=k/60; } damageEnemy=o; const h=calls.filter(c=>c[1]==='N3'), at=(h[0]?.[0]??n3+.13), s=await __ar7Sound.end(at,at+.3); return {...s,calls,n3,at}; })()""" % foes)
        (Path(out)/f'{name}.wav').write_bytes(base64.b64decode(r.pop('wav'))); print(name, {k: r[k] for k in ('peak', 'clip', 'energy', 'low', 'n3', 'at')}, '命中', len(r['calls']), r['calls'][-3:]); return name, r


async def main():
    from playwright.async_api import async_playwright
    out = sys.argv[2]; Path(out).mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        r = await asyncio.gather(*[one(b, sys.argv[1], out, *x) for x in (('n3-now', {}, 1, False), ('n3-new', {'fx': True}, 1, False), ('n3-new-3', {'fx': True}, 3, False), ('n3-now-3', {}, 3, False), ('n3-new-miss', {'fx': True}, 1, True))]); await b.close()
    (Path(out)/'sound.json').write_text(json.dumps(dict(r), ensure_ascii=False, indent=1))

asyncio.run(main())
