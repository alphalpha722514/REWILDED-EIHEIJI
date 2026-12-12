#!/usr/bin/env python3
"""1段目の命中の差を、刃の通り道を連続して調べて分ける（2026-12-12、E-Final。QA 専用。命中の判定は変えない）。
使い方：source tools/qa/setup.sh; python3 tools/qa/n1-sweepdiag.py <作業ツリー> <出力の JSON>   （SD_VERS=A,E1B が既定）
- n1-hitmap.py と同じ場面・同じ敵の並び（11方向×8距離の通常猿と、イタチ・イノシシ・シカ）で1段目を押し、ゲームの判定（sweepHits）が当てたかを記録する。
- 同じ攻撃で、攻撃の時計の 0〜終わりを 1ms ごとに swingPts（判定の刃：A は従来の曲線、E1B は E1 の見える刃の通り道の表を刃の向きで球面につないだもの）で連続に調べ、
  敵ごとに次へ分ける：
    hit        ゲームの判定が当てた
    out_range  振り全体（0〜終わり）で、刃の線分が敵の円（半径＋刃の厚み）に届かない（見える振りの範囲の外）
    out_window 届くのは有効区間（a0〜a1＋0.02秒）の外だけ
    height     有効区間に水平では届くが、その時刻の高さが帯（BAND±0.45）の外（低い敵・高い敵）
    sampling   1ms ごとの連続の確かめでは有効区間に当たるのに、ゲームの判定（8ms ごと）が当てなかった
- 主人公は攻撃中に前へ進むが、n1-hitmap と同じく敵は毎コマ主人公からの同じ方向・距離へ置き直すので、刃と敵の位置の関係は主人公の位置によらない。
"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUTJ = Path(sys.argv[2])
src = (Path(__file__).with_name('n1-hitmap.py')).read_text(encoding='utf-8')
cap = (Path(__file__).with_name('pose-capture.py')).read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]
HELP = src[src.index('HELP = r"""') + 11:]; HELP = HELP[:HELP.index('"""')]
DIAG = r"""(()=>{
window.__sd=function(list){ const H=window.__hm; let A=null; const _t=tryAttack; tryAttack=function(...x){ const r=_t.apply(this,x); A=P.atk; return r; };
  let res; try{ res=H.one(list); } finally { tryAttack=_t; }
  if(!A) return {res,diag:null};
  const thick=SHAPE_T[A.mv.shape]||0.25, out=[], s0=[]; for(let i=0;i<4;i++) s0.push(new THREE.Vector3());
  // 敵を今の主人公から同じ方向・距離へ置き、刃の通り道を 1ms ごとに
  const f0=P.facing; const es=list.map(([type,deg,dist])=>{ const f=f0-deg*Math.PI/180; const e=enemies.find(x=>x.__tag===type+'@'+deg+'/'+dist); return {tag:type+'@'+deg+'/'+dist,x:P.x+Math.sin(f)*dist,z:P.z+Math.cos(f)*dist,r:e?e.r:.5,type}; });
  const lo=A.a0, hi=A.a1+.02, end=A.dur;
  for(const e of es){ let minAll=9,minWin=9,tAll=null,tWin=null,reachOut=false,reachWinH=false,reachWin=false,bandMiss=null;
    for(let t=0;t<=end+1e-9;t+=.001){ const s=swingPts(A,parHitT(A,t),s0); const bx=s[1].x,by=s[1].y,bz=s[1].z,tx=s[2].x,ty=s[2].y,tz=s[2].z;
      const dx=tx-bx,dz=tz-bz,L2=dx*dx+dz*dz||1e-6,u=clamp(((e.x-bx)*dx+(e.z-bz)*dz)/L2,0,1),px=bx+dx*u,pz=bz+dz*u,py=by+(ty-by)*u;
      const m=Math.hypot(e.x-px,e.z-pz)-(e.r+thick), band=BAND[e.type]||[0.2,1.5], eg=groundH(e.x,e.z), okH=!(py<eg+band[0]-0.45||py>eg+band[1]+0.45), win=t>=lo&&t<=hi;
      if(m<minAll){ minAll=m; tAll=t; } if(win&&m<minWin){ minWin=m; tWin=t; }
      if(m<=0){ if(!win&&okH) reachOut=true; if(win){ reachWinH=true; if(okH) reachWin=true; else bandMiss=+(py-eg).toFixed(3); } } }
    const hit=(res.hits||[]).some(h=>h.tag===e.tag);
    const cat=hit?'hit':reachWin?'sampling':reachWinH?'height':reachOut?'out_window':'out_range';
    out.push({tag:e.tag,cat,hit,minAll:+minAll.toFixed(3),tAll:tAll==null?null:+tAll.toFixed(3),minWin:+minWin.toFixed(3),tWin:tWin==null?null:+tWin.toFixed(3),bandY:bandMiss}); }
  return {res,diag:out}; };
return 0; })()"""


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
    R = {}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await browser.new_context(viewport={'width': 960, 'height': 540})
        await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(900000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=600000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await ev(page, "$('shopCheckCase').value='duel1'; 0")
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0")
        await ev(page, SETUP); await ev(page, HELP); await ev(page, DIAG)
        dirs = [-90, -60, -45, -30, -15, 0, 15, 30, 45, 60, 90]
        dists = [1.0, 1.5, 1.9, 2.2, 2.4, 2.6, 2.8, 3.0]
        for c in os.environ.get('SD_VERS', 'A,E1B').split(','):
            await ev(page, f"__hm.cfg('{c}'); 0")
            m = {}
            for dg in dirs:
                for ds in dists:
                    m[f'monkey:{dg}:{ds}'] = await ev(page, f"__sd([['monkey',{dg},{ds}]])")
            for ty in ['weasel', 'boar', 'deer']:
                for dg in [-60, -30, 0, 30, 60]:
                    for ds in [1.5, 2.2]:
                        m[f'{ty}:{dg}:{ds}'] = await ev(page, f"__sd([['monkey',0,40],['{ty}',{dg},{ds}]])")
            R[c] = m
            cnt = {}
            for k, v in m.items():
                for d in (v['diag'] or []):
                    if '@0/40' in d['tag']: continue
                    cnt[d['cat']] = cnt.get(d['cat'], 0) + 1
            print('[n1-sweepdiag]', c, cnt, flush=True)
        await browser.close()
    OUTJ.write_text(json.dumps(R, ensure_ascii=False, indent=0), encoding='utf-8')

asyncio.run(main())
