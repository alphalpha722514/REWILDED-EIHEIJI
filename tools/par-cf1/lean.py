#!/usr/bin/env python3
"""CF-1：C の敵の傾きの向きを、技（三連撃・強攻撃・ほかの敵の種類）と更新の速さごとに測る。＋＝主人公から離れる向き。使い方：WT=作業コピー python3 -B tools/par-cf1/lean.py 比較版.html"""
import sys,os,asyncio,json
H=sys.argv[1]; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.argv=['x','x','x','x']; import lab as L
JS="""(()=>{ const T=window.__lab, U=new THREE.Vector3(), UP=new THREE.Vector3(0,1,0), out=[]; __cf1.set('C'); T.start(); T.skip(true);
 for(const type of ['monkey','weasel','boar','bear']) for(const kind of ['light','heavy']) for(const hz of [20,30,60,144]){ const Y=T.reset(3,'tight',type); for(let i=0;i<20;i++){ T.put(Y); T.step(1000/60); } T.clear(); const got={}; let c=kind==='light'?[['N1',.10],['N2',.32]]:[], sw=T.swings(), left=0; tryAttack(kind,P.facing);
  for(let i=0;i<hz*2.2;i++){ const a=P.atk; if(T.swings()!==sw){ sw=T.swings(); if(P.atk) T.put(Y); } if(c.length&&a&&a.id===c[0][0]&&a.t*(a.sp||1)>=c[0][1]-1e-9){ tryAttack('light',P.facing); c.shift(); } T.step(1000/hz); const n=P.atk?.id||'後'; for(const e of T.foes()){ if(!e.m?.g||e.state==='broken'||e.poise!=null&&e.poise<e.poiseMax*.3) continue; U.set(0,1,0).applyQuaternion(e.m.g.quaternion); const g=U.angleTo(UP); if(g>.03&&n!=='後'){ const w=Math.hypot(e.x-P.x,e.z-P.z), k=(U.x*(e.x-P.x)+U.z*(e.z-P.z))/w/Math.hypot(U.x,U.z); (got[n]??=[]).push(+k.toFixed(2)); } } }
  left=Math.max(...T.foes().map(e=>e.m?.g?Math.hypot(e.m.g.position.x-e.x,e.m.g.position.z-e.z):0)); out.push([type,kind,hz,Object.fromEntries(Object.entries(got).map(([k,v])=>[k,[Math.min(...v),Math.max(...v)]])),+left.toFixed(3)]); }
 T.skip(false); return JSON.stringify(out); })()"""
async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=L.ARGS,chromium_sandbox=False); _,p=await L.page(b,open(H,encoding='utf-8').read(),'par-cf1'); R=json.loads(await L.ev(p,JS)); bad=0
        for r in R: ng=any(v[0]<=0 for v in r[3].values()) or r[4]>.01 or not r[3]; bad+=ng; print('不合格' if ng else '合格  ',*r[:3],r[3],'残り',r[4])
        print('全部合格' if not bad else f'不合格 {bad}', p.errs[:2]); await b.close()
asyncio.run(main())
