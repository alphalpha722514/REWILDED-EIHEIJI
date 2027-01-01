#!/usr/bin/env python3
"""CF-1-H：食い込みの一覧（--list）と、主要ポーズの腕・鉈を少しずつ逃がす道具。ゲームの中で強攻撃を始めた瞬間の状態を写し、時刻ごとの姿勢を作って tools/qa/mesh-check.js で測る。
使い方：python3 -B tools/par-cf1h/fit.py 技[+別の始まり][,技] --list=1 ｜ python3 -B tools/par-cf1h/fit.py 技 --fit=回数 --out=調整.json [--t0= --t1=＝動かすキーの時刻の範囲]"""
import asyncio, json, sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parent)); ARGV = sys.argv; A = [a for a in ARGV[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in ARGV[1:] if a.startswith('--')); sys.argv = ['x', 'x', 'x']
import lab as L, judge as C; sys.argv = ARGV
JS = r"""window.__fit=(()=>{ let cap=null, more=[]; const S0=startAttack; startAttack=(...x)=>{ const r=S0(...x); const s=__cf1h.state(); if(s&&s.id===window.__fitId&&!cap){ cap=__cf1h.hold(); } return r; };
  const mc=(t,pairs)=>{ __cf1h.poseAt(cap,t); const o=__meshCheck(), r={}; for(const k in o) if(o[k]&&typeof o[k]==='object'&&o[k].d>0) r[k]=o[k].d; return r; };
  return {reset(){ cap=null; },also(){ if(!cap.via) more.push(cap); cap=null; }, // also＝もう1つの始まりの状態も、同じ表で一緒に見る
    has:()=>!!cap,list(T,step){ const R={}; for(let t=0;t<=T+1e-9;t+=step){ const o=mc(t); for(const k in o) if(o[k]>.012+1e-6) (R[k]=R[k]||[]).push([+t.toFixed(3),+o[k].toFixed(3)]); } return R; },
    // 腕の点と鉈：キー k（r・rp・q・l・lp）の各成分を少し動かし、食い込みの2乗の和＋元の形からの離れで良くなる方へ進む
    fit(T,step,rounds,w0,t0=0,t1=9){ const n=cap, KS=['r','l','q','rp','lp'], ts=[]; for(let t=Math.max(step,t0-.06);t<=Math.min(T,t1+.06)+1e-9;t+=step) ts.push(+t.toFixed(4)); const val={}, org={}; const V=JSON.parse(JSON.stringify(n.T.K)); const load=()=>{ for(const c of [n,...more]) __cf1h.rekey(c,V); }; load();
      const base=t=>{ let c=0; for(const m of [n,...more]){ cap=m; const o=mc(t); cap=n; for(const k in o){ const lim=k==='shoulder'?9:.010; const e=Math.max(0,o[k]-lim)*100; c+=e*e+e; } } return c; }; let cost=ts.map(base); const first=cost.reduce((a,b)=>a+b,0), size={r:.06,l:.06,q:7,rp:.25,lp:.25}, moved={}; const log=[first];
      for(let it=0;it<rounds;it++){ let better=0; for(const k of KS) for(let i=0;i<V[k].length-1;i++){ if(V[k][i][0]<t0||V[k][i][0]>t1) continue; const a=i?V[k][i-1][0]:0, b=V[k][i+1][0], lo=i>1?V[k][i-2][0]:0, hi=V[k][Math.min(V[k].length-1,i+2)][0], idx=ts.map((t,j)=>t>=lo-.001&&t<=hi+.001?j:-1).filter(j=>j>=0), near=idx.filter(j=>cost[j]>0); if(!near.length) continue;
          const dims=k==='q'?(V[k][i][1].length===4?[]:[0,1]):[0,1,2]; for(const d of dims) for(const sg of [1,-1]){ const id=k+i+d, m=moved[id]||0, st=size[k]*(it%3===2?.5:1)*sg, nm=m+st; if(Math.abs(nm)>size[k]*4.01) continue; const reg=x=>w0*(x/size[k])**2; V[k][i][1][d]+=st; if(k==='r'||k==='l'){ const q=V[k][i][1]; if(Math.hypot(...q)>1){ V[k][i][1][d]-=st; continue; } } load(); const now=idx.map(j=>base(ts[j])); let dc=reg(nm)-reg(m); idx.forEach((j,q)=>dc+=now[q]-cost[j]); if(dc<-.05){ idx.forEach((j,q)=>cost[j]=now[q]); moved[id]=nm; better++; } else { V[k][i][1][d]-=st; load(); } } }
        log.push(cost.reduce((a,b)=>a+b,0)); if(!better) break; } return {log,V,moved}; }}; })();0"""
SC = {'NH0': 'NH0', 'NH1': 'NH1', 'NH2': 'NH2', 'NH0z': 'Z→NH0', 'NH1e': 'NH1', 'NH2e': 'NH2', 'NH1m': 'NH1'};  # e＝前に敵がいて、前の技が当たった直後（刃がまだ前にある所）から。m＝早い受付で、前の技を振っている途中から
TAIL = {'NH0': .78, 'NH0z': .78, 'NH1': .56, 'NH2': .64, 'NH1e': .56, 'NH1m': .56, 'NH2e': .64}
async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=L.K.J.ARGS, chromium_sandbox=False)
        async def one(m):
            ctx, p, spots = await L.K.open_page(b, L.parts(mesh=True)); await L.ev(p, JS); await L.ev(p, L.SET('new')); ms = m.split('+'); m = ms[0]; await L.ev(p, f"window.__fitId='{m[:3]}';__fit.reset();0")
            for q in ms[::-1]:
                sc = C.seq(SC[q], **(C.F1 if q.endswith('e') else {}), **({'d': (.05, .05, .05)} if q.endswith('m') else {})); sc['at'] = [*spots['開けた所']]; await L.ev(p, f'__pose.go({json.dumps(sc)});0'); assert await L.ev(p, '__fit.has()')
                if q != m: await L.ev(p, '__fit.also();0')
            if 'fit' in O:
                r = json.loads(await L.ev(p, f"JSON.stringify(__fit.fit({TAIL[m]},{O.get('step', '.02')},{O['fit']},{O.get('w', '.5')},{O.get('t0', '0')},{O.get('t1', '9')}))")); print(m, '費用', [round(x) for x in r['log']], '動かしたキー', len(r['moved'])); Path(O['out'].replace('*', m)).write_text(json.dumps(r['V']))
            r = json.loads(await L.ev(p, f"JSON.stringify(__fit.list({TAIL[m]},{O.get('dt', '.0125')}))")); print('==', m); [print('  ', k, '最大', max(x[1] for x in v), '時刻', ' '.join(f'{x[0]}:{round(x[1]*100,1)}' for x in v)) for k, v in sorted(r.items(), key=lambda q: -max(x[1] for x in q[1]))]; print(p.errs[:2]); await ctx.close()
        await asyncio.gather(*[one(m) for m in A[0].split(',')]); await b.close()
asyncio.run(main())
