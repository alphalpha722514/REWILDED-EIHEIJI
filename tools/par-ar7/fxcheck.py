#!/usr/bin/env python3
"""AR-7：命中の演出・命中で止まる長さ・集団戦の威力の、入れ切りが、決めた物だけを変えるかを確かめる。使い方：python3 -B tools/par-ar7/fxcheck.py 表.json.gz 出力.json"""
import asyncio
from play import *
JS = """(()=>{ const J=%s, f=P.facing; for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); const foes=[]; for(let i=0;i<J.n;i++){ const s=((i%%2?1:-1)*.55*Math.ceil(i/2)), d=J.d+(i%%3)*.12, e=spawnEnemy('monkey',P.x+Math.sin(f)*d+Math.cos(f)*s,P.z+Math.cos(f)*d-Math.sin(f)*s,'duel',{aggro:true}); e.hp=e.maxHp=9999; foes.push(e); }
  const out={hits:[],n3:0,stop:0,n3real:null,next:null,buf:null}, o=damageEnemy; damageEnemy=(e,...a)=>{ const h=e.hp, r=o(e,...a); if(P.atk?.id==='N3') out.hits.push({who:foes.indexOf(e),t:+(P.atk.t).toFixed(4),dmg:+(h-e.hp).toFixed(2),state:e.state,stun:+(e.stunT||0).toFixed(3)}); return r; };
  const place=foes.map(e=>[e,e.x,e.z]), stun=()=>{ for(const [e,x,z] of place){ e.x=x; e.z=z; } };
  __ar7Stage.begin([['N1',.10],['N2',.32],['N3',.10]],{pin:false}); let start=null, k=0, moved=null; for(;k<150;k++){ stun(); const was=P.atk, r=__ar7Stage.step(); if(P.atk?.id==='N3'){ if(start==null) start=k; out.n3++; if(S.hitstop>0) out.stop++; } if(start!=null&&P.atk&&P.atk.id!=='N3'&&out.next==null){ out.next=P.atk.id; out.n3real=+((k-start)/60).toFixed(4); } } damageEnemy=o; out.log=__ar7Fx.log(); return out; })()"""


async def one(b, tab, name, fx, n, d):
    async with game(b, 'fxcheck', 'pc', note=name) as page:
        await page.evaluate('t=>{window.__ar7Table=t}', table(tab)); await ev(page, "__ar7Live.set(window.__ar7Table,{hand:{torso:.12,arm:.1,head:.08,free:.12},ki15:'ar6',ki18:'fix',next:'all',fx:"+json.dumps(fx)+"});0"); return name, await ev(page, JS % json.dumps({'n': n, 'd': d}))


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); sem = asyncio.Semaphore(4); jobs = []
        async def go(*a):
            async with sem: return await one(b, sys.argv[1], *a)
        for lab, fx in (('基準', {}), ('演出', {'fx': True}), ('停止強', {'stop': True}), ('集団B', {'bal': 'B'})):
            for n, d in ((1, 1.5), (6, 1.4)): jobs.append(go(f'{lab}・{n}体', fx, n, d))
        jobs.append(go('停止強・空振り', {'stop': True, 'fx': True}, 1, 9)); r = dict(await asyncio.gather(*jobs)); await b.close()
    Path(sys.argv[2]).write_text(json.dumps(r, ensure_ascii=False, indent=0)); bad = []
    ok = lambda c, m: (print(('合格 ' if c else '不合格 ')+m), None if c else bad.append(m)); H = lambda k: r[k]['hits']
    for k, v in r.items(): print(' ', k, '第三段', v['n3'], 'コマ 停止', v['stop'], 'コマ 次', v['next'], v['n3real'], '秒後 命中', [(h['who'], h['t'], h['dmg']) for h in v['hits']])
    for n in ('1体', '6体'):
        b0, f0, s0, g0 = (H(f'{x}・{n}') for x in ('基準', '演出', '停止強', '集団B')); key = lambda h: (h['who'], h['t'], h['dmg'], h['state'], h['stun'])
        ok(len(b0) > 0, f'{n}：第三段が当たっている（{len(b0)}回）'); ok([key(h) for h in b0] == [key(h) for h in f0], f'{n}：演出を入れても、当たる順・時刻・威力・よろけの状態と長さが同じ')
        ok([(h['who'], h['dmg']) for h in b0] == [(h['who'], h['dmg']) for h in s0], f'{n}：停止を長くしても、当たる順と威力が同じ'); ok(r[f'停止強・{n}']['stop']-r[f'基準・{n}']['stop'] == 1, f'{n}：停止が延びるのは1回の振りで1コマだけ（{r[f"基準・{n}"]["stop"]}→{r[f"停止強・{n}"]["stop"]}）'); ok(r[f'停止強・{n}']['next'] == r[f'基準・{n}']['next'], f'{n}：先に押した次の攻撃が失われない（{r[f"停止強・{n}"]["next"]}）')
        ok([h['who'] for h in b0] == [h['who'] for h in g0], f'{n}：集団B でも、当たる敵と順が同じ'); ok(all(abs(g['dmg']-h['dmg']*(.7 if i >= 3 else 1)) <= .51 for i, (g, h) in enumerate(zip(g0, b0))), f'{n}：集団B の威力は、4体目からだけ0.7倍 {[h["dmg"] for h in g0]}')
        ok(len({h['who'] for h in b0}) == len(b0), f'{n}：同じ敵に二重に当たらない')
    ok(len(H('基準・6体')) >= 4, '6体の配置で、4体以上に当たる（集団B の試験が成り立つ）'); m = r['停止強・空振り']; ok(not m['hits'] and m['stop'] == 0, '空振りでは止まらない')
    print('全部合格' if not bad else f'不合格 {len(bad)}'); sys.exit(1 if bad else 0)

asyncio.run(main())
