// AR-2：経路を高密度に検査する（Node）。使い方：node tools/par-ar2/dense.cjs DATA 条件.json 名前 出力.json.gz
// 条件.json：{limits:{...}, jobs:{名前:{budget, 生成のしかた}}}。生成のしかた＝{ar1:'経路名'}（AR-1 の保存した端点と元の式）か {file:'…', key:'…'}（AR-2 の候補。candidate.cjs の形）。
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib'), {randomUUID}=require('node:crypto');
const {environment,maker,gz,file,clean,root,domain}=require('./lib.cjs');

function dense(env,m,{budget,limits,must=[]}){
  const {farMm,contactMm,minSeconds,maxRounds,reserve,maxSeconds,baseHz=0,maxSplit=Infinity}=limits, // baseHz・maxSplit は候補の検査だけで使う（工程B は無し＝コミット a6082f7 と同じ動き）。大きく動く1区間の細分に点を使い切って、ほかを見落とさないため
    MM=900, t0=performance.now(), rows=new Map(), spans=new Map(), T=m.duration, seconds=()=>(performance.now()-t0)/1000; // 休みの座標 1m＝世界 0.9m
  let stopped='';
  const add=(u,why)=>{ u=Math.min(1,Math.max(0,u)); if(rows.has(u)) return true; if(rows.size>=budget){ stopped='点の上限'; return false; } if(seconds()>maxSeconds){ stopped='時間の上限'; return false; } rows.set(u,{...m.measure(u),why}); return true; };
  const list=()=>[...rows.values()].sort((a,b)=>a.u-b.u);
  for(const u of [0,1,...m.events,...must]) add(u,'必ず測る点');
  if(baseHz) for(let i=1,n=Math.ceil(T*baseHz-1e-9);i<n;i++) add(i/n,'基本の刻み');
  const first=list().map(r=>r.u); for(let i=1;i<first.length;i++) add((first[i-1]+first[i])/2,'中点');
  const over=r=>r.o.max>domain.poseLimit, contact=r=>r.o.max>=domain.poseLimit;
  const look=()=>{ const l=list(), out=[]; for(let i=1;i<l.length;i++){ const a=l[i-1], b=l[i], key=a.u+'|'+b.u; let s=spans.get(key); if(!s){ const x=env.probe.span(a.state,b.state); s={a:a.u,b:b.u,dt:(b.u-a.u)*T,stepMm:x.step*MM,who:x.who,safeMm:x.safe*MM,risk:x.risk}; spans.set(key,s); }
      const goal=contact(a)||contact(b)?contactMm:farMm; out.push({...s,goal,toggle:over(a)!==over(b),change:a.check.support.join()!==b.check.support.join()||a.failures.join()!==b.failures.join()}); } return out; };
  let rounds=0;
  for(;rounds<maxRounds&&!stopped;rounds++){ const want=[]; for(const s of look()){ if(s.dt/2<minSeconds) continue;
      const n=Math.ceil(s.stepMm/s.goal-1e-9), kMax=Math.max(1,Math.floor(s.dt/minSeconds)); let p=9,k=1; if(s.toggle){ p=0; k=Math.max(2,n); } else if(s.safeMm<=0){ p=1; k=Math.max(2,n); } else if(s.change&&s.dt>1/1920){ p=2; k=Math.max(2,n); } else if(n>1&&s.goal===contactMm){ p=3; k=n; } else if(n>1){ p=4; k=n; } if(k>1) want.push({s,p,k:Math.min(k,kMax,maxSplit)}); }
    if(!want.length) break; want.sort((x,y)=>x.p-y.p||y.s.stepMm-x.s.stepMm); let room=Math.floor(budget*(1-reserve))-rows.size; if(room<=0){ stopped='点の上限（確認用を残す）'; break; }
    for(const w of want){ if(room<=0||stopped) break; const k=Math.min(w.k,room+1); for(let j=1;j<k;j++){ if(!add(w.s.a+(w.s.b-w.s.a)*j/k,['境目','余裕なし','支持の変化','触れている区間','細分'][w.p])) break; room--; } } }
  // 残した点で、余裕の少ない区間の中点を確かめる（折り返し・急な回転の見落としを探す）
  let checked=0, worse=0; const before=look().sort((x,y)=>x.safeMm-y.safeMm); for(const s of before){ if(rows.size>=budget||seconds()>maxSeconds||checked>=budget*reserve) break; if(s.dt/2<minSeconds) continue; const u=(s.a+s.b)/2; if(!add(u,'確認の中点')) break; checked++; }
  const l=list(), end=look(), sum=new Map(); for(const s of before){ const inside=end.filter(x=>x.a>=s.a&&x.b<=s.b); if(inside.length>1&&Math.max(...inside.map(x=>x.stepMm))>s.stepMm+1e-6) worse++; }
  return {rows:l,spans:end,rounds,stopped,checked,foldBack:worse,seconds:seconds()};
}
// 角速度・角加速度（めり込みを測らずに姿勢だけを 1/960秒の等間隔で作る。既存の上限は腕の6つ）
function rates(env,m){ const n=Math.max(2,Math.round(m.duration*960)), P=[]; for(let i=0;i<=n;i++) P.push(m.pose(i/n).pose); const dt=m.duration/n, out={}; env.c.names.forEach((name,k)=>{ const w=[]; for(let i=1;i<=n;i++) w.push(env.c.angle(P[i-1].bones[k].q,P[i].bones[k].q)/dt); const top=Math.max(...w), acc=Math.max(...w.slice(1).map((x,i)=>Math.abs(x-w[i])/dt)); out[name]={degPerSec:top,at:(w.indexOf(top)+.5)*dt,limit:domain.jointDegPerSec[name]??null,over:domain.jointDegPerSec[name]?top>domain.jointDegPerSec[name]+1e-6:null,degPerSec2:acc,start:w[0],end:w.at(-1)}; });
  return out; }
