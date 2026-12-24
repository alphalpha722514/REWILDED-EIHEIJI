#!/usr/bin/env python3
"""AR-4：Chromium の本編で、更新の順のまま第三段の前後を通し、表示された姿勢を1コマずつ正式な検査で測る。使い方：python3 -B tools/par-ar4/flow.py 出力.json 名前=表.json.gz|- … --jobs=chain,move [--hand=.12]"""
import asyncio
from play import *
L = PRESS['late']
JOBS = {
    'chain030': dict(press=L+[['N3', .10]]), 'chainBuffer': dict(press=L+[['N3', .27]]), 'chainNormal': dict(press=L+[['N3', .33]]), 'chainLate': dict(press=L+[['N3', .44]]), 'chainMiss': dict(press=L+[['N3', .10]], foe=9), 'chainFree': dict(press=L+[['N3', .10]], pin=False),
    'chain030fine': dict(press=L+[['N3', .10]], fine=1), 'chainLateFine': dict(press=L+[['N3', .44]], fine=1),
    'rest': dict(press=L), 'swingFine': dict(press=L, fine=3), 'restMiss': dict(press=L, foe=9), 'swingFineMiss': dict(press=L, foe=9, fine=3), 'move': dict(press=L, move=[0, 1]), 'moveSide': dict(press=L, move=[-1, 0]), 'moveBack': dict(press=L, move=[0, -1]), 'dodge': dict(press=L, dodge=.30), 'dodgeTail': dict(press=L, dodgeTail=.52), 'hurt': dict(press=L, hurt=.25), 'hurtTail': dict(press=L, hurtTail=.52),
    'normal': dict(press=PRESS['normal']), 'early': dict(press=PRESS['early']),
    'baseN1': dict(press=[]), 'baseN1miss': dict(press=[], foe=9), 'baseN1fine': dict(press=[], fine=2), 'baseN1move': dict(press=[], move=[0, 1]), 'baseDmove': dict(press=[['N1', .10]], move=[0, 1]), 'baseDdodge': dict(press=[['N1', .10]], dodgeD=.24)}
O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')); A = [a for a in sys.argv[1:] if not a.startswith('--')]


async def one(b, name, tab, job):
    J = JOBS[job]; blade = tab != '-'
    async with game(b, 'flow', 'pc', note=f'{name} {job} hand={O.get("hand", 0)}', extra=('tools/par-ar4/flow.js',), settle=False, scenario={'distance': J.get('foe', 1.9), 'targetX': 0, 'follow': False}) as page:
        await page.evaluate('t=>{window.__ar4Table=t}', table(tab) if blade else None)
        await ev(page, '__ar4Live.set(window.__ar4Table,'+json.dumps({'blade': blade, 'hand': float(O.get('hand', 0)), 'feet': O.get('feet') == '1'})+');0')
        r = await ev(page, """(()=>{ const J=%s, T=__ar4Stage, rows=[], events=[]; T.settle(60); __ar4Flow.reset(); const s0=startAttack; startAttack=(...a)=>{ const was=P.atk&&[P.atk.id,+P.atk.t.toFixed(4)], ok=s0(...a); if(ok) events.push({start:P.atk.id,from:was}); return ok; }; const d0=damageEnemy; damageEnemy=(...a)=>{ const r=d0(...a); events.push({hit:P.atk?.id,t:P.atk&&+P.atk.t.toFixed(4),dmg:a[1]}); return r; };
          const mv=J.move; T.begin(J.press,{pin:J.pin!==false,input:mv?()=>P.atk||T.left()?{x:0,z:0,mag:0}:{x:mv[0],z:mv[1],mag:1}:null}); let done=false, third=false, after=0, fineT=0, extra=0;
          for(let i=0;i<900;i++){ const a=P.atk, L=__ar4Live.state(); if(a?.id==='N3') third=true; let dt=1/60; if(J.fine===3&&a?.id==='N3') dt=1/960; if((J.fine===1&&third||J.fine===2)&&a?.id==='N1'&&fineT<.125){ dt=1/960; fineT+=dt; }
            if(!done){ if(J.dodge&&a?.id==='N3'&&a.t>=J.dodge-1e-6||J.dodgeD&&a?.id==='N2'&&a.t>=J.dodgeD-1e-6||J.dodgeTail&&third&&!a&&(L.phase==='tail'?L.t>=J.dodgeTail:rows.filter(r=>third&&!r.id).length>4)){ done=true; inputWorld=()=>({x:-1,z:0,mag:1}); tryDodge(); events.push({dodge:!!P.dodge,at:a?.t??L.t}); } if(J.hurt&&a?.id==='N3'&&a.t>=J.hurt-1e-6||J.hurtTail&&third&&L.phase==='tail'&&L.t>=J.hurtTail){ done=true; hurtPlayer(10,P.x+Math.sin(P.facing),P.z+Math.cos(P.facing),2.5,enemies[0]); events.push({hurt:true,stagger:P.stagger,at:a?.t??L.t}); } }
            const r=T.step(dt); r.dodge=!!P.dodge; r.stagger=+(P.stagger||0).toFixed(3); r.dt=dt; const want=!!J.press.length?(r.id!=='N1'||third):true; __ar4Flow.look(r,{dt,check:want&&(third||J.press.length<2)}); rows.push(r); if(!r.id&&!T.left()&&++after>(J.move?26:22)) break; }
          startAttack=s0; damageEnemy=d0; return {rows,events,log:__ar4Live.log()}; })()""" % json.dumps(J))
        return {'name': name, 'job': job, 'hand': float(O.get('hand', 0)), **r}


async def main():
    from playwright.async_api import async_playwright
    jobs = O['jobs'].split(','); sem = asyncio.Semaphore(4)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        async def go(*a):
            async with sem: return await one(b, *a)
        r = await asyncio.gather(*[go(*s.split('=', 1), j) for s in A[1:] for j in jobs]); await b.close()
    Path(A[0]).write_text(json.dumps(r)); [report(x) for x in r]


def report(x):
    rows = x['rows']; third = next((i for i, r in enumerate(rows) if r['id'] == 'N3'), 0); seg = {}
    for i, r in enumerate(rows):
        k = r['id'] or (r['phase'] if r['phase'] else 'free'); k = ('後の' if i > third and k == 'N1' and third else '')+k
        s = seg.setdefault(k, {'n': 0, 'over': {}, 'dps': {}, 'step': 0, 'float': 0}); s['n'] += 'max' in r
        for p in r.get('over', []): s['over'][p] = max(s['over'].get(p, 0), round(r['depth'][p]*1000))
        for b, v in (r.get('dps') or {}).items():
            if v > s['dps'].get(b, [0])[0]: s['dps'][b] = [v, r['key']]
        if r.get('step'): s['step'] = max(s['step'], round(max(r['step'])*100))
        s['float'] = max(s['float'], round(min(r['sole'])*100))
    print(f"\n# {x['name']} {x['job']} hand={x['hand']}", json.dumps(x['events'], ensure_ascii=False)[:420], json.dumps(x['log']))
    for k, s in seg.items():
        if k in ('N3', 'tail', '後のN1', 'free') or x['job'].startswith('base'): print('  ', k, f"検査{s['n']}", '1.2cm超', s['over'] or 0, '速さ', {b: v for b, v in sorted(s['dps'].items(), key=lambda q: -q[1][0])[:3]}, '足の動き最大cm', s['step'], '両足の浮きcm', s['float'])

if __name__ == '__main__': asyncio.run(main())
