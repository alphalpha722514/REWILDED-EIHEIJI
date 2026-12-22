const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const {argsFor,root,out,open,save,sha,hash,baseline,read,json}=require('./runtime.cjs');
const {domain,mix,clamp,round}=require('./constraints.cjs');
const {tools}=require('./constraints.cjs');
const {checker,shift,staged,compact}=require('./paths.cjs');
const {data,pilot}=argsFor('search.cjs');
const limits=domain[pilot?'pilot':'search'];
const started=performance.now(), clock=()=> (performance.now()-started)/1000;
const stage={};
let seed=domain.seed;
const rand=()=>{ seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296; };
const pick=a=>a[Math.floor(rand()*a.length)];
const range=([a,b])=>a+(b-a)*rand();
const jitter=()=>rand()+rand()+rand()-1.5;
const bump=(m,k,n=1)=>{m[k]=(m[k]??0)+n;};
const gzip=(name,value)=>fs.writeFileSync(path.join(out,name),zlib.gzipSync(JSON.stringify(value)));
const packed=value=>JSON.parse(JSON.stringify(value,(_,v)=>typeof v==='number'?round(v):v));

const G=open(data);
const runs={};
let api,rules;
for(const [label,at] of Object.entries({early:.05,normal:.20,late:.32})){
  const env=G.scenario(at);api??=env.api;rules=env.constants;runs[label]=env.run;
}
const c=tools(G.THREE,api,runs), pathCheck=checker(api,c,clock);
stage.acquisition=clock();
const guard=c.measure(runs.early.guard);
const entries=Object.fromEntries(Object.entries(runs).map(([k,r])=>[k,c.measure(r.entry)]));
const badFrame=runs.early.n3.find(r=>r.n3r);
assert(badFrame&&guard.o.max===0);
const bad=c.measure(badFrame.n3r);
assert.equal(bad.o.mesh.weapon_torso.d,.108);
const earlyN1=runs.early.moving.filter(r=>r.clock.id==='N1');
const sources=[{name:'guard',p:guard.p}];
for(const r of earlyN1.filter((_,i)=>i%3===0))sources.push({name:'N1-'+r.tick,p:shift(r.pose,r.pose.hero.p.map(x=>-x))});
for(const r of runs.late.moving.filter(r=>r.clock.id==='N2').filter((_,i)=>i%3===0)){
  sources.push({name:'D-'+r.tick,p:shift(r.pose,r.pose.hero.p.map(x=>-x))});
}
const baseFoot=runs.early.guardTargets;
const accepted=[], rejected={}, attempted={};
const counts={reference:{tries:0,valid:0},global:{tries:0,valid:0},local:{tries:0,valid:0}};
let index=0;
function test(p,residual,stage,source,options) {
  pathCheck.stop();
  const item={...c.measure(p,residual),id:'p'+String(index++).padStart(4,'0'),stage,source,options};
  counts[stage].tries++;
  if(!item.check.failures.length){
    counts[stage].valid++;
    accepted.push(item);
  }else{
    for(const f of item.check.failures)bump(rejected,f);
    for(const f of item.check.joints)bump(attempted,'joint:'+f);
    for(const [name,pair] of Object.entries(item.o.mesh)){
      if(pair?.d>domain.poseLimit)bump(attempted,'mesh:'+name);
    }
  }
  return item;
}
const sampleGuard=test(guard.p,0,'reference','guard');
for(const s of sources.slice(1))test(s.p,0,'reference',s.name);
const cold=[];
function sample(local) {
  const parent=local&&accepted.length?pick(accepted):null;
  const start=parent?{name:parent.id,p:parent.p}:pick(sources);
  const p=structuredClone(parent?start.p:guard.p), wide=!local&&rand()<.34;
  const scale=local?range([.10,.33]):range([.28,.78]);
  const positionSource=wide?pick(sources).p:start.p;
  p.bones.slice(0,9).forEach((b,i)=>{
    const name=c.names[i], ranges=domain.degreesYXZ[name];
    // コード L/R の肩・肘・手首は左右別の起点を抽選する。
    const source=!local&&rand()<.28?pick(sources).p:start.p;
    let perAxis=c.euler(source.bones[i].q);
    perAxis=perAxis.map((v,k)=>{
      const [a,b]=ranges[k];
      return wide?range([a,b]):clamp(v+jitter()*scale*(b-a),a,b);
    });
    b.q=c.quat(perAxis);
    b.p=b.p.map((v,k)=>{
      const limits=c.positionLimits[i][k];
      if(i===0) return clamp(positionSource.bones[i].p[k]+jitter()*(wide?.12:local?.035:.08),...limits);
      if(i===1||i===3||i===6)return wide?range(limits):clamp(source.bones[i].p[k]+jitter()*(local?.006:.013),...limits);
      return v;
    });
  });
  const keepFeet=local?rand()<.64:rand()<.58;
  const centers=local&&parent?c.targets(parent.o):baseFoot;
  const lifted=!keepFeet&&rand()<.19?Math.floor(rand()*2):-1;
  const requested=centers.map((f,i)=>({p:keepFeet?f.p.slice():[
    f.p[0]+jitter()*(local?.054:.12), .016+(lifted===i?range([.025,.105]):0),
    f.p[2]+jitter()*(local?.10:.253)],yaw:keepFeet?f.yaw:f.yaw+jitter()*(local?.27:.58),roll:f.roll??0}));
  const result=api.project(p,requested);
  const item=test(result.pose,result.error,local?'local':'global',start.name,{wide,keepFeet,lifted,requested});
  if(!local&&item.check.failures.length===1&&item.check.failures[0]==='mesh'&&item.o.max===.024&&cold.length<8)cold.push(item);
}
for(let i=0;i<limits.global;i++)sample(false);
stage.global=clock()-stage.acquisition;
for(let i=0;i<limits.local;i++)sample(true);
stage.local=clock()-stage.acquisition-stage.global;
console.log('探索',JSON.stringify({phase:pilot?'pilot':'search',seconds:clock(),counts,rejected}));

