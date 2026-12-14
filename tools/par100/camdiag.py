#!/usr/bin/env python3
"""戦闘カメラの読み取り専用の診断（2026-12-14。QA 専用。カメラの処理は変えない）。
使い方：source tools/qa/setup.sh; python3 tools/par100/camdiag.py <作業ツリー> <出力の JSON>
- 独立検証版の決闘の場所（平らな所、近くに柵や建物の無い所）で、主人公を構えのまま止め、敵（通常猿、気絶させて止める）を
  主人公の向きから角度・距離を変えて置く。カメラを 2秒なじませてから、敵を白・主人公（鉈・鞘を含む）を黒・ほかを隠し、背景を黒にして2回描く（主人公あり・なし）。
  **見える割合＝主人公ありの白い画素÷主人公なしの白い画素**（主人公の体で隠れた分が減る。背景の動きの影響を受けない）。
- 記録：カメラの位置（主人公からの後ろ・横・高さ）・注視点・画角、敵と主人公の画面の中の位置、見える割合。
- カメラの場合：combat（今の戦闘のカメラ：敵の方へ回り、注視点を敵へ 0.2 寄せる）／nofoe（敵が近くにいない時のカメラの置き方。camFoe を外して比べる）／
  protocam（比較試作のカメラ ATK_PROTO.cam：攻撃の後 1.2秒、右へ 0.55m・上へ 0.55m。独立検証版にある既存の比較用）。
  2026-12-14：yaw20・yaw-20 など＝Phase 2-A の比較試作 CAM_CMP.yawOff（戦闘中に敵の方向から度だけずらして見る。ゲームの中の試作で、実際にカメラが回る）。
  分析だけの構図（CD_MODES で選ぶ。ゲームのコードは変えない）：hi（カメラを 0.8m 高く）・wide（右へのずらしを 0.6→1.0m）・hiwide（0.6m 高く・0.9m）。
- 画面の大きさ：PC 1280×720・スマホ縦 390×844・スマホ横 844×390。
"""
import asyncio, io, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image, ImageChops
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUTJ = Path(sys.argv[2])
cap = (ROOT / 'tools/qa/pose-capture.py').read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]
VIEWS = [tuple(int(x) for x in v.split('x')) for v in os.environ.get('CD_VIEWS','1280x720,390x844,844x390').split(',')]
DISTS = [float(x) for x in os.environ.get('CD_DISTS','1.5,1.9,2.4,3.0,4.0,6.0').split(',')]
ANGS = [int(x) for x in os.environ.get('CD_ANGS', '0,20,-20,45,-45').split(',')]
MODES = os.environ.get('CD_MODES', 'combat,nofoe,protocam').split(',')

PLACE = r"""((m,dist,deg)=>{ const st=n=>{ for(let i=0;i<n;i++){ f11Sim(1/60); if(window.__camStep) updateCamera(1/60); } }; // 2026-12-14：CD_CAMSTEP=1 でカメラも1コマずつ進めてなじませる（実際のコマの数に左右されない）
  const base=window.__base||(window.__base=[P.x,P.z]);
  if(!window.__camFoe0) window.__camFoe0=camFoe; camFoe=m==='nofoe'?(()=>null):window.__camFoe0; if(m.startsWith('yaw')) { cam.yaw=P.facing; }
  ATK_PROTO.cam=m==='protocam';
  if(!window.__CAM0) window.__CAM0={...CAM}; Object.assign(CAM,window.__CAM0); // 2026-12-14：構図の見直しの分析用（ゲームのコードは変えない。この診断の中だけ CAM を一時的に変える）
  CAM_CMP.yawOff=m.startsWith('yaw')?+m.slice(3):0; if(typeof CAM_FIX!=='undefined') CAM_FIX.on=!m.endsWith('old'); if(m==='hi') CAM.h=window.__CAM0.h+0.8; if(m==='wide') CAM.shoulder=1.0; if(m==='hiwide'){ CAM.h=window.__CAM0.h+0.6; CAM.shoulder=0.9; }
  joy.id=null; P.atk=null; P.buffer=null; P.dodge=null; P.x=base[0]; P.z=base[1]; P.facing=Math.PI*.5; cam.yaw=P.facing; cam.manualT=0; cam.atkHold=0; cam.atkP=0;
  const e=window.__foe; setState(e,'stun'); e.stunT=99; e.hp=e.maxHp; const f=P.facing-deg*Math.PI/180; e.x=P.x+Math.sin(f)*dist; e.z=P.z+Math.cos(f)*dist; e.rot=Math.atan2(P.x-e.x,P.z-e.z);
  if(m==='protocam'){ cam.atkHold=1.2; cam.atkP=1; cam.atkL=1; }
  st(120); if(m==='protocam'){ cam.atkHold=1.2; st(2); }
  const fx=Math.sin(P.facing), fz=Math.cos(P.facing), rx=-fz, rz=fx, c=camera.position, gy=groundH(P.x,P.z);
  const scr=v=>{ const q=v.clone().project(camera); return [+q.x.toFixed(3),+q.y.toFixed(3)]; };
  const hd=pm.head.getWorldPosition(new THREE.Vector3()), ec=new THREE.Vector3(e.x,groundH(e.x,e.z)+.6,e.z);
  return {cam:{back:+(-((c.x-P.x)*fx+(c.z-P.z)*fz)).toFixed(2),side:+(((c.x-P.x)*rx+(c.z-P.z)*rz)).toFixed(2),up:+(c.y-gy).toFixed(2),fov:camera.fov,yawErr:+(angDiff(cam.yaw,P.facing)*180/Math.PI).toFixed(1),atkP:+(cam.atkP||0).toFixed(2)},head:scr(hd),foe:scr(ec),foeIsCamFoe:cam.foe===e}; })"""