function summarize(m,d,r){ const {rows,spans}=d, bad=rows.filter(x=>x.o.max>domain.poseLimit), fail={}; for(const x of rows) for(const f of x.failures){ const y=fail[f]??={count:0,first:x.time,last:x.time}; y.count++; y.last=x.time; }
  const parts={}; for(const x of rows) for(const [k,v] of Object.entries(x.o.mesh)) if(v&&v.d>0){ const y=parts[k]??={maxCm:0,touch:0,over:0,first:x.time,last:x.time,at:x.time}; y.touch++; y.last=x.time; if(v.d>domain.poseLimit) y.over++; if(v.d*100>y.maxCm+1e-9){ y.maxCm=+(v.d*100).toFixed(1); y.at=x.time; } }
  const far=spans.filter(s=>s.stepMm>s.goal+1e-6);
  return {samples:rows.length,duration:m.duration,maxCm:+(Math.max(...rows.map(x=>x.o.max))*100).toFixed(1),over:bad.length,overTimes:bad.length?[bad[0].time,bad.at(-1).time]:null,parts,failures:fail,overspeed:Object.entries(r).filter(([,v])=>v.over).map(([k,v])=>[k,+v.degPerSec.toFixed(0)]),
    maxResidualMm:Math.max(...rows.map(x=>x.residual))*1000,maxSlipMm:Math.max(...rows.map(x=>x.slip))*1000,sole:[Math.min(...rows.flatMap(x=>x.o.feet.map(f=>f.h)))*1000,Math.max(...rows.flatMap(x=>x.o.feet.map(f=>f.h)))*1000],
    stepMm:{max:Math.max(...spans.map(s=>s.stepMm)),median:spans.map(s=>s.stepMm).sort((a,b)=>a-b)[spans.length>>1],unmet:far.length,unmetSeconds:far.reduce((a,s)=>a+s.dt,0),worst:far.sort((a,b)=>b.stepMm-a.stepMm).slice(0,5).map(s=>({from:s.a*m.duration,to:s.b*m.duration,mm:+s.stepMm.toFixed(2),who:s.who,safeMm:+s.safeMm.toFixed(1)}))},
    noMargin:spans.filter(s=>s.safeMm<=0).length,minMarginMm:Math.min(...spans.map(s=>s.safeMm)),minMarginAt:(s=>({from:s.a*m.duration,risk:s.risk}))(spans.reduce((a,b)=>a.safeMm<=b.safeMm?a:b)),stopped:d.stopped,rounds:d.rounds,checked:d.checked,foldBack:d.foldBack,seconds:d.seconds,windows:m.windows,events:m.events.map(u=>u*m.duration)}; }
module.exports={dense,rates,summarize};
if(require.main===module){ const [data,spec,name,out]=process.argv.slice(2), cfg=JSON.parse(fs.readFileSync(spec,'utf8')), job=cfg.jobs[name]; assert(job,'条件に無い名前: '+name);
  for(const [p,h] of Object.entries(cfg.sha256||{})) assert.equal(file(p),h,'マニフェストと版が違う: '+p);
  const env=environment(data), id=randomUUID(); let m,must=[];
  if(job.pair){ const st=Object.fromEntries(gz('docs/par/ar1/map.json.gz').states.map(x=>[x.id,x.p])); m=maker(env,{p:st[job.pair[0]],id:job.pair[0]},{p:st[job.pair[1]],id:job.pair[1]},job.duration??.2); } // AR-1 の2姿勢を元の式で結ぶ（向きを守る）
  else if(job.ar1){ const s=require('./paths.json')[job.ar1], p=gz('docs/par/ar1/replay.json.gz').paths[job.ar1], f=p.frames; m=maker(env,{p:f[0].pose,id:s.from},{p:f.at(-1).pose,id:s.to},p.duration,{inlet:!!s.inlet}); const ticks=Math.max(1,Math.ceil(p.duration*120-1e-8))*4; must=f.map(x=>Math.round(x.t/p.duration*ticks)/ticks); }
  else m=require('./candidate.cjs').build(env,JSON.parse(fs.readFileSync(path.resolve(root,job.file),'utf8')),job.key,job);
  const d=dense(env,m,{budget:job.budget,limits:cfg.limits,must}), r=rates(env,m), sum=summarize(m,d,r);
  const pack={runId:id,name,spec:cfg.name,done:true,environment:'node',nataOutline:true,fixed:env.fixed,summary:sum,rates:r,spans:d.spans.map(({a,b,...s})=>({from:a*m.duration,to:b*m.duration,...s})),
    rows:d.rows.map(x=>({u:x.u,t:x.time,why:x.why,pose:x.p,official:clean(x.o.mesh),max:x.o.max,failures:x.failures,joints:x.check.joints,support:x.check.support,residual:x.residual,slip:x.slip,feet:clean(x.o.feet),blade:x.o.blade,role:x.role,detail:x.detail,...(Object.keys(x.deep||{}).length?{deep:x.deep}:{})}))};
  pack.lineage=require('./lineage.cjs')(pack.rows,job.inherit===true);
  pack.summary.lineage=pack.lineage.summary; pack.summary.handoff=m.handoff??null;
  fs.writeFileSync(out,zlib.gzipSync(JSON.stringify(pack))); console.log(name,JSON.stringify(sum,null,1)); }
