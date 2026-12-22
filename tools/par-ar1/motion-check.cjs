// 固定位置で選んだ入口経路の終点に、既存 N3 の移動を重ねて最初の 100ms を再測定。
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const {open,argsFor,json,out,save}=require('./runtime.cjs');
const {tools,domain,clamp,mix}=require('./constraints.cjs');
const {checker,shift,compact}=require('./paths.cjs');
const {data}=argsFor('motion-check.cjs');
const filename=path.join(out,'replay.json.gz');
const pack=JSON.parse(zlib.gunzipSync(fs.readFileSync(filename)));
const summary=json(out,'summary.json');
const G=open(data), runs={};
let api;
const t0=performance.now();
const clock=()=> (performance.now()-t0)/1000;
for(const [key,t] of Object.entries({early:.05,normal:.20,late:.32})){
  const scenario=G.scenario(t);
  api??=scenario.api;
  runs[key]=scenario.run;
}
const c=tools(G.THREE,api,runs), pathCheck=checker(api,c,clock);
const info={}, partial={};
function near(a,b){
  if(typeof a==='number')return Math.abs(a-b)<1e-12;
  if(!a||typeof a!=='object')return a===b;
  return Boolean(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>near(a[k],b[k]));
}
function keep(name,rows,result){
  const photo=new Set([0,rows.length-1,rows.findIndex(r=>r.time===result.peak.t),
    rows.findIndex(r=>r.time===result.tail),Math.floor(rows.length/2)]);
  pack.paths[name]={...result,frames:rows.map((r,i)=>({
    t:r.time,pose:r.p,node:compact(r.o),failures:r.failures,shot:photo.has(i)
  }))};
}
for(const [key,run] of Object.entries(runs)){
  const a=c.measure(run.entry), fixed=pack.paths['inlet-'+key];
  assert(near(a.p,fixed.frames[0].pose),'入口の再取得が一致しません');
  const timeline=[{t:0,p:run.entry.hero.p}];
  for(const row of run.n3){
    if(row.clock.t>timeline.at(-1).t)timeline.push({t:row.clock.t,p:row.pose.hero.p});
  }
  const duration=.10/run.n3[0].clock.sp;
  function motion(t){
    const i=timeline.findIndex(x=>x.t>=t-1e-9);
    if(i===0)return timeline[0].p;
    assert(i>0,'既存の攻撃のサンプル外です');
    const lo=timeline[i-1], hi=timeline[i];
    return mix(lo.p,hi.p,clamp((t-lo.t)/(hi.t-lo.t),0,1));
  }
  const end=motion(duration);
  const b=c.measure(shift(fixed.frames.at(-1).pose,end.map((x,i)=>x-a.p.hero.p[i])));
  const {rows,...result}=pathCheck.edge(a,b,duration,{inlet:true,motion,detail:true});
  assert(near(rows[0].p,a.p),'t=0 の入口が一致しません');
  info[key]={...result,moveAtEndM:end.map((v,i)=>v-a.p.hero.p[i]),limit:domain.poseLimit};
  keep('timed-inlet-'+key,rows,result);
}
// 抜けに達する辺を最大2本再生する。向きの逆もその向きで再検査する。
const map=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(out,'map.json.gz'))));
const byId=Object.fromEntries(map.states.map(p=>[p.id,p]));
for(const role of ['load','front']){
  const pair=summary.graph.edges.filter(e=>e.strict).map(e=>[byId[e.a],byId[e.b]])
    .map(([a,b])=>a.role[role]?[a,b]:[b,a]).find(([a,b])=>a.role[role]&&b.role.finish);
  if(!pair)continue;
  const [a,b]=pair.map(v=>({...c.measure(v.p),id:v.id}));
  const {rows,...result}=pathCheck.edge(a,b,.20,{detail:true});
  const name=role+'-to-finish';
  partial[name]={from:a.id,to:b.id,...result,
    roleSamples:Object.fromEntries(['load','front','finish'].map(k=>[k,rows.filter(r=>r.role[k]).map(r=>r.time)]))};
  keep(name,rows,result);
}
save('timed-inlets.json',{environment:'node',seconds:clock(),origin:'実際の旧N3の移動を60Hzから線形補間',
  indexSHA256:summary.hash,measured:pathCheck.measured(),entries:info,partial});
fs.writeFileSync(filename,zlib.gzipSync(JSON.stringify(pack)));
console.log(JSON.stringify({seconds:clock(),samples:pathCheck.measured(),entries:Object.keys(info)}));
