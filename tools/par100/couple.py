#!/usr/bin/env python3
"""採用済みの移動・装備と1段目・音・演出の連動を、設定の組み合わせごとに測る（2026-12-13、隔離した確かめ。QA 専用）。
使い方：source tools/qa/setup.sh; python3 tools/par100/couple.py <作業ツリー> <出力の JSON>   （CP_SEQ=設定,設定,… で順に流す。同じ設定を前後に置くと、試行ごとのばらつきが分かる）
独立検証版（決闘の場所）で、構えから正面 1.9m の気絶したサルへ1段目を押し、1/60秒ずつ記録する：
鉈を持つ手（体の右＝armL の手／体の左＝armR の手）・1コマの刃先の跳び・PA-R の1段目（A＝keyCut）が動いたか・命中の時刻と回数・ダメージ・攻撃の時間・移動・音・破片の数・体の弾み。
"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
ROOT = Path(sys.argv[1]).resolve(); OUTJ = Path(sys.argv[2])
cap = (ROOT / 'tools/qa/pose-capture.py').read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]
RUN = r"""((cfg)=>{ const st=n=>{ for(let i=0;i<n;i++) f11Sim(1/60); };
  const base=window.__base||(window.__base=[P.x,P.z]);
  if(!window.__cpHook){ window.__cpHook=1; const _s=sfx; sfx=function(k,...a){ (window.__cplog||[]).push(['sfx',k,P.atk?+P.atk.t.toFixed(4):null]); return _s(k,...a); };
    const _p=spawnParticles; spawnParticles=function(...a){ (window.__cplog||[]).push(['part',a[3]]); return _p.apply(this,a); }; }
  Object.assign(PAR,{on:cfg.par,n1:cfg.n1}); ATK_PROTO.on=cfg.proto; ATK_PROTO.snd=cfg.snd||'C'; if(typeof ATK_SND!=='undefined') ATK_SND.mode=cfg.sndMode||'proto';
  PAR_BODYE.on=false; PAR_HITE.on=false;
  joy.id=null; P.atk=null; P.buffer=null; P.dodge=null; P.st=STAM.max; P.lvx48=0; P.lvz48=0; P.lastMv=null; P.lastMvEnd=-9; S.hitstop=0;
  P.x=base[0]; P.z=base[1]; P.facing=Math.PI*.5; setCam(P.facing); const e=window.__foe; setState(e,'stun'); e.stunT=99; e.hp=e.maxHp;
  e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; e.rot=P.facing+Math.PI; S.time=100; P.walk=0; pm.par93=null; if(pm.motion47) pm.motion47=null; cam.atkHold=0; FX_RNG.seed&&FX_RNG.seed(1); st(90); // 試行ごとの始まりをそろえる（時刻・歩きの位相・PA-R の作業の骨）
  window.__cplog=[]; const hp=e.hp, x0=P.x, z0=P.z; tryAttack('light',P.facing); const rows=[]; let n=0, prev=null, maxJump=0, hits=[], hand=new Set(), pk=0, b97=false;
  const tip=new THREE.Vector3();
  while((P.atk||n<3)&&n<80){ st(1); n++; weaponMesh.updateWorldMatrix(true,false); tip.set(0,-1.28,.08); weaponMesh.localToWorld(tip);
    const h=weaponPivot.parent===pm.armL.userData.hand?'R':weaponPivot.parent===pm.armR.userData.hand?'L':'?'; hand.add(h);
    if(prev){ maxJump=Math.max(maxJump,tip.distanceTo(prev)); } prev=tip.clone();
    if(pm.par93&&pm.par93.b97) b97=true; pk=Math.max(pk,e.pk||0);
    if(e.hp<hp&&!hits.length) hits.push(+(n/60).toFixed(4)); rows.push([n,h,+(P.atk?P.atk.t:-1).toFixed(4),+tip.x.toFixed(3),+tip.y.toFixed(3),+tip.z.toFixed(3),+camera.position.x.toFixed(3),+camera.position.y.toFixed(3),+camera.position.z.toFixed(3),+(e.m.g.position.x).toFixed(3),+(e.m.g.position.z).toFixed(3),+(pm.body.rotation.y).toFixed(4)]); }
  return {hands:[...hand],maxJump:+maxJump.toFixed(3),keyCutA:b97,firstHit:hits[0]??null,dmg:+(hp-e.hp).toFixed(2),frames:n,move:+Math.hypot(P.x-x0,P.z-z0).toFixed(3),
    sfx:window.__cplog.filter(x=>x[0]==='sfx').map(x=>x[1]+'@'+x[2]),parts:window.__cplog.filter(x=>x[0]==='part').map(x=>x[1]),kick:+pk.toFixed(3),rows}; })"""
SEQ = os.environ.get('CP_SEQ')
CFGS = {
 'main-now':        {'par': True,  'n1': True,  'proto': False},
 'check-now':       {'par': True,  'n1': True,  'proto': True, 'snd': 'C'},
 'check-sndB':      {'par': True,  'n1': True,  'proto': True, 'snd': 'B'},
 'main-n1old':      {'par': True,  'n1': False, 'proto': False},
 'check-n1old':     {'par': True,  'n1': False, 'proto': True, 'snd': 'C'},
 'main-paroff':     {'par': False, 'n1': True,  'proto': False},
 'check-paroff':    {'par': False, 'n1': True,  'proto': True, 'snd': 'C'},
 'main-sndC':       {'par': True,  'n1': True,  'proto': False, 'sndMode': 'C'},
 'check-sndCur':    {'par': True,  'n1': True,  'proto': True, 'snd': 'C', 'sndMode': 'cur'},
 'check-sndC':      {'par': True,  'n1': True,  'proto': True, 'snd': 'B', 'sndMode': 'C'},
}

async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()
    async def route(request):
        url = urlsplit(request.request.url)
        if url.path.endswith('/three.min.js'): return await request.fulfill(body=three, content_type='application/javascript')
        if url.netloc != 'game.local': return await request.abort()
        file = (ROOT / url.path.lstrip('/')).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file(): return await request.fulfill(status=404, body='')
        if file.suffix == '.html':
            html = file.read_text(encoding='utf-8'); anchor = 'function updateNPCs(dt){'
            return await request.fulfill(body=html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor), content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))
    ev = lambda pg, s: pg.evaluate('(s)=>window.__ev(s)', s)
    R = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 960, 'height': 540}); await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(900000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=600000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await ev(page, "$('shopCheckCase').value='duel1'; 0"); await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0"); await ev(page, SETUP)
        items = [(f'{i}:{k}', CFGS[k]) for i, k in enumerate(SEQ.split(','))] if SEQ else list(CFGS.items())
        for k, c in items:
            r = await ev(page, f"({RUN})({json.dumps(c)})"); R[k] = r
            print('[couple]', k, json.dumps({x: r[x] for x in r if x != 'rows'}, ensure_ascii=False), flush=True)
        await b.close()
    OUTJ.write_text(json.dumps(R, ensure_ascii=False), encoding='utf-8')
asyncio.run(main())
