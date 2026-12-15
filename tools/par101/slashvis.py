#!/usr/bin/env python3
"""斬撃の流線と命中の印が、通常のゲームの画面にどれだけ見えるかを数える（2026-12-14、第一段攻撃の最終改善。QA 専用）。
使い方：source tools/qa/setup.sh; python3 tools/par101/slashvis.py <作業ツリー> <出力フォルダ>
  環境変数：SV_VIEWS=1280x720,390x844（既定）・SV_VARS=0,1,2,3（PAR_SLASH.v）・SV_CASES=hit,miss・SV_HZ=60
- 独立検証版の決闘の場所で、E1 の体＋F2 の演出（PAR_BODYE.fx2）にして、正面 1.9m の通常猿へ1段目（hit）／敵を遠くへ（miss）。
- ゲームの時計を止め、1コマずつ f11Sim → カメラ → 数字を進める（実際のコマの時間で動かさない）。毎コマ、流線（2枚）と命中の印を出した画面と隠した画面を
  描いて、色が変わった画素の数を数える（見えている演出の大きさ。主人公や敵の体の陰になった所は数えない＝実際に見える分）。
- 出すもの：<出力>/vis.json（案・画面・場合ごとのコマの列）、<出力>/<画面>-<場合>-v<案>/NNN.png（演出ありの画面、押してから 0.10〜0.45秒）。
"""
import asyncio, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gamepage import ARGS, start, ev
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
VIEWS = [tuple(int(x) for x in v.split('x')) for v in os.environ.get('SV_VIEWS', '1280x720,390x844').split(',')]
VARS = [int(x) for x in os.environ.get('SV_VARS', '0,1,2,3').split(',')]
CASES = os.environ.get('SV_CASES', 'hit,miss').split(',')
HZ = int(os.environ.get('SV_HZ', '60'))
CAMS = [int(x) for x in os.environ.get('SV_CAMS', '0').split(',')]
DEGS = [int(x) for x in os.environ.get('SV_DEGS', '0').split(',')]  # 2026-12-15：敵の角度（右が＋…体の向きから）  # 2026-12-14：カメラの比較（CAM_CMP.yawOff。0＝現行・−25＝左後方・25＝右後方）
cap = (ROOT / 'tools/qa/pose-capture.py').read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]

PREP = r"""((v,miss,hz,yaw)=>{ CAM_CMP.yawOff=yaw; if(!window.__uc){ window.__uc=updateCamera; window.__ul=updateLabels; updateCamera=()=>{}; updateLabels=()=>{}; }
  PAR_BODYE.on=true; PAR_BODYE.v=1; PAR_BODYE.fx=false; PAR_BODYE.fx2=true; PAR_HITE.on=false; PAR_SLASH.v=v; F11.hold=true; S.hitstop=0;
  joy.id=null; joy.x=0; joy.y=0; P.atk=null; P.buffer=null; P.st=STAM.max; P.lastMv=null; P.lastMvEnd=-9;
  const base=window.__base||(window.__base=[P.x,P.z]); P.x=base[0]; P.z=base[1]; P.facing=Math.PI*.5; setCam(P.facing+yaw*Math.PI/180); cam.init=false;
  const e=window.__foe; setState(e,'stun'); e.stunT=99; e.hp=e.maxHp; const d=miss?40:1.9, fa=P.facing+(window.__svDeg||0)*Math.PI/180; e.x=P.x+Math.sin(fa)*d; e.z=P.z+Math.cos(fa)*d; e.rot=fa+Math.PI;
  const dt=1/hz; for(let i=0;i<Math.round(1.2*hz);i++){ f11Sim(dt); window.__uc(dt); window.__ul(dt); }
  window.__sv={dt,n:0}; tryAttack('light',P.facing); return 0; })"""
