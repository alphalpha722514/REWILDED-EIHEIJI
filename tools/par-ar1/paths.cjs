const {domain,flatDistance,mix,lerp,smooth,round}=require('./constraints.cjs');

function shift(p,d) {
  const s=structuredClone(p);s.hero.p=s.hero.p.map((x,i)=>x+d[i]);return s;
}

function checker(api,c,clock) {
  let measured=0;
  const stop=()=>{if(clock()>domain.maxSeconds)throw Error('探索の時間上限');};
  function edge(a,b,duration,{inlet=false,motion=null,detail=false}={}) {
    const starts=c.targets(a.o), ends=c.targets(b.o), changes=starts.map((v,i)=>flatDistance(v.p,ends[i].p)>.006);
    // 支持足は画面上の主人公の移動に追随させず、世界で固定する。
    const reverse=Boolean(a.id&&b.id&&a.id>b.id);
    const walk=(t,i)=>{
      const one=starts[i], two=ends[i];
      if(!changes[i])return {p:mix(one.p,two.p,smooth(t)),yaw:lerp(one.yaw,two.yaw,smooth(t)),roll:lerp(one.roll,two.roll,smooth(t))};
      const first=reverse?i===1:i===0;
      const start=changes.every(Boolean)?first?.06:.52:.14;
      const finish=changes.every(Boolean)?first?.48:.94:.86;
      const u=smooth((t-start)/(finish-start)), p=mix(one.p,two.p,u);
      p[1]+=.055*Math.sin(Math.PI*u);
      return {p,yaw:lerp(one.yaw,two.yaw,u),roll:lerp(one.roll,two.roll,u)};
    };
    const refs=a.o.mesh, data=new Map();
    function frame(i) {
      if(data.has(i))return data.get(i);
      stop();
      const u=i/ticks, time=round(u*duration), ease=smooth(u);
      const p=i===0?structuredClone(a.p):i===ticks?structuredClone(b.p):c.interpolate(a.p,b.p,ease);
      let r=0, out=p;
      if(motion)p.hero.p=motion(time);
      if(i>0&&(i<ticks||motion)){
        const q=api.project(p,starts.map((_,j)=>walk(u,j)));
        out=q.pose;r=q.error;
        if(inlet&&u<.35){
          out.bones.splice(9,6,...c.interpolate(p,out,smooth(u/.35)).bones.slice(9));
          api.apply(out);
          r=Math.max(...api.feetInfo().map((f,j)=>{
            const target=walk(u,j).p;
            return Math.hypot(...f.target.map((x,k)=>x-target[k]));
          }));
        }
      }
      const item=c.measure(out,r);measured++;
      const failures=item.check.failures.slice();
      const actual=c.targets(item.o);
      const slip=Math.max(0,...item.check.support.map(j=>flatDistance(actual[j].p,walk(u,j).p)));
      if(slip>domain.plantSlip)failures.push('slip');
      if(i>0&&i<ticks&&!item.check.support.some(j=>walk(u,j).p[1]<=Math.max(starts[j].p[1],ends[j].p[1])+.008))failures.push('plantPhase');
      const issues={inherited:[],new:[],worse:[],strict:[]};
      for(const [k,v] of Object.entries(item.o.mesh)){
        if(!v||v.d<=domain.poseLimit||v.d===undefined) continue;
        const baseline=inlet?(refs[k]?.d??0):0;
        if(baseline<=domain.poseLimit)issues.new.push(k);
        else if(v.d>baseline)issues.worse.push(k);
        else issues.inherited.push(k);
      }
      if(item.o.max<=domain.poseLimit)issues.strict.push('mesh');
      const rec={...item, time,failures,slip,issues}; data.set(i,rec);
      return rec;
    }
    const ticks=Math.max(1,Math.ceil(duration*120-1e-8))*4;
    for(let i=0;i<=ticks;i+=4)frame(i);
    for(let i=0;i<ticks;i+=4){
      const x=frame(i), y=frame(i+4), t=x.time;
      const turn=x.p.bones.slice(0,9).some((b,j)=>c.angle(b.q,y.p.bones[j].q)>4);
      const close=x.o.max>=.012||y.o.max>=.012;
      const movingBlade=flatDistance(x.o.blade[1],y.o.blade[1])>.035;
      if(turn||close||movingBlade||(inlet&&t<.075))frame(i+2);
      if(turn||(inlet&&t+.009>=.03&&t<=.07)) {frame(i+1);frame(i+3);}
    }
    const rows=[...data.entries()].sort((a,b)=>a[0]-b[0]).map(x=>x[1]);
    const speed={}, summary={};
    for(const r of rows){
      for(const failure of r.failures){
        summary[failure]??={count:0,first:r.time,last:r.time};summary[failure].count++;summary[failure].last=r.time;
      }
    }
    const rates={bladeMps:0,sheathMps:0,bladeDegPerSec:0};
    let supportChanges=0, maxPlantStep=0;
    for(let i=1;i<rows.length;i++){
      const x=rows[i-1],y=rows[i],dt=y.time-x.time;
      for(const name of Object.keys(domain.jointDegPerSec)){
        const k=c.names.indexOf(name), v=c.angle(x.p.bones[k].q,y.p.bones[k].q)/dt;
        speed[name]=Math.max(speed[name]??0,v);
      }
      rates.bladeMps=Math.max(rates.bladeMps,Math.hypot(...x.o.blade[1].map((v,j)=>v-y.o.blade[1][j]))/dt);
      rates.sheathMps=Math.max(rates.sheathMps,Math.hypot(...x.o.gear.sheathMount.map((v,j)=>v-y.o.gear.sheathMount[j]))/dt);
      const dot=x.o.dir.reduce((v,n,j)=>v+n*y.o.dir[j],0);
      rates.bladeDegPerSec=Math.max(rates.bladeDegPerSec,Math.acos(Math.min(1,Math.max(-1,dot)))*180/Math.PI/dt);
      if(x.check.support.join()!==y.check.support.join())supportChanges++;
      const same=x.check.support.filter(j=>y.check.support.includes(j));
      if(!same.length){
        summary.supportHandoff??={count:0,first:y.time};
        summary.supportHandoff.count++;summary.supportHandoff.last=y.time;
      }
      for(const j of same)maxPlantStep=Math.max(maxPlantStep,flatDistance(x.o.feet[j].target,y.o.feet[j].target));
    }
    const counted={inherited:0,new:0,worse:0,strictMesh:0}, issueRanges={};
    for(const r of rows){
      for(const k of ['inherited','new','worse']){
        if(r.issues[k].length)counted[k]++;
        for(const part of r.issues[k]){
          const key=k+':'+part, depth=r.o.mesh[part].d;
          issueRanges[key]??={count:0,first:r.time,peakAt:r.time,peak:depth};
          const row=issueRanges[key];row.count++;row.last=r.time;
          if(depth>row.peak){row.peak=depth;row.peakAt=r.time;}
        }
      }
      if(r.issues.strict.length)counted.strictMesh++;
    }
    const max=rows.reduce((x,y)=>x.o.max>=y.o.max?x:y);
    const overspeed=Object.keys(speed).filter(k=>speed[k]>domain.jointDegPerSec[k]+1e-6);
    const strict=Object.keys(summary).length===0;
    const tail=rows.find((_,i)=>rows.slice(i).every(r=>r.failures.length===0));
    return {strict,timing:strict&&overspeed.length===0,duration,samples:rows.length,summary,speed,overspeed,rates,
      supportChanges,maxPlantStep,counted,issueRanges,tail:tail?.time??null,
      peak:{t:max.time,d:max.o.max,parts:max.o.parts},rows:detail?rows:undefined};
  }
  return {edge,stop,measured:()=>measured};
}

function staged(graph, nodes, first, target) {
  if(first===target)return null;
  const queue=[[first,0]], came=new Map([[first+':0',null]]);
  function nextStage(stage,id) {
    if(stage===0&&nodes[id].role.front)return 1;
    if(stage===1&&nodes[id].role.finish)return 2;
    return stage;
  }
  const key=(id,s)=>id+':'+s;
  for(let i=0;i<queue.length;i++){
    const [v,s]=queue[i];
    if(v===target&&s===2){
      const result=[];
      for(let p=key(v,s);p!==null;p=came.get(p))result.push(p.split(':')[0]);
      return result.reverse();
    }
    for(const w of graph.get(v)||[]){
      if(w===target&&s!==2)continue;
      const stage=nextStage(s,w), k=key(w,stage);
      if(came.has(k))continue;
      came.set(k,key(v,s));queue.push([w,stage]);
    }
  }
  return null;
}
const compact=o=>({mesh:o.mesh,max:o.max,feet:o.feet,blade:o.blade,dir:o.dir,gear:o.gear});
module.exports={checker,shift,staged,compact};
