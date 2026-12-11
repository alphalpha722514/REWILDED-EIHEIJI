#!/usr/bin/env python3
"""通常攻撃1段目（N1、鍛えた鉈 Lv2）のゲーム上の値を測る（2026-12-11、第96回の前後の照合。QA 専用で本編に入れない）。
使い方：source tools/qa/setup.sh; python3 tools/qa/n1-timing.py <作業ツリー> [出力の JSON]
- 独立検証版を画面のない Chromium で開き、ゲームの時計を止めて 1/60秒ずつ進める。PA-R 有効（試遊版の既定）・採用の速さ。
- 測るもの：入力から攻撃の始まり・振る音・当たる区間（a0〜a1）・最初の命中の時刻・ヒットストップ・攻撃の全体の時間・攻撃の間の移動量・
  操作の戻り（移動・回避・次の攻撃を受け付ける時刻）・ダメージ・射程（正面の敵の距離を変えて当たる最大）・スタミナ・2段目の受付（押した時刻ごとに2段目が出るか）。
- 敵は気絶させたサル（動かない・体力 9999）。ダメージは気絶の補正を含む値（比べる時は同じ条件で）。
"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUTJ = Path(sys.argv[2]) if len(sys.argv) > 2 else None
cap = (Path(__file__).with_name('pose-capture.py')).read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]

HELP = r"""(()=>{
const st=n=>{ for(let i=0;i<n;i++) f11Sim(1/60); };
const base=window.__base||(window.__base=[P.x,P.z]);
const log=window.__n1log=[]; if(!window.__n1hook){ window.__n1hook=1; const _s=sfx; sfx=function(k,...a){ log.push(['sfx',k,+S.time.toFixed(4)]); return _s(k,...a); };
  const _d=damageEnemy; damageEnemy=function(e,d,kind,...a){ const r=_d(e,d,kind,...a); log.push(['dmg',+d.toFixed(2),+S.time.toFixed(4)]); return r; }; }
const H={
 reset(d){ joy.id=null; joy.x=0; joy.y=0; P.atk=null; P.buffer=null; P.dodge=null; P.dodgeCD=0; P.dbuf=0; P.stagger=0; P.st=STAM.max; P.lvx48=0; P.lvz48=0; P.lastMv=null; P.lastMvEnd=-9; S.hitstop=0;
   P.x=base[0]; P.z=base[1]; P.facing=Math.PI*.5; setCam(P.facing); const e=window.__foe; setState(e,'stun'); e.stunT=99; e.hp=e.maxHp; e.x=P.x+Math.sin(P.facing)*d; e.z=P.z+Math.cos(P.facing)*d; e.rot=P.facing+Math.PI; st(60); log.length=0; },
 // 1回の1段目：押した時を 0 として 1/60秒ずつ。chainAt（秒）に2段目を押す・dodgeAt に回避を押す
 one(d,opt={}){ H.reset(d); const e=window.__foe, x0=P.x, z0=P.z, st0=P.st, t0=S.time; tryAttack('light',P.facing); const r={id:P.atk&&P.atk.id,startFrame:P.atk?0:null,a0:P.atk&&+P.atk.a0.toFixed(4),a1:P.atk&&+P.atk.a1.toFixed(4),
   dur:P.atk&&+P.atk.dur.toFixed(4),chainT:P.atk&&+P.atk.chainT.toFixed(4),cancelT:P.atk&&+P.atk.cancelT.toFixed(4),stamina:+(st0-P.st).toFixed(2),frames:[]};
   let n=0,end=null,next=null,dodged=null,maxStop=0;
   while(n<90){ const t=+(n/60).toFixed(4);
     if(opt.chainAt!=null&&Math.abs(t-opt.chainAt)<1e-6) tryAttack('light',P.facing);
     if(opt.dodgeAt!=null&&Math.abs(t-opt.dodgeAt)<1e-6){ joy.id=99; joy.x=0; joy.y=.25; tryDodge(false); }
     const id0=P.atk&&P.atk.id; st(1); n++; maxStop=Math.max(maxStop,S.hitstop);
     if(P.atk&&id0&&P.atk.id!==id0&&next==null) next={id:P.atk.id,t:+(n/60).toFixed(4)};
     if(!P.atk&&end==null) end=+(n/60).toFixed(4);
     if(P.dodge&&dodged==null) dodged=+(n/60).toFixed(4);
     r.frames.push([+(n/60).toFixed(4),P.atk?P.atk.id:null,P.atk?+P.atk.t.toFixed(4):null,+S.hitstop.toFixed(4),+Math.hypot(P.x-x0,P.z-z0).toFixed(4)]);
     if(end!=null&&n>end*60+5&&opt.chainAt==null) break; }
   joy.id=null; joy.x=0; joy.y=0;
   r.events=log.map(([k,v,t])=>[k,v,+(t-t0).toFixed(4)]); r.end=end; r.next=next; r.dodged=dodged; r.maxHitstop=+maxStop.toFixed(4);
   const firstEnd=r.frames.find(f=>f[1]!==r.id); r.move=+(firstEnd?firstEnd[4]:r.frames.at(-1)[4]).toFixed(4);
   r.hits=r.events.filter(x=>x[0]==='dmg'); r.dist=d; return r; },
};
window.__n1=H; return 0; })()"""


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()

    async def route(request):
        url = urlsplit(request.request.url)
        if url.path.endswith('/three.min.js'):
            return await request.fulfill(body=three, content_type='application/javascript')
        if url.netloc != 'game.local':
            return await request.abort()
        file = (ROOT / url.path.lstrip('/')).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file():
            return await request.fulfill(status=404, body='')
        if file.suffix == '.html':
            html = file.read_text(encoding='utf-8'); anchor = 'function updateNPCs(dt){'
            return await request.fulfill(body=html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor), content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))

    ev = lambda pg, s: pg.evaluate('(s)=>window.__ev(s)', s)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await browser.new_context(viewport={'width': 960, 'height': 540})
        await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(600000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=600000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await ev(page, "$('shopCheckCase').value='duel1'; 0")
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0")
        await ev(page, SETUP)
        await ev(page, HELP)
        if os.environ.get('N1C_CFG'): await ev(page, os.environ['N1C_CFG'] + '; 0')
        R = {'config': await ev(page, "({par:PAR.on,speed:PAR_SPEED.on,atkProto:ATK_PROTO.on,snd:ATK_PROTO.snd,weapon:P.weapon,range:equippedWeapon()&&equippedWeapon().range,dmg:equippedWeapon()&&equippedWeapon().dmg})")}
        R['single'] = await ev(page, "__n1.one(1.9)")
        R['whiff'] = await ev(page, "__n1.one(6)")
        rng = {}
        for d in [1.5, 1.9, 2.2, 2.4, 2.6, 2.8, 3.0, 3.2]:
            r = await ev(page, f"__n1.one({d})"); rng[str(d)] = [len(r['hits']), r['hits'][0][2] if r['hits'] else None]
        R['range'] = rng
        ch = {}
        for t in [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35]:
            r = await ev(page, f"__n1.one(1.9,{{chainAt:{t}}})"); ch[str(t)] = r['next']
        R['chain'] = ch
        dg = {}
        for t in [0.0, 0.05, 0.1, 0.15, 0.2, 0.3]:
            r = await ev(page, f"__n1.one(1.9,{{dodgeAt:{t}}})"); dg[str(t)] = r['dodged']
        R['dodge'] = dg
        await browser.close()
    s = R['single']
    summary = {'id': s['id'], 'start_frame': s['startFrame'], 'a0': s['a0'], 'a1': s['a1'], 'dur': s['dur'], 'end_s': s['end'], 'chainT': s['chainT'], 'cancelT': s['cancelT'],
               'first_hit_s': s['hits'][0][2] if s['hits'] else None, 'hits': len(s['hits']), 'damage': [h[1] for h in s['hits']], 'max_hitstop': s['maxHitstop'],
               'move_m': s['move'], 'stamina': s['stamina'], 'sfx': [e for e in s['events'] if e[0] == 'sfx'], 'whiff_sfx': [e for e in R['whiff']['events'] if e[0] == 'sfx'],
               'range': R['range'], 'chain': R['chain'], 'dodge': R['dodge'], 'config': R['config']}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if OUTJ: OUTJ.write_text(json.dumps({'summary': summary, 'raw': R}, ensure_ascii=False, indent=1), encoding='utf-8')

asyncio.run(main())
