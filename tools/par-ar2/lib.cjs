// AR-2：高密度の検査の土台（Node）。鉈の輪郭線は必ず付ける。AR-1 の道具と記録は読むだけで変えない。
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const {open,read,sha,root}=require('../par-ar1/runtime.cjs');
const {domain,flatDistance,mix,lerp,smooth,round,tools}=require('../par-ar1/constraints.cjs');
const gz=f=>JSON.parse(zlib.gunzipSync(fs.readFileSync(path.isAbsolute(f)?f:path.join(root,f))));
const file=f=>sha(fs.readFileSync(path.join(root,f)));
const clean=o=>JSON.parse(JSON.stringify(o)); // −0 を 0 にし、Chromium へ渡す値と同じにする

function environment(data){
  const G=open(data,{nataOutline:true}), runs={}; let first;
  for(const [k,t] of Object.entries({early:.05,normal:.20,late:.32})){ const s=G.scenario(t); first??=s; runs[k]=s.run; }
  const {api,evaluate}=first;
  const mesh=read('tools/qa/mesh-check.js'), at='  window.__meshCheckInfo=()=>{'; assert.equal(mesh.split(at).length,2);
  evaluate(read('tools/par-arqa-f/load-diag.js').replace('/*DIAG*/',()=>mesh.replace(at,()=>read('tools/par-arqa-r/diag-line.txt')+at)));
  evaluate(read('tools/par-ar2/sample.js'));
  const c=tools(G.THREE,api,runs), probe=evaluate('__ar2'), names=Object.keys(domain.jointDegPerSec);
  assert.deepEqual(clean(c.positionLimits),JSON.parse(read('docs/par/ar1/summary.json')).positionLimits); // AR-1 と同じ位置の範囲
  return {G,api,evaluate,runs,c,probe,names,fixed:clean(probe.fixed())};
}

// AR-1 の paths.cjs の edge() と同じ生成式を、好きな進み u（0〜1）で呼べるようにした物。
// a・b は {p, id}。id は足運びの順を決める（a.id>b.id で逆の足から）。plan で足の順と区間を明示することもできる（AR-2 の新しい案だけ）。
function maker(env,a,b,duration,{inlet=false,motion=null,plan=null}={}){
  const {api,c}=env, A={...c.measure(a.p),id:a.id}, B={...c.measure(b.p),id:b.id};
  const starts=c.targets(A.o), ends=c.targets(B.o), changes=starts.map((v,i)=>flatDistance(v.p,ends[i].p)>.006);
  const reverse=Boolean(A.id&&B.id&&A.id>B.id);
  const windowOf=i=>{ if(plan?.[i]) return plan[i]; const first=reverse?i===1:i===0; return changes.every(Boolean)?(first?[.06,.48]:[.52,.94]):[.14,.86]; };
  const walk=(t,i)=>{ const one=starts[i], two=ends[i];
    if(!changes[i]) return {p:mix(one.p,two.p,smooth(t)),yaw:lerp(one.yaw,two.yaw,smooth(t)),roll:lerp(one.roll,two.roll,smooth(t))};
    const [start,finish]=windowOf(i), u=smooth((t-start)/(finish-start)), p=mix(one.p,two.p,u); p[1]+=.055*Math.sin(Math.PI*u);
    return {p,yaw:lerp(one.yaw,two.yaw,u),roll:lerp(one.roll,two.roll,u)}; };
  function pose(u){ const time=round(u*duration), p=u===0?structuredClone(A.p):u===1?structuredClone(B.p):c.interpolate(A.p,B.p,smooth(u)); let r=0,out=p;
    if(motion) p.hero.p=motion(time);
    if(u>0&&(u<1||motion)){ const q=api.project(p,starts.map((_,j)=>walk(u,j))); out=q.pose; r=q.error;
      if(inlet&&u<.35){ out.bones.splice(9,6,...c.interpolate(p,out,smooth(u/.35)).bones.slice(9)); api.apply(out);
        r=Math.max(...api.feetInfo().map((f,j)=>{ const t=walk(u,j).p; return Math.hypot(...f.target.map((x,k)=>x-t[k])); })); } }
    return {pose:clean(out),residual:r,time}; }
  // 1点を測る（条件の判定は paths.cjs の frame() と同じ）。めり込みは正式な道具
  function measure(u){ const {pose:p,residual,time}=pose(u), item=c.measure(p,residual), failures=item.check.failures.slice(), actual=c.targets(item.o);
    const slip=Math.max(0,...item.check.support.map(j=>flatDistance(actual[j].p,walk(u,j).p)));
    if(slip>domain.plantSlip) failures.push('slip');
    if(u>0&&u<1&&!item.check.support.some(j=>walk(u,j).p[1]<=Math.max(starts[j].p[1],ends[j].p[1])+.008)) failures.push('plantPhase');
    const s=env.probe.state(), d=clean(env.probe.detail(s,item.o.mesh));
    const deep=item.o.max>domain.poseLimit?clean(env.probe.deep(s,item.o.mesh)):{};
    return {deep,u,time,p,residual,o:item.o,check:item.check,role:item.role,failures,slip,state:{frames:s.frames,pts:s.pts,skip:s.skip,blade:s.blade},detail:d}; }
  // 必ず測る進み：足の離れ・着きの設計の時刻と、IK をなじませ終える時刻
  const events=[...new Set([...[0,1].filter(i=>changes[i]).flatMap(windowOf),...(inlet?[.35]:[])])].filter(u=>u>0&&u<1).sort((x,y)=>x-y);
  return {A,B,duration,pose,measure,events,changes,reverse,walk,windows:[0,1].map(i=>changes[i]?windowOf(i):null)};
}
// 旧N3 の実際の主人公の移動（世界）。t は N3 の時計ではなく、最後に D を表示した時からの秒。AR-1 の motion-check.cjs と同じ採り方（表示の D＝0、N3 の時計 0 以降の行、終わりは recovery）
function oldMotion(env,key){ const run=env.runs[key], src=run.n3.filter((v,i,l)=>!i||v.clock.t>l[i-1].clock.t), d=src[0].clock.dur, sp=src[0].clock.sp, tr=[{t:0,p:run.entry.hero.p}]; for(const r of src) if(r.clock.t>tr.at(-1).t) tr.push({t:r.clock.t,p:r.pose.hero.p}); if(d>tr.at(-1).t+1e-9) tr.push({t:d,p:run.recovery.hero.p});
  const at=t=>{ const i=tr.findIndex(x=>x.t>=t-1e-10); if(i<=0) return tr[i===0?0:tr.length-1].p.slice(); const a=tr[i-1],b=tr[i]; return mix(a.p,b.p,Math.min(1,Math.max(0,(t-a.t)/(b.t-a.t)))); };
  return {at,duration:d,sp,entry:run.entry,display:run.entrySource.clock,trigger:run.contact,moved:Math.hypot(at(d)[0]-tr[0].p[0],at(d)[2]-tr[0].p[2]),timeline:tr}; }
module.exports={oldMotion,environment,maker,gz,file,clean,read,root,sha,domain,round,smooth,flatDistance,mix,lerp};
