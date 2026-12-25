#!/usr/bin/env python3
"""AR-7：Chromium の本編で場面を流し、表示された姿勢を正式な検査で測る（場面は jobs.json、処理は flow.js・live.js。Node の flow.cjs と同じ物）。
使い方：python3 -B tools/par-ar7/flow.py 出力.json 名前=表.json.gz|- … --jobs=late,chain030 [--opt='{…}'] [--over='{…}'] [--n=4]"""
import asyncio
from play import *
O = {a[2:].split('=', 1)[0]: a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--')}; A = [a for a in sys.argv[1:] if not a.startswith('--')]
JOBS = json.loads(read('tools/par-ar7/jobs.json')); LIM = json.loads(read('tools/par-ar1/domain.json'))['degreesYXZ']
OPT = {'hand': {'torso': .12, 'arm': .1, 'head': .08, 'free': .12}, 'ki15': 'ar6', 'next': 'all', **json.loads(O.get('opt', '{}'))}
# 壁ぎわ：本編の移動で前へ歩き、止められた所（壁・柵・建物）まで行ってから始める
WALL = """(()=>{ const keep=inputWorld, x0=P.x, z0=P.z, f0=P.facing; for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); let best=null; for(let k=0;k<24;k++){ P.x=x0; P.z=z0; const f=f0+k*Math.PI/12, sx=Math.sin(f), sz=Math.cos(f); inputWorld=()=>({x:sx,z:sz,mag:1}); let still=0, n=0; while(n++<700&&still<20){ const a=(P.x-x0)*sx+(P.z-z0)*sz; f11Sim(1/60); const b=(P.x-x0)*sx+(P.z-z0)*sz; if(b-a<.004&&n>30) still++; else still=0; } if(still>=20&&(!best||n<best.n)) best={n,f,x:P.x,z:P.z,d:Math.hypot(P.x-x0,P.z-z0)}; } inputWorld=keep; if(!best) return {none:1}; P.x=best.x; P.z=best.z; P.facing=best.f; setCam(best.f); const e=spawnEnemy('monkey',P.x-Math.sin(best.f)*6,P.z-Math.cos(best.f)*6,'duel',{aggro:true}); e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=99; for(let i=0;i<60;i++) f11Sim(1/60); P.facing=best.f; return best; })()"""


async def one(b, name, tab, job, J):
    async with game(b, 'flow', 'pc', note=f'{name} {job} {O.get("over", "")}'[:160], extra=('tools/par-ar7/flow.js',), settle=False, scenario={'distance': J.get('foe', 1.9), 'targetX': 0, 'follow': False}) as page:
        await page.evaluate('t=>{window.__ar7Table=t}', None if tab == '-' else table(tab)); await ev(page, '__ar7Live.set(window.__ar7Table,'+json.dumps({} if tab == '-' else OPT)+');0')
        w = await ev(page, WALL) if J.get('wall') else None
        r = await ev(page, '__ar7Flow.run('+json.dumps({**J, 'limits': LIM})+')'); return {'name': name, 'job': job, 'wall': w, **r}


async def main():
    from playwright.async_api import async_playwright
    over = json.loads(O.get('over', '{}')); sem = asyncio.Semaphore(int(O.get('n', 4)))
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        async def go(*a):
            async with sem: return await one(b, *a)
        r = await asyncio.gather(*[go(*s.split('=', 1), j, {**JOBS[j], **over}) for s in A[1:] for j in O['jobs'].split(',')]); await b.close()
    Path(A[0]).write_text(json.dumps(r)); print(A[0], len(r))

if __name__ == '__main__': asyncio.run(main())
