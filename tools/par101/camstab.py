#!/usr/bin/env python3
"""カメラの急な動きと壁越しの検査（2026-12-14、PA-R Phase 1-B の KI-01。QA 専用で本編に入れない）。
使い方：source tools/qa/setup.sh; python3 tools/par101/camstab.py <作業ツリー> <出力の JSON>
  環境変数：CS_VIEWS=1280x720,390x844,844x390（既定は PC だけ）・CS_FPS=20,30,60・CS_FIX=0,1（CAM_FIX の前の動き／修正）・CS_SCEN=名前,…
- 独立検証版「設備とスズキの近くで戦う」（mixed）で、ゲームの時計を止め（F11.hold）、1コマずつ f11Sim(dt) → updateCamera(dt) を同じ JS の中で進める
  （実際のコマの描画は割り込まない。20・30・60コマ相当を dt で再現）。
- 毎コマ：カメラの位置（揺れを足す前 cam.pos と、揺れを含む camera.position）・主人公の位置・向き・カメラの距離の割合・頭からカメラへの線のさえぎり。
- 数：①0.12秒以上の窓で一番大きいカメラの動き（揺れを含む／含まない。主人公が動く場面は主人公に対する動きも。jumpRad＝主人公から見た水平の距離と高さだけの変化＝回転を除く寄り・離れ）②壁越しのコマ
  （頭からレンズまでの線が柵・壁・建物にさえぎられているコマ。camObstruct＜0.97）と、その続いた最長の時間。
- 場面：ki01（tests/p3f-combat-ui-browser.py の遮りの測定と同じ立ち位置・正面 1.9m の敵へ1段目。敵の角度 0・±10・±20・±30°）／
  slide（柵の近くの立ち位置から、横へ歩き 1.5m/s・走り 4.5m/s で3秒）／manual（その場で手でカメラを1周回す）／orbit（敵が周りを回る。自動でカメラが追う）。
  試作のカメラ（ATK_PROTO.cam）の有無・PA-R の有無を ki01 で切り替える。
"""
import asyncio, json, math, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gamepage import ARGS, start, ev
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUTJ = Path(sys.argv[2])
VIEWS = [tuple(int(x) for x in v.split('x')) for v in os.environ.get('CS_VIEWS', '1280x720').split(',')]
FPS = [int(x) for x in os.environ.get('CS_FPS', '20,30,60').split(',')]
FIX = [int(x) for x in os.environ.get('CS_FIX', '0,1').split(',')]
CFS = json.loads(os.environ.get('CS_CF', '{"adopted":{"sweep":1,"ray":2}}'))  # 2026-12-15：KI-01 の修正候補 {名前:{sweep:1,ray:1}}。既定は採用の値（{} は前の動き）
YAWS = [int(x) for x in os.environ.get('CS_YAW', '25').split(',')]  # 2026-12-14：CAM_CMP.yawOff（0＝現行・−25＝左後方・25＝右後方）
SCEN = os.environ.get('CS_SCEN', 'ki01,slide,manual,orbit').split(',')