const id=item=>item.id;
const guardId=id(sampleGuard);
assert(accepted.includes(sampleGuard),'構えが研究制約を満たしません');
const roleCounts={load:0,front:0,finish:0};
for(const v of accepted)for(const k of Object.keys(roleCounts))if(v.role[k])roleCounts[k]++;
const representatives=[sampleGuard];
// 刃先の領域ごとの最低件数を確保し、以後は全身距離で広げる。
const reserved=Math.min(14,Math.floor(limits.roadmapVertices/5));
const roleList=Object.keys(roleCounts).map(k=>accepted.filter(v=>v.role[k]));
for(let i=0;i<reserved;i++)for(const r of roleList){
  const possible=r.filter(v=>!representatives.includes(v));
  if(possible.length)representatives.push(pick(possible));
}
const pool=accepted.filter(v=>!representatives.includes(v)).map(v=>({v,d:Math.min(...representatives.map(r=>c.distance(v,r)))}));
while(representatives.length<limits.roadmapVertices&&pool.length){
  pool.sort((a,b)=>b.d-a.d);
  const {v}=pool.shift();representatives.push(v);
  for(const p of pool)p.d=Math.min(p.d,c.distance(p.v,v));
}
const nodes=Object.fromEntries(representatives.map(v=>[v.id,v]));
const graph=new Map(representatives.map(v=>[v.id,new Set()]));
const edges=[], seen=new Set();
function summary(result) {
  const {rows,...rest}=result;
  return rest;
}
function addEdge(a,b) {
  const key=[a.id,b.id].sort().join();
  if(seen.has(key)||edges.length>=limits.roadmapEdges)return;
  seen.add(key);
  // 静止モデルの幾何用時間。入力窓に収まるかは別に旧N3の移動で測る。
  const dt=.20;
  const edge=pathCheck.edge(a,b,dt);
  edges.push({a:a.id,b:b.id,...edge});
  if(edge.strict){graph.get(a.id).add(b.id);graph.get(b.id).add(a.id);}
}
const neighbors=new Map(representatives.map(a=>[a.id,representatives.filter(v=>v!==a)
  .map(b=>[b,c.distance(a,b)]).sort((x,y)=>x[1]-y[1]).map(x=>x[0])]));
for(let i=0;i<7&&edges.length<limits.roadmapEdges;i++){
  for(const a of representatives){const b=neighbors.get(a.id)[i];if(b)addEdge(a,b);}
}
const geometric=[];
for(const a of representatives.filter(v=>v.role.load)){
  const route=staged(graph,nodes,a.id,guardId);
  if(route)geometric.push(route);
}
geometric.sort((a,b)=>a.length-b.length);
stage.graph=clock()-stage.acquisition-stage.global-stage.local;
console.log('経路',JSON.stringify({roles:roleCounts,vertices:representatives.length,edges:edges.length,
  strictEdges:edges.filter(e=>e.strict).length,geometric:geometric.length,seconds:clock()}));

