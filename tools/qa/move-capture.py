#!/usr/bin/env python3
"""移動の一続き（歩き出し・方向転換・走り・止まる）を、ゲームの時計を止めて1コマずつ進めて記録する（2026-12-09、PA-R。QA 専用で本編に入れない）。
使い方：source tools/qa/setup.sh; python3 tools/qa/move-capture.py <作業ツリー> <出力フォルダ> [上書きの JS ファイル]
- MOVE_SEQ：入力の並び（JSON）。[[コマ数, スティックx, スティックy, 敵の近さ], …]。スティックはカメラから見た向き（y が負で前）。大きさ 0.25 で歩き、1.0 で走る。
  敵の近さ：0＝遠く、1＝正面 1.9m（構え）、2＝体の左 1.9m に置いて同じずれで付いて来る（戦闘中の移動）。既定は「立つ→歩く→右90°→後ろ180°→左45°→止まる」。
- MOVE_DETAIL=1：足裏の実際の点（踵・つま先）と地面の高さ・膝・足首・股関節・腰の高さを、最終の姿勢と基本姿勢（IK と腰の下げの前）の両方で、足の固定の状態・武器の位置と向きも記録する（2026-12-10）。
- MOVE_SITE：始める場所のずらし（既定 "6,-22"。平らな直線は "18,-25"：向きの方向 12m で地面の高さの差 0.9cm）。
- MOVE_VIEW：game（ゲームのカメラ、既定）・side・oblique・front（分析用）。
- MOVE_SHOTS：画面を撮る間隔（コマ。0 で撮らない。既定 0）。MOVE_W・MOVE_H（既定 844×390）、MOVE_TOUCH=1 でタッチの画面、MOVE_DT（1コマの秒。既定 1/60、重い時の確かめは 1/20 など）。
- 出すもの：move.json（各コマ：主人公の位置と向き・速さ・PA-R の有無・鉈を持つ手（体の右／左）・鞘の口と先・左右の足の世界座標と接地・踏み出し中の足・歩きの位相・両足の左右の並び）と shot-NNN.png。
"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit

src = (Path(__file__).with_name('pose-capture.py')).read_text(encoding='utf-8')
head = src[:src.index('async def main():')]
OVR = Path(sys.argv[3]).read_text(encoding='utf-8') if len(sys.argv) > 3 else ''
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], 'on', 's']
exec(head)
from playwright.async_api import async_playwright

SEQ = json.loads(os.environ.get('MOVE_SEQ', '[[40,0,0,0],[70,0,-0.25,0],[50,0.25,0,0],[60,0,0.25,0],[50,-0.18,0.18,0],[50,0,0,0]]'))
SHOTS = int(os.environ.get('MOVE_SHOTS', '0'))
MW, MH = int(os.environ.get('MOVE_W', '844')), int(os.environ.get('MOVE_H', '390'))
DT = float(eval(os.environ.get('MOVE_DT', '1/60')))
VIEW = os.environ.get('MOVE_VIEW', 'game')

DETAIL = r"""(()=>{ const s=pm.par93; if(!s) return null;
  // 足裏の実際の点（足の骨の座標。足裏の模型のいちばん低い面 y=-0.087、前後 -0.082〜0.191 から：踵 z=-0.07、つま先 z=0.17）
  const HEEL=[0,-.087,-.07], TOE=[0,-.087,.17];
  const pt=(o,a)=>{ const v=o.localToWorld(new THREE.Vector3(...a)); return [+v.x.toFixed(4),+v.y.toFixed(4),+v.z.toFixed(4),+groundH(v.x,v.z).toFixed(4)]; };
  pm.g.updateWorldMatrix(true,true);
  const fin={}; for(const sd of ['L','R']){ const leg=pm.legs[sd==='L'?0:1], shin=leg.userData.shin, foot=shin.children[0];
    fin[sd]={heel:pt(foot,HEEL),toe:pt(foot,TOE),knee:pt(shin,[0,0,0]),ankle:pt(foot,[0,0,0]),hip:pt(leg,[0,0,0])}; }
  // 基本姿勢（キーの表と骨盤の直しだけ。足の位置への IK・腰の下げを入れる前）を、作業用の骨の写しで組み直して測る
  if(!window.__bt||window.__bt.s!==s){ const c=s.root.clone(true), m=new Map(); const a1=[],a2=[]; s.root.traverse(o=>a1.push(o)); c.traverse(o=>a2.push(o)); a1.forEach((o,i)=>m.set(o,a2[i])); window.__bt={s,c,m}; }
  const B=window.__bt; B.c.position.copy(s.root.position); B.c.quaternion.copy(s.root.quaternion); B.c.scale.copy(s.root.scale);
  for(const {node,key} of s.bones){ const n=B.m.get(node); n.position.copy(key.position); n.quaternion.copy(key.quaternion); n.scale.copy(key.scale); }
  B.c.updateMatrixWorld(true);
  const base={}; for(const sd of ['L','R']){ const foot=B.m.get(s.work['foot'+sd]); base[sd]={heel:pt(foot,HEEL),toe:pt(foot,TOE)}; }
  const pel=pm.body.getWorldPosition(new THREE.Vector3()), bpel=B.m.get(s.work.body).getWorldPosition(new THREE.Vector3());
  const wq=weaponMesh.getWorldQuaternion(new THREE.Quaternion()), wp=weaponMesh.getWorldPosition(new THREE.Vector3());
  const lock=s.run&&s.run.feet?s.run.feet.map(F=>F.stance?1:0):[s.step&&s.step.i===0&&!s.step.braking?0:1, s.step&&s.step.i===1&&!s.step.braking?0:1];
  return {fin,base,pelvis:[+pel.y.toFixed(4),+bpel.y.toFixed(4)],weapon:{p:wp.toArray().map(v=>+v.toFixed(3)),q:wq.toArray().map(v=>+v.toFixed(3))},lock,duty:typeof PAR_RUNCFG!=='undefined'?PAR_RUNCFG.duty:null};
})()"""

REC = r"""(()=>{ const s=pm.par93, fx=Math.sin(P.facing), fz=Math.cos(P.facing), gy=groundH(P.x,P.z);
  const rel=v=>[+((v.x-P.x)*fx+(v.z-P.z)*fz).toFixed(3), +(-(v.x-P.x)*fz+(v.z-P.z)*fx).toFixed(3), +(v.y-gy).toFixed(3)];
  pm.g.updateWorldMatrix(true,true);
  const hand=weaponPivot.parent===pm.armL.userData.hand?'R':(weaponPivot.parent===pm.armR.userData.hand?'L':'other');
  const sh=HOL.sheath&&HOL.sheath.children.find(o=>o.isMesh);
  const feet=[0,1].map(i=>{ const shin=pm.legs[i].userData.shin, foot=shin.children[0]; const t=foot.localToWorld(new THREE.Vector3(0,-.075,.14)); return {w:[+t.x.toFixed(3),+t.y.toFixed(3),+t.z.toFixed(3)],g:+(t.y-groundH(t.x,t.z)).toFixed(3),rel:rel(t)}; });
  return {t:+S.time.toFixed(4),P:[+P.x.toFixed(3),+P.z.toFixed(3),+P.facing.toFixed(3)],spd:+(Math.hypot(P.lvx48||0,P.lvz48||0)).toFixed(3),
    par:!!s,hand,sheath:sh?{mouth:rel(sh.localToWorld(new THREE.Vector3(0,-.7,0))),tip:rel(sh.localToWorld(new THREE.Vector3(0,0,0)))}:null,
    feet,cross:+(feet[0].rel[1]-feet[1].rel[1]).toFixed(3),
    step:s&&s.step?{i:s.step.i,u:+s.step.u.toFixed(3),b:!!s.step.braking}:null,phase:s?+s.walkPhase.toFixed(3):null,
    run:s&&s.run?{w:+(s.run.w||0).toFixed(3),ph:+(s.run.phase||0).toFixed(3)}:null,pace:s?+s.pace.toFixed(3):null,guard:s?+s.guard.toFixed(3):null};
})()"""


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
        touch = os.environ.get('MOVE_TOUCH') == '1'
        ctx = await browser.new_context(viewport={'width': MW, 'height': MH}, has_touch=touch, is_mobile=touch)
        await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(300000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=300000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await ev(page, "$('shopCheckCase').value='duel1'; 0")
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, "window.__proto=true; window.__move=false; window.__site=[" + os.environ.get("MOVE_SITE", "6,-22") + "]; 0")
        await ev(page, SETUP)
        await ev(page, (Path(__file__).with_name('mesh-check.js')).read_text(encoding='utf-8') + "; 0")
        if OVR:
            await ev(page, OVR + "\n; 0")
        if touch:
            await ev(page, "touchMode=true; 0")
        far = "(()=>{ const e=window.__foe; e.x=P.x+Math.sin(P.facing)*40; e.z=P.z+Math.cos(P.facing)*40; return 0; })()"
        near = "(()=>{ const e=window.__foe; e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; e.rot=P.facing+Math.PI; return 0; })()"
        await ev(page, far + "; for(let i=0;i<60;i++) f11Sim(1/60); 0")
        rows = []; n = 0
        for frames, jx, jy, foe in SEQ:
            for k in range(int(frames)):
                if k == 0:
                    if foe == 2:  # 敵を主人公の横 1.9m に置き、その後も同じずれで付いて来させる（戦闘中の移動の確かめ）
                        await ev(page, "(()=>{ const e=window.__foe; e.x=P.x+Math.cos(P.facing)*1.9; e.z=P.z-Math.sin(P.facing)*1.9; window.__foeOff=[e.x-P.x,e.z-P.z]; return 0; })()")
                    else:
                        await ev(page, "window.__foeOff=null; " + (near if foe else far))
                    await ev(page, f"joy.id={'99' if (jx or jy) else 'null'}; joy.x={jx}; joy.y={jy}; 0")
                r = await ev(page, f"if(window.__foeOff){{ const e=window.__foe; e.x=P.x+window.__foeOff[0]; e.z=P.z+window.__foeOff[1]; }} f11Sim({DT}); " + REC)
                if os.environ.get('MOVE_MESH') == '1':
                    r['mesh'] = {k2: v['d'] for k2, v in (await ev(page, 'window.__meshCheck()')).items() if isinstance(v, dict) and v.get('d', 0) > 0}
                if os.environ.get('MOVE_DETAIL') == '1':
                    r['d'] = await ev(page, DETAIL)
                r['n'] = n; r['in'] = [jx, jy, foe]; rows.append(r)
                if SHOTS and n % SHOTS == 0:
                    if VIEW != 'game':  # 分析用：主人公の真横（体の右）・斜め前から追う
                        ox, oz = {'side': (1.0, 0.0), 'oblique': (0.7071, 0.7071), 'front': (0.0, 1.0)}[VIEW]
                        await ev(page, "(()=>{ const fx=Math.sin(P.facing), fz=Math.cos(P.facing), gy=groundH(P.x,P.z); const rx=-fz, rz=fx;"
                                       f" const cx=P.x+rx*3.2*{ox}+fx*(0.6+3.2*{oz}), cz=P.z+rz*3.2*{ox}+fz*(0.6+3.2*{oz});"
                                       " cam.override={p:new THREE.Vector3(cx,gy+1.05,cz),l:new THREE.Vector3(P.x+fx*0.3,gy+0.7,P.z+fz*0.3),fov:42}; return 0; })()")
                    await page.wait_for_timeout(40)
                    await page.screenshot(path=str(OUT / f'shot-{n:03d}.png'))
                n += 1
        (OUT / 'move.json').write_text(json.dumps(rows), encoding='utf-8')
        print('[move-capture]', n, 'コマ', flush=True)
        await browser.close()

asyncio.run(main())
