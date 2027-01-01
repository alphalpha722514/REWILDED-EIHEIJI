#!/usr/bin/env python3
"""KI-20R：走りながら第一段を出した時に腰が沈む原因の調査（読むだけ。ゲームの計算は変えない）。
CF-1-F の試遊版（足の設定は AR-7 までと同じ＝総監督が暫定採用した②）をそのまま動かし、走る長さを1コマずつ変えて、攻撃の始まりから 0.35秒の、股関節の高さ・両足の間・足と股関節の水平の離れ・脚の長さを1コマごとに記録する。
使い方：python3 -B tools/par-ki20r/cause.py 出力.json [始め 終わり [抑える幅m [走|歩|立]]]   （走る長さのコマ数）
「抑える幅」を付けると、右足の着く先だけを、左足からその幅までに抑えた写しで同じ測定をする。原因の確認のための物で、修正案ではない"""
import asyncio, importlib.util, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ARGV = sys.argv; sys.argv = ['x', 'x', 'x']
sp = importlib.util.spec_from_file_location('judge', HERE.parent/'par-cf1f'/'judge.py'); J = importlib.util.module_from_spec(sp); sp.loader.exec_module(J); sys.argv = ARGV; ev = J.ev
PAGE = J.ROOT/'previews/par-cf1f/index.html'
LAND = 'if(u1<1&&!b.land[0]) b.rLand=rest(r0).addScaledVector(fw,ahead+pl.R.lunge).addScaledVector(lf,pl.R.dx);'
HOOK = r"""window.__ki=[]; { const X=parAnimate; parAnimate=(...a)=>{ const before=pm.par93?.run?.feet?pm.par93.run.feet.map(f=>f.stance):null; const r=X(...a); const s=pm.par93, k=P.atk; if(k&&s?.feet.length===2){ const c=Math.cos(P.facing), d=Math.sin(P.facing), g=groundH(P.x,P.z), sc=pm.root.scale.y; pm.g.updateMatrixWorld(true);
  const leg=pm.legs.map((l,i)=>{ const h=l.getWorldPosition(new THREE.Vector3()), sh=l.userData.shin, f=s.feet[i].toe, x=f.x-P.x, z=f.z-P.z; const an=sh.children[0].getWorldPosition(new THREE.Vector3()); return {side:+(x*c-z*d).toFixed(3),fwd:+(x*d+z*c).toFixed(3),up:+(f.y-groundH(f.x,f.z)).toFixed(3),hip:+(h.y-g).toFixed(3),flat:+Math.hypot(f.x-h.x,f.z-h.z).toFixed(3),len:+((-sh.position.y-sh.children[0].position.y)*sc).toFixed(3),miss:+Math.hypot(an.x-f.x,an.z-f.z).toFixed(3)}; });
  __ki.push({id:k.id,t:+(k.t*(k.sp||1)).toFixed(4),leg,air:before,path:s.b97?'E1':'N1',shift:+(s.cutShiftZ||0).toFixed(3)}); } return r; }; } 0"""

async def main():
    from playwright.async_api import async_playwright
    a, z = (int(ARGV[2]), int(ARGV[3])) if len(ARGV) > 3 else (16, 60); R = {}; cap = float(ARGV[4]) if len(ARGV) > 4 else 0; how = ARGV[5] if len(ARGV) > 5 else '走'
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=J.ARGS, chromium_sandbox=False); html = PAGE.read_text(encoding='utf-8'); assert html.count(J.TIE[0]) == 1
        if cap: assert html.count(LAND) == 1; html = html.replace(LAND, 'if(u1<1&&!b.land[0]){ '+LAND[len('if(u1<1&&!b.land[0]) '):] + f'{{ const q=b.rLand.clone().sub(L.toe), k=q.dot(fw); if(k>{cap}) b.rLand.addScaledVector(fw,{cap}-k); }} }}')
        ctx, p = await J.lab.page(b, html.replace(*J.TIE), 'par-cf1', clean=False); await ev(p, J.POSE+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, J.SETUP)
        await ev(p, "window.__cf1?.set('A');window.__cf1f?.set('fix',{run:true});0"); await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0'); o = json.loads(await ev(p, 'JSON.stringify(__pose.spots().開けた所)'))[:2]; await ev(p, HOOK)
        for n in range(a, z+1):
            await ev(p, '__ki.length=0;0'); await ev(p, f"__pose.go({json.dumps({'press': [[.1, 'L']], 'secs': .5, **({} if how == '立' else {'move': 'w', 'lead': n}), **({'walk': True} if how == '歩' else {}), 'at': [*o, 0]})});0"); R[n] = [q for q in json.loads(await ev(p, 'JSON.stringify(__ki)')) if q['id'] == 'N1' and q['t'] < .36]
        err = p.errs; await ctx.close(); await b.close()
    Path(ARGV[1]).write_text(json.dumps(R, ensure_ascii=False)); print('走る長さ', a, '〜', z, '例外', len(err))
if __name__ == '__main__': asyncio.run(main())