const details={};
function keep(name,a,b,duration,opts) {
  const result=pathCheck.edge(a,b,duration,{...opts,detail:true});
  details[name]=result;return result;
}
const goodEdge=edges.find(e=>e.strict&&e.a===guardId)||edges.find(e=>e.strict);
if(goodEdge)keep('strict-edge',nodes[goodEdge.a],nodes[goodEdge.b],goodEdge.duration);
const failedEdge=edges.filter(e=>!e.strict&&e.summary.mesh).sort((a,b)=>b.peak.d-a.peak.d)[0];
if(failedEdge)keep('between-valid-endpoints',nodes[failedEdge.a],nodes[failedEdge.b],failedEdge.duration);
const geo=geometric[0];
if(geo) for(let i=1;i<geo.length;i++)keep('geometric-'+i,nodes[geo[i-1]],nodes[geo[i]],.20);

const inlets={}, attempts={}, timed={};
for(const [name,a] of Object.entries(entries)){
  const at=runs[name].entry.hero.p;
  // 最寄りの候補と、幾何経路へ実際につながる溜め候補の両方を対象にする。
  const candidates=representatives.map(v=>{
    const b=c.measure(shift(v.p,at));
    return {...b,id:v.id,distance:c.distance(a,b)};
  }).sort((x,y)=>x.distance-y.distance);
  const chosen=candidates.slice(0,Math.ceil(limits.portalsPerEntry*.66));
  for(const b of [...candidates.filter(x=>geometric.some(g=>g[0]===x.id)),...candidates]){
    if(chosen.length>=limits.portalsPerEntry)break;
    if(!chosen.includes(b))chosen.push(b);
  }
  const rows=chosen.map(b=>({b,result:pathCheck.edge(a,b,.10,{inlet:true})}));
  rows.sort((x,y)=>Number(y.result.strict)-Number(x.result.strict)
    ||x.result.counted.new+x.result.counted.worse-y.result.counted.new-y.result.counted.worse
    ||(x.result.tail??1)-(y.result.tail??1)||x.result.peak.d-y.result.peak.d);
  attempts[name]=rows.map(({b,result})=>({to:b.id,distance:b.distance,...result}));
  const best=rows[0];
  inlets[name]=keep('inlet-'+name,a,best.b,.10,{inlet:true});
  const next=rows.find(x=>geometric.some(g=>g[0]===x.b.id));
  const selectedRoute=next&&geometric.find(g=>g[0]===next.b.id);
  if(!selectedRoute)continue;
  // 攻撃時計は変更せず .10/.12〜.22/.30/.46 に割り当て、
  // 旧ゲームで記録した主人公の実移動に対して足・回転をもう一度測る。
  const src=runs[name].n3.filter((v,i,list)=>!i||v.clock.t>list[i-1].clock.t);
  const duration=src.at(-1).clock.dur, sp=src[0].clock.sp;
  const tr=[{t:0,p:a.p.hero.p},...src.filter(x=>x.clock.t>0).map(x=>({t:x.clock.t,p:x.pose.hero.p})),
    {t:duration,p:runs[name].recovery.hero.p}];
  const movement=t=>{
    const i=tr.findIndex(x=>x.t>=t-1e-10);
    if(i<=0)return tr[i===0?0:tr.length-1].p;
    return mix(tr[i-1].p,tr[i].p,clamp((t-tr[i-1].t)/(tr[i].t-tr[i-1].t),0,1));
  };
  const front=selectedRoute.findIndex(n=>nodes[n].role.front);
  const finish=selectedRoute.findIndex((n,i)=>i>front&&nodes[n].role.finish);
  const clocks=selectedRoute.map((_,i)=>{
    if(i<=front)return .10+.08*i/Math.max(1,front);
    if(i<=finish)return .18+.11*(i-front)/(finish-front);
    return .29+(.46-.29)*(i-finish)/(selectedRoute.length-1-finish);
  }).map(t=>t/sp);
  const plan=[a,...selectedRoute.map((k,i)=>c.measure(shift(nodes[k].p,movement(clocks[i]))))];
  const times=[0,...clocks];
  const segments=[];
  for(let i=1;i<plan.length;i++){
    const s=keep('timed-'+name+'-'+i,plan[i-1],plan[i],times[i]-times[i-1],
      {inlet:i===1,motion:t=>movement(t+times[i-1])});
    segments.push(summary(s));
  }
  timed[name]={route:selectedRoute,clocks:times,segments,gameMotion:tr,sp,
    strict:segments.every(s=>s.strict),timing:segments.every(s=>s.timing)};
}
stage.paths=clock()-stage.acquisition-stage.global-stage.local-stage.graph;
const near=entries.late.o.max===.012?entries.late:accepted.find(x=>x.o.max===.012);
assert(near,'1.2cm の境界姿勢を採取できません');
function replay(name,pose,t=0) {
  const v=c.measure(pose,0,true);
  return {name,t,pose,node:compact(v.o),fine:v.o.fine,signature:api.calibrationSignature()};
}
const calibration=[replay('guard',guard.p),replay('n3r-early-0667',bad.p,badFrame.clock.t),replay('near-012',near.p)];
const frameData=json(out,'roundtrip.json');
const transfers=[];
for(const [clip,keySet] of Object.entries({multikey:[0,10,20],lockey:[0,5,10,15,20]})){
  for(const k of keySet){
    const row=frameData[clip][k], p=structuredClone(guard.p);
    p.bones.forEach((b,i)=>{b.p=row.p[c.names[i]];b.q=row.q[c.names[i]];});
    const v=replay(clip+'-'+k,p,k/60);
    api.apply(p);
    const o=api.observation();
    const relHeadMax=Math.max(...o.world.map((b,i)=>new G.THREE.Vector3(...b.p).sub(new G.THREE.Vector3(...o.world[0].p))
      .applyQuaternion(new G.THREE.Quaternion(...o.world[0].q).invert()).divideScalar(p.root.s[1])
      .distanceTo(new G.THREE.Vector3(...row.rel[c.names[i]]))));
    transfers.push({...v,relHeadMax});
  }
}
const paths={};
for(const [name,v] of Object.entries(details)) {
  const important=new Set([0,v.rows.length-1,
    v.rows.findIndex(r=>r.time===v.peak.t),v.rows.findIndex(r=>r.time===v.tail),Math.floor(v.rows.length/2)]);
  paths[name]={...summary(v),frames:v.rows.map((r,i)=>({t:r.time,pose:r.p,node:compact(r.o),
    failures:r.failures,shot:important.has(i)}))};
}
const hints=Object.fromEntries(Object.entries(runs).map(([k,r])=>[k,{
  input:r.pressed,display:r.entrySource,trigger:r.contact,gear:entries[k].o.gear,
  pre:entries[k].check,depth:entries[k].o.mesh,feet:entries[k].o.feet,
  entry:r.entry, oldAtZero:r.n3[0].pose, oldAtEnd:r.n3.at(-1).pose, recovery:r.recovery,
  oldMotion:r.n3.map(q=>({clock:q.clock,tick:q.tick,state:q.state,stop:q.stop}))
}]));
const prefix=pilot?'pilot-':'';
const research={hash,three:sha(fs.readFileSync(path.join(data,'three.min.js'))),baseline,seed:domain.seed,limits,
  elapsed:clock(),stages:stage,counts,rejected,attempted,roleCounts,positionLimits:c.positionLimits,rules,
  bindings:{names:c.names,bind:c.bind},calibration:calibration.map(x=>({name:x.name,t:x.t,mesh:x.node.mesh,fine:x.fine})),
  entries:hints,graph:{vertices:representatives.map(id),edges,strictCount:edges.filter(e=>e.strict).length,geometric},
  attempts,timed,keptPaths:Object.fromEntries(Object.entries(details).map(([k,v])=>[k,summary(v)])),
  measuredPathSamples:pathCheck.measured(),provisional:accepted.length?'B':'C'};