RUN = r"""((cfg)=>{
  const dt=1/cfg.fps, out=[]; F11.hold=true; S.hitstop=0; S.slowmo=0; S.shake=0;
  if(typeof CAM_FIX!=='undefined'){ CAM_FIX.on=!!cfg.fix; CAM_FIX.sweep=0; CAM_FIX.ray=0; CAM_FIX.dbg=true; Object.assign(CAM_FIX,cfg.cf||{}); } if(typeof CAM_CMP!=='undefined') CAM_CMP.yawOff=cfg.yaw??25; // 2026-12-15：CS_CF（修正候補の比較。sweep・ray を 0 に戻してから足す）／2026-12-14：CS_YAW（カメラの比較。2026-12-15 の独立審査で、この文が前のコメントの中に入って効いていなかったのを直した）
  PAR.on=cfg.par; ATK_PROTO.on=true; ATK_PROTO.step=true; ATK_PROTO.cam=!!cfg.pcam; cam.atkP=0; cam.atkHold=0; cam.manualT=0; cam.dragDX=0; keys.clear?.(); joy.id=null; joy.x=0; joy.y=0;
  const L=P3F_SITE[cfg.site||'left']; const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead');
  for(const o of enemies) if(o!==e&&o.mode==='duel'&&!o.removed){ o.x=L.x-30; o.z=L.z; setState(o,'stun'); o.stunT=999; }
  e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=999; e.pk=0; if(e.h36){ e.h36.x=0; e.h36.z=0; }
  const sp=cfg.spot||[1.4,1.2]; P.x=L.x+sp[0]; P.z=L.z+sp[1]; P.facing=cfg.face??-Math.PI/2; P.atk=null; P.buffer=null; P.dodge=null; P.st=100; P.vx=P.vz=0; P.lastMv=null; P.lastMvEnd=-9;
  const fpos=deg=>{ const f=P.facing+deg*Math.PI/180; e.x=P.x+Math.sin(f)*cfg.fd; e.z=P.z+Math.cos(f)*cfg.fd; };
  if(cfg.kind==='ki01'||cfg.kind==='orbit') fpos(cfg.deg||0); else { e.x=L.x-30; e.z=L.z; }
  setCam(P.facing); cam.init=false;
  const px0=P.x, pz0=P.z, rx=Math.cos(P.facing), rz=-Math.sin(P.facing);
  const tick=(i)=>{
    if(cfg.kind==='slide'){ const k=Math.min(i*dt,3); P.x=px0+rx*cfg.v*k*cfg.dir; P.z=pz0+rz*cfg.v*k*cfg.dir; P.vx=P.vz=0; }
    if(cfg.kind==='orbit'&&i*dt>0.5){ const a=P.facing+(cfg.deg||0)*Math.PI/180+cfg.w*(i*dt-0.5); e.x=P.x+Math.sin(a)*cfg.fd; e.z=P.z+Math.cos(a)*cfg.fd; setState(e,'stun'); e.stunT=999; }
    if(cfg.kind==='manual'&&i*dt>0.5&&i*dt<0.5+2*Math.PI/2.4){ keys.add('arrowleft'); } else keys.delete('arrowleft');
    f11Sim(dt); if(cfg.kind==='manual'||cfg.kind==='orbit'){ P.x=px0; P.z=pz0; }
    updateCamera(Math.min(dt,0.05));
    const gy=groundH(P.x,P.z), c=cam.pos, hit=camObstruct(P.x,gy+1.3,P.z,c.x,c.y,c.z);
    out.push([+(i*dt).toFixed(4),+c.x.toFixed(4),+c.y.toFixed(4),+c.z.toFixed(4),+camera.position.x.toFixed(4),+camera.position.y.toFixed(4),+camera.position.z.toFixed(4),+P.x.toFixed(4),+P.z.toFixed(4),+cam.yaw.toFixed(4),+cam.curDist.toFixed(4),+hit.toFixed(3),P.atk?1:0,cam._g||null,cam._lim||null,+(cam._hit??1).toFixed(3),+(cam.atkK||0).toFixed(3),(()=>{ camera.updateMatrixWorld(); const ey=groundH(e.x,e.z)+0.6, v=new THREE.Vector3(e.x,ey,e.z).project(camera), c=camera.position; return (v.z<1&&Math.abs(v.x)<0.95&&Math.abs(v.y)<0.95&&camObstruct(c.x,c.y,c.z,e.x,ey,e.z)>=0.98)?1:0; })()]); // 17：敵（胸の高さ）が画面の中で、柵・壁にさえぎられていない（2026-12-15） // 13〜16：診断（自動の回転の判断・寄り離れの制限・目標の視線のさえぎり・攻撃の寄せ）
  };
  let i=0; const settle=Math.round(1.5/dt); for(;i<settle;i++) tick(i);
  if(typeof PAR_N2!=='undefined'&&cfg.n2!=null){ PAR_N2.v=cfg.n2v||0; PAR_N2.link=cfg.n2link||'A'; } // CS_N2 が無い時は触らない（研究版の設定のまま。2026-12-15 の独立審査） // 2026-12-15（N2 の研究）：cfg.n2＝1段目を押してから n2 秒に2段目を押す（CS_N2='秒'・CS_N2V・CS_N2LINK）
  if(cfg.kind==='ki01'){ P.lastMv=null; P.lastMvEnd=-9; P.buffer=null; tryAttack('light',P.facing); }
  const n=Math.round((cfg.kind==='manual'?4.2:cfg.kind==='orbit'?5:cfg.kind==='slide'?3.6:2.2)/dt);
  for(let k=0;k<n;k++,i++){ if(cfg.kind==='ki01'&&cfg.n2!=null&&Math.abs(k*dt-cfg.n2)<dt/2) tryAttack('light',P.facing); tick(i); }
  keys.delete('arrowleft'); F11.hold=false; return {settle,rows:out};
})"""