MASK = r"""(()=>{ const gl=renderer.getContext(), W=gl.drawingBufferWidth, H=gl.drawingBufferHeight, buf=new Uint8Array(W*H*4);
  const mk=(c,sk)=>new THREE.MeshBasicMaterial({color:c,skinning:sk,side:THREE.DoubleSide}); const M={w:mk(0xffffff,false),ws:mk(0xffffff,true),k:mk(0x000000,false),ks:mk(0x000000,true)};
  const saved=[]; scene.traverse(o=>{ if(o.isMesh||o.isLine||o.isPoints||o.isSprite) saved.push([o,o.material,o.visible]); });
  const inHero=new Set(), inFoe=new Set(); pm.g.traverse(o=>inHero.add(o)); if(typeof weaponRig!=='undefined') weaponRig.traverse(o=>inHero.add(o)); window.__foe.m.g.traverse(o=>inFoe.add(o));
  const bg=scene.background, fog=scene.fog; scene.background=new THREE.Color(0); scene.fog=null;
  const count=heroOn=>{ for(const [o,m,v] of saved){ const hero=inHero.has(o), foe=inFoe.has(o); if(foe){ o.visible=v; o.material=o.isSkinnedMesh?M.ws:M.w; } else if(hero&&heroOn){ o.visible=v; o.material=o.isSkinnedMesh?M.ks:M.k; } else o.visible=false; }
    renderer.render(scene,camera); gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,buf); let n=0; for(let i=0;i<buf.length;i+=4) if(buf[i]>128) n++; return n; };
  let vis,tot; try{ vis=count(true); tot=count(false); } finally { for(const [o,m,v] of saved){ o.material=m; o.visible=v; } scene.background=bg; scene.fog=fog; for(const k in M) M[k].dispose(); }
  return {vis,tot}; })()"""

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

    def diffcount(a, b):
        d = ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v > 18 else 0)
        return sum(d.histogram()[255:])

    R = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        for (w, h) in VIEWS:
            ctx = await b.new_context(viewport={'width': w, 'height': h}); await ctx.route('**/*', route)
            page = await ctx.new_page(); page.set_default_timeout(900000)
            await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=600000)
            await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
            await ev(page, "$('shopCheckCase').value='duel1'; 0")
            await page.locator('#btnNew').click(force=True)
            await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
            await ev(page, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0"); await ev(page, SETUP)
            if os.environ.get('CD_CAMSTEP') == '1': await ev(page, 'window.__camStep=1; F11.hold=true; 0')
            await ev(page, "(()=>{ for(const id of ['hud','touch','minimap','stats','objective','items','help','notice','res']){ const el=document.getElementById(id); if(el) el.style.visibility='hidden'; } document.querySelectorAll('.tfoot,#toast,.toast').forEach(el=>el.style.visibility='hidden'); return 0; })()")
            for m in MODES:
                for dist in DISTS:
                    for deg in ANGS:
                        info = await ev(page, f"({PLACE})('{m}',{dist},{deg})")
                        if os.environ.get('CD_SHOTS'):  # 2026-12-14：比較の画面（隠さない普通の描画。主人公の画面の表示は隠したまま）
                            Path(os.environ['CD_SHOTS']).mkdir(parents=True, exist_ok=True); await page.screenshot(path=f"{os.environ['CD_SHOTS']}/{w}x{h}-{m}-{dist}-{deg}.png")
                        res = await ev(page, MASK)
                        vis, tot = res['vis'], res['tot']
                        row = {'view': f'{w}x{h}', 'mode': m, 'dist': dist, 'deg': deg, 'visible': round(vis / tot, 3) if tot else None, 'foePx': tot, **info}
                        R.append(row); print('[camdiag]', json.dumps(row, ensure_ascii=False), flush=True)
            await ctx.close()
        await b.close()
    OUTJ.write_text(json.dumps(R, ensure_ascii=False, indent=0), encoding='utf-8')
asyncio.run(main())