save(prefix+'summary.json',research);
gzip(prefix+'map.json.gz',packed({seed:domain.seed,limits,domain,names:c.names,positionLimits:c.positionLimits,
  states:accepted,nearMisses:cold}));
gzip(prefix+'replay.json.gz',{hash,three:research.three,baseline,calibration,transfers,paths});
const pics={};
for(const [name,p] of [
  ...calibration.map(v=>[v.name,v.pose]),
  ...Object.keys(roleCounts).map(k=>[k,accepted.find(v=>v.role[k])?.p]),
  ...Object.entries(details).filter(([n])=>!n.startsWith('timed')&&!n.startsWith('geometric'))
    .map(([n,v])=>[n,v.rows.find(r=>r.time===v.peak.t).p])
]){
  if(!p)continue;
  api.apply(p);
  const m=api.polygons(), cam=runs.early.guardCam;
  m.origin=p.hero.p;
  m.camera={...cam,p:cam.p.map((x,i)=>x+p.hero.p[i])};pics[name]=m;
}
gzip(prefix+'polygons.json.gz',pics);
assert.equal(sha(read('index.html')),hash);
console.log('結果',JSON.stringify({seconds:clock(),counts,roleCounts,geometric:geometric[0],kept:Object.keys(details),paths:pathCheck.measured()}));