def metrics(rows, settle, fps):
    k = max(1, math.ceil(0.12 * fps - 1e-9))
    win = k / fps
    rows = rows[settle - k:] if settle >= k else rows
    def dist(a, b, i0):
        return math.dist(a[i0:i0 + 3], b[i0:i0 + 3])
    jp = js = jr = jc = 0.0; at = None
    cyl = lambda r: (math.hypot(r[1] - r[7], r[3] - r[8]), r[2])
    for i in range(k, len(rows)):
        a, b = rows[i - k], rows[i]
        d1 = dist(a, b, 1); d2 = dist(a, b, 4)
        rel = math.dist([a[1] - a[7], a[3] - a[8]], [b[1] - b[7], b[3] - b[8]]) if True else 0
        rel = math.hypot(rel, a[2] - b[2])
        if d1 > jp: jp, at = d1, b[0]
        js = max(js, d2); jr = max(jr, rel)
        ca, cb = cyl(a), cyl(b); jc = max(jc, math.hypot(ca[0] - cb[0], ca[1] - cb[1]))
    clip = [r[11] < 0.97 for r in rows[k:]]
    run = best = 0
    for c in clip:
        run = run + 1 if c else 0; best = max(best, run)
    return {'win': round(win, 3), 'jump': round(jp, 3), 'jumpAt': at, 'jumpShake': round(js, 3), 'jumpRel': round(jr, 3), 'jumpRad': round(jc, 3),
            'clipFrames': sum(clip), 'clipMax_s': round(best / fps, 3), 'minDist': round(min(r[10] for r in rows[k:]), 3),
            'foeHidden': sum(1 for r in rows[k:] if len(r) > 17 and r[17] == 0)}  # 2026-12-15：敵が画面の外か、柵・壁の向こうのコマ


async def main():
    R = []
    cases = []
    for s in SCEN:
        if s == 'ki01':
            for deg in [0, 10, -10, 20, -20, 30, -30]:
                for pcam in [False, True]:
                    for par in [True, False]:
                        if deg and not par: continue
                        cases.append({'kind': 'ki01', 'deg': deg, 'fd': 1.9, 'pcam': pcam, 'par': par})
        if s == 'slide':
            for spot in [[1.4, 1.2], [1.4, -1.5], [3.0, 3.0], [0.8, 4.0]]:
                for v in [1.5, 4.5]:
                    for d in [1, -1]:
                        cases.append({'kind': 'slide', 'spot': spot, 'v': v, 'dir': d, 'par': True})
        if s == 'manual':
            for spot in [[1.4, 1.2], [1.4, -1.5], [3.0, 3.0], [0.8, 4.0]]:
                cases.append({'kind': 'manual', 'spot': spot, 'par': True})
        if s == 'scan':  # 2026-12-15：左右の柵の近く（左柵・右柵）×向き4つ×立ち位置4つで、正面 1.9m の敵へ1段目（柵が主人公の左にも右にもなる）
            for site in ['left', 'right']:
                for face in [0, 90, 180, 270]:
                    for spot in [[1.4, 1.2], [1.4, -1.5], [-1.2, 1.2], [-1.2, -1.5]]:
                        cases.append({'kind': 'ki01', 'deg': 0, 'fd': 1.9, 'pcam': False, 'par': True, 'site': site, 'face': face * math.pi / 180, 'spot': spot})
        if s == 'orbit':
            for spot in [[1.4, 1.2], [3.0, 3.0]]:
                for w in [0.8, -0.8, 1.6, -1.6]:
                    cases.append({'kind': 'orbit', 'spot': spot, 'w': w, 'fd': 2.6, 'deg': 20, 'par': True})
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=ARGS)
        for (w, h) in VIEWS:
            ctx, pg, errs = await start(b, ROOT, w, h, 'mixed')
            await ev(pg, "for(const e of enemies) if(e.mode==='duel'&&!e.removed){ e.aggro=false; setState(e,'stun'); e.stunT=999; } SZ.x=P3F_SITE.left.x+25; SZ.z=P3F_SITE.left.z; SZ.order='wait'; 0")
            for c in cases:
                for fps in FPS:
                  for yaw in YAWS:
                    for fix in FIX:
                      for cfn, cfv in CFS.items():
                        cfg = {**c, 'fps': fps, 'fix': fix, 'yaw': yaw, 'cfn': cfn, 'cf': cfv}
                        if os.environ.get('CS_N2'): cfg.update({'n2': float(os.environ['CS_N2']), 'n2v': int(os.environ.get('CS_N2V', '0')), 'n2link': os.environ.get('CS_N2LINK', 'A')})
                        r = await pg.evaluate('(c)=>window.__ev(c)', f"({RUN})({json.dumps(cfg)})")
                        m = metrics(r['rows'], r['settle'], fps)
                        row = {'view': f'{w}x{h}', **cfg, **m}
                        R.append(row); print('[camstab]', json.dumps(row, ensure_ascii=False), flush=True)
            if errs: print('[camstab] page errors', errs[:3], flush=True)
            await ctx.close()
        await b.close()
    OUTJ.write_text(json.dumps(R, ensure_ascii=False, indent=0), encoding='utf-8')

asyncio.run(main())
