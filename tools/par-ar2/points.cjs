// AR-2：第118回の候補を、候補の JSON から作り直して、選んだ時刻を測り直す（Node）。Codex の計数用の差し込みは使わない。
// 使い方：node tools/par-ar2/points.cjs DATA 候補.json 名前 元の束.json.gz 出力.json.gz 何番目 全部でいくつ [点の上限] [inherit]
// 元の束から使うのは「どの進み u を測ったか」と、比べるための値だけ。姿勢は candidate.cjs が作り直し、元の束と1つでも違えば止める。
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib'), {randomUUID}=require('node:crypto');
const {environment,gz,file,clean,root,domain}=require('./lib.cjs'), {rates,summarize}=require('./dense.cjs'), {build}=require('./candidate.cjs'), lineage=require('./lineage.cjs');
const [data,src,key,packFile,out,part,parts,limit,inherit]=process.argv.slice(2), manifest=JSON.parse(fs.readFileSync(path.join(root,'docs/par/ar2/manifest-c.json'),'utf8'));
for(const [p,h] of Object.entries(manifest.sha256)) assert.equal(file(p),h,'起動前に固定した版と違う: '+p);
const gap=(a,b)=>typeof a==='number'&&typeof b==='number'?Math.abs(a-b):a&&b&&typeof a==='object'&&typeof b==='object'&&Object.keys(a).length===Object.keys(b).length?Math.max(0,...Object.keys(a).map(k=>gap(a[k],b[k]))):a===b?0:Infinity;
const env=environment(data), m=build(env,JSON.parse(fs.readFileSync(path.resolve(root,src),'utf8')),key), raw=gz(path.resolve(packFile));
let rows=raw.rows.filter((r,i,l)=>i===l.length-1||l[i+1].t>r.t); // 終わりの丸めで同じ時刻が2つある分は、後の1つだけ
const full=rows.length, max=+(limit||0);
if(max&&rows.length>max){ // 上限がある時：1.2cm を超えた点とその前後・必ず測る点・端を全部残し、残りは等間隔に間引く（決まった手順。結果を見て選ばない）
  const keep=new Set([0,rows.length-1]); rows.forEach((r,i)=>{ if(r.max>domain.poseLimit) for(const j of [i-1,i,i+1]) if(rows[j]) keep.add(j); if(r.why==='必ず測る点') keep.add(i); });
  const rest=rows.map((_,i)=>i).filter(i=>!keep.has(i)), room=max-keep.size; assert(room>=0); for(let i=0;i<room;i++) keep.add(rest[Math.floor((i+.5)*rest.length/room)]); rows=rows.filter((_,i)=>keep.has(i)); }
const a=Math.floor(rows.length*part/parts), b=Math.floor(rows.length*(+part+1)/parts), t0=performance.now(), got=[], spans=[]; let prev=null;
if(a>0){ env.api.apply(m.pose(rows[a-1].u).pose); prev={u:rows[a-1].u,t:rows[a-1].t,max:rows[a-1].max,state:env.probe.state()}; } // 分けた境目の区間（めり込みは前の組で測る）
const worst={pose:0,official:0,residual:0,slip:0};
for(const r of rows.slice(a,b)){ const x=m.measure(r.u), n={u:r.u,t:x.time,max:x.o.max,state:x.state};
  for(const [k,v] of Object.entries({pose:gap(x.p,r.pose),official:gap(clean(x.o.mesh),r.official),residual:Math.abs(x.residual-r.residual),slip:Math.abs(x.slip-r.slip)})) worst[k]=Math.max(worst[k],v);
  if(prev){ const s=env.probe.span(prev.state,n.state), goal=Math.max(prev.max,n.max)>=domain.poseLimit?manifest.verify.limits.contactMm:manifest.verify.limits.farMm; spans.push({from:prev.t,to:n.t,dt:n.t-prev.t,stepMm:s.step*900,who:s.who,safeMm:s.safe*900,risk:s.risk,goal}); }
  got.push({...x,why:r.why}); prev=n; }
assert.deepEqual(worst,{pose:0,official:0,residual:0,slip:0},'第118回の値と違う '+JSON.stringify(worst));
const r=rates(env,m), sum=summarize(m,{rows:got,spans:spans.map(s=>({...s,a:s.from/m.duration,b:s.to/m.duration})),stopped:'',rounds:0,checked:0,foldBack:0,seconds:(performance.now()-t0)/1000},r);
const pack={runId:randomUUID(),name:`${key}.${+part+1}of${parts}`,spec:manifest.name+'（第118回の時刻を測り直し）',done:true,environment:'node',nataOutline:true,fixed:env.fixed,source:{runId:raw.runId,key,part:+part,parts:+parts,full,used:rows.length,first:a,compared:worst},rates:r,first:a>0?spans[0]:null,spans:a>0?spans.slice(1):spans,
  rows:got.map(x=>({u:x.u,t:x.time,why:x.why,pose:x.p,official:clean(x.o.mesh),max:x.o.max,failures:x.failures,joints:x.check.joints,support:x.check.support,residual:x.residual,slip:x.slip,feet:clean(x.o.feet),blade:x.o.blade,role:x.role,detail:x.detail,...(Object.keys(x.deep).length?{deep:x.deep}:{})}))};
sum.handoff=m.handoff; pack.summary=sum; if(+parts===1){ pack.lineage=lineage(pack.rows,inherit==='inherit'); sum.lineage=pack.lineage.summary; }
fs.writeFileSync(out,zlib.gzipSync(JSON.stringify(pack))); console.log(JSON.stringify({name:pack.name,samples:sum.samples,full,used:rows.length,maxCm:sum.maxCm,over:sum.over,failures:sum.failures,lineage:sum.lineage,stepMax:Math.max(...spans.map(s=>s.stepMm)),minMargin:Math.min(...spans.map(s=>s.safeMm)),compared:worst,seconds:sum.seconds}));
