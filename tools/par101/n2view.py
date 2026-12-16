#!/usr/bin/env python3
"""PA-R Phase N2-R（2026-12-15）：2段目の「払いに見えるか・突きに見えるか」を、採用の戦闘カメラ（右後方25°）の画面で測る。QA 専用。
画面のない Chromium（SwiftShader）。ゲームの時計を止め、1コマずつ f11Sim と updateCamera で進める。実機ではない。
使い方：source tools/qa/setup.sh; python3 tools/par101/n2view.py <作業ツリー> <出力の JSON>
環境変数：NV_CASES（JSON の配列 [{"v":1,"link":"B"},…]。既定は v 0〜3・link B）・NV_VIEWS（既定 1280x720,390x844）・NV_HZ（既定 60）・NV_PRESS（2段目を押す秒。既定 0.10）
毎コマ（2段目の 0〜0.30秒）：
- 見える刃（模型の刃元→刃先）を画面に写した向きと、刃先の画面の動く向きの角度（90°＝刃が横へ払われる・0°＝刃の向きに進む＝突き）。
- 刃の画面の長さ（画面の高さに対する割合。短いと刃がカメラの方を向いている＝突きに見えやすい）。
- 刃の中ほどと刃先が主人公の体の陰か（カメラから刃への線が主人公の模型に当たる）。
集計：当たる区間（0.11〜0.20秒）と溜め（0〜0.11秒）で、払いの角度の平均と最小・刃の長さの平均・陰のコマの割合。
"""
import asyncio, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gamepage import ARGS, start, ev
from playwright.async_api import async_playwright

ROOT = sys.argv[1]; OUT = sys.argv[2]
CASES = json.loads(os.environ.get('NV_CASES', '[{"v":0,"link":"B"},{"v":1,"link":"B"},{"v":2,"link":"B"},{"v":3,"link":"B"}]'))
VIEWS = [tuple(int(x) for x in v.split('x')) for v in os.environ.get('NV_VIEWS', '1280x720,390x844').split(',')]
HZ = int(os.environ.get('NV_HZ', '60')); PRESS = float(os.environ.get('NV_PRESS', '0.10'))

RUN = r"""((c)=>{
  const dt=1/c.hz; F11.hold=true; S.hitstop=0; S.slowmo=0; S.shake=0; PAR_N2.v=c.v; PAR_N2.link=c.link; if(c.cfg) eval(c.cfg);
  const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead');
  for(const o of enemies) if(o!==e&&o.mode==='duel'&&!o.removed){ o.x=P.x-30; setState(o,'stun'); o.stunT=999; }
  e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999; e.pk=0; if(e.h36){ e.h36.x=0; e.h36.z=0; }
  if(!window.__P0) window.__P0=[P.x,P.z]; P.x=__P0[0]; P.z=__P0[1]; P.vx=P.vz=0; P.facing=-Math.PI/2; P.atk=null; P.buffer=null; P.st=100; P.lastMv=null; P.lastMvEnd=-9;
  const place=()=>{ const d=c.miss?6:1.9; e.x=P.x+Math.sin(P.facing)*d; e.z=P.z+Math.cos(P.facing)*d; };
  setCam(P.facing); cam.init=false; place();
  const step=()=>{ f11Sim(dt); place(); (window.__uc||updateCamera)(Math.min(dt,0.05)); camera.updateMatrixWorld(); };
  for(let i=0;i<Math.round(1.2*c.hz);i++) step();
  const B=new THREE.Vector3(), T=new THREE.Vector3(), rows=[]; let prev=null, t2=null, T0=0;
  const occ=(p)=>{ const d=p.clone().sub(camera.position), L=d.length(); const rc=new THREE.Raycaster(camera.position.clone(),d.normalize(),0.05,L-0.05);
    return rc.intersectObject(pm.g,true).some(h=>h.object.visible&&!(weaponMesh&&(h.object===weaponMesh||weaponMesh.getObjectById(h.object.id)))); };
  tryAttack('light',P.facing); let pressed=false;
  for(let i=0;i<Math.round(0.95*c.hz);i++){
    if(!pressed&&i/c.hz>=c.press-1e-9){ pressed=true; tryAttack('light',P.facing); }
    step();
    const a=P.atk; if(!a||a.id!=='N2'){ prev=null; continue; }
    parN1Trail(B,T); const pb=B.clone().project(camera), pt=T.clone().project(camera), asp=innerWidth/innerHeight;
    const ax=[(pt.x-pb.x)*asp,(pt.y-pb.y)], len=Math.hypot(...ax)/2; // 画面の高さに対する割合
    const mid=B.clone().lerp(T,.6);
    const r={t:+a.t.toFixed(4),len:+len.toFixed(3),occMid:occ(mid)?1:0,occTip:occ(T)?1:0,tip:[+pt.x.toFixed(4),+pt.y.toFixed(4)]};
    if(prev){ const v=[(pt.x-prev.pt.x)*asp,(pt.y-prev.pt.y)], vl=Math.hypot(...v), al=Math.hypot(...ax); if(vl>1e-4&&al>1e-4){ const cos=Math.abs(v[0]*ax[0]+v[1]*ax[1])/(vl*al); r.ang=+(Math.acos(Math.min(1,cos))*180/Math.PI).toFixed(1); r.speed=+(vl/2*c.hz).toFixed(2); } }
    rows.push(r); prev={pt};
  }
  return rows;
})"""


def summ(rows, lo, hi):
    w = [r for r in rows if lo <= r['t'] < hi]
    a = [r['ang'] for r in w if 'ang' in r and r.get('speed', 0) > 0.3]
    return {'n': len(w), 'angMean': round(sum(a) / len(a), 1) if a else None, 'angMin': min(a) if a else None,
            'len': round(sum(r['len'] for r in w) / len(w), 3) if w else None, 'lenMin': min((r['len'] for r in w), default=None),
            'occMid': round(sum(r['occMid'] for r in w) / len(w), 2) if w else None, 'occTip': round(sum(r['occTip'] for r in w) / len(w), 2) if w else None}


async def main():
    out = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=ARGS)
        for (w, h) in VIEWS:
            ctx, pg, errs = await start(b, ROOT, w, h, 'duel1')
            await ev(pg, "window.__uc=updateCamera; window.__ul=updateLabels; updateCamera=()=>{}; updateLabels=()=>{}; 0")  # カメラはゲームの時計で進める
            for c in CASES:
                cc = {'hz': HZ, 'press': PRESS, 'miss': False, **c}
                rows = await pg.evaluate('(c)=>window.__ev(c)', f"({RUN})({json.dumps(cc)})")
                r = {'view': f'{w}x{h}', **cc, 'wind': summ(rows, 0, 0.11), 'hit': summ(rows, 0.11, 0.205), 'follow': summ(rows, 0.205, 0.30), 'rows': rows}
                out.append(r)
                print('[n2view]', json.dumps({k: r[k] for k in ('view', 'v', 'link', 'wind', 'hit', 'follow')}, ensure_ascii=False), flush=True)
            if errs: print('[n2view] page errors', errs[:3], flush=True)
            await ctx.close()
        await b.close()
    json.dump(out, open(OUT, 'w'), ensure_ascii=False)

asyncio.run(main())