STEP = r"""(()=>{ const c=window.__sv; f11Sim(c.dt); window.__uc(c.dt); window.__ul(c.dt); c.n++;
  const gl=renderer.getContext(), W=gl.drawingBufferWidth, H=gl.drawingBufferHeight, a=new Uint8Array(W*H*4), b=new Uint8Array(W*H*4);
  const fx=[SLF.mesh,SLF.xray,SLF.acc&&SLF.acc.g].filter(Boolean), vis=fx.map(o=>o.visible);
  renderer.render(scene,camera); gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,a);
  fx.forEach(o=>o.visible=false); renderer.render(scene,camera); gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,b); fx.forEach((o,i)=>o.visible=vis[i]);
  renderer.render(scene,camera);
  let n=0, nm=0; const amVis=SLF.acc&&SLF.acc.g.visible;
  const sl=new Uint8Array(W*H); for(let i=0,j=0;i<a.length;i+=4,j++){ const d=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]); if(d>36){ n++; sl[j]=1; } }
  // 2026-12-15：敵の見える画素（演出を隠し、敵ありと敵なしの差）と、そのうち斬撃が重なった画素
  let ne=0, no=0; { const fe=window.__foe&&window.__foe.m&&window.__foe.m.g; if(fe){ const c2=new Uint8Array(W*H*4); fx.forEach(o=>o.visible=false); const fv=fe.visible; fe.visible=false; renderer.render(scene,camera); gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,c2); fe.visible=fv; fx.forEach((o,i)=>o.visible=vis[i]); renderer.render(scene,camera);
    for(let i=0,j=0;i<b.length;i+=4,j++){ const d=Math.abs(b[i]-c2[i])+Math.abs(b[i+1]-c2[i+1])+Math.abs(b[i+2]-c2[i+2]); if(d>36){ ne++; if(sl[j]) no++; } } } }
  // 鉈の見える画素（演出を隠し、鉈ありと鉈なしの差）
  fx.forEach(o=>o.visible=false); const wv=weaponMesh.visible; renderer.render(scene,camera); gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,a);
  weaponMesh.visible=false; renderer.render(scene,camera); gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,b); weaponMesh.visible=wv; fx.forEach((o,i)=>o.visible=vis[i]); renderer.render(scene,camera);
  for(let i=0;i<a.length;i+=4){ const d=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]); if(d>36) nm++; }
  return {t:+(c.n*c.dt).toFixed(4),px:n,blade:nm,foePx:ne,ovl:+(ne?no/ne:0).toFixed(3),frac:+(n/(W*H)).toFixed(5),trail:!!(SLF.mesh&&SLF.mesh.visible),xray:!!(SLF.xray&&SLF.xray.visible),mark:!!amVis,stop:+S.hitstop.toFixed(3),dmg:floats.filter(f=>f.d.style.display!=='none').length}; })()"""


async def main():
    res = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=ARGS)
        for (w, h) in VIEWS:
            ctx, pg, errs = await start(b, ROOT, w, h, 'duel1', touch=(w < h))
            await pg.wait_for_function("window.__ev(\"defensePreviewDuelN===1\")")
            await ev(pg, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0"); await ev(pg, SETUP)
            for case in CASES:
              for yaw in CAMS:
               for deg in DEGS:
                await ev(pg, f"window.__svDeg={deg}; 0")
                for v in VARS:
                    await ev(pg, f"({PREP})({v},{'true' if case == 'miss' else 'false'},{HZ},{yaw})")
                    rows = []; tag = f'{w}x{h}-{case}-v{v}' + (f'-cam{yaw}' if yaw else '') + (f'-deg{deg}' if deg else ''); d = OUT / tag; d.mkdir(exist_ok=True)
                    for i in range(round(0.6 * HZ)):
                        r = await ev(pg, STEP); rows.append(r)
                        if 0.1 <= r['t'] <= 0.45:
                            await pg.screenshot(path=str(d / f'{i:03d}.png'))
                    key = f'{w}x{h}:{case}:v{v}:cam{yaw}:deg{deg}'; res[key] = rows
                    seen = [r for r in rows if r['px'] > 30]
                    print('[slashvis]', key, 'frames_visible', len(seen), 'first', seen[0]['t'] if seen else None, 'last', seen[-1]['t'] if seen else None,
                          'peak_px', max((r['px'] for r in rows), default=0), 'sum_px', sum(r['px'] for r in rows), 'blade_mean', round(sum(r['blade'] for r in rows) / len(rows)), 'foe_cover_max', max((r['ovl'] for r in rows), default=0), 'foe_cover_frames', sum(1 for r in rows if r['ovl'] > 0.1), 'mark_frames', sum(1 for r in rows if r['mark']), flush=True)
            if errs: print('[slashvis] page errors', errs[:3], flush=True)
            await ctx.close()
        await b.close()
    (OUT / 'vis.json').write_text(json.dumps(res), encoding='utf-8')

asyncio.run(main())
