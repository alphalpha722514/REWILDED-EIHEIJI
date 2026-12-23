// AR-2 工程A：AR-1 の元の生成式を再現できるかを、保存した168点と照合する。使い方：node tools/par-ar2/reproduce.cjs DATA 出力.json
const fs=require('node:fs'), {environment,maker,gz,clean}=require('./lib.cjs');
const [data,out]=process.argv.slice(2), t0=performance.now(), env=environment(data), setup=(performance.now()-t0)/1000;
const pack=gz('docs/par/ar1/replay.json.gz'), SPEC=require('./paths.json');
const gap=(a,b)=>typeof a==='number'&&typeof b==='number'?Math.abs(a-b):a&&typeof a==='object'?(Object.keys(a).length===Object.keys(b||{}).length?Math.max(0,...Object.keys(a).map(k=>gap(a[k],b[k]))):Infinity):a===b?0:Infinity;
const result={}; let n=0; const t1=performance.now();
for(const [name,s] of Object.entries(SPEC)){ const p=pack.paths[name], f=p.frames, m=maker(env,{p:f[0].pose,id:s.from},{p:f.at(-1).pose,id:s.to},p.duration,{inlet:!!s.inlet}), ticks=Math.max(1,Math.ceil(p.duration*120-1e-8))*4;
  let pose=0,time=0,fail=0,mesh=0,feet=0; for(const x of f){ const i=Math.round(x.t/p.duration*ticks), r=m.measure(i/ticks); n++;
    pose=Math.max(pose,gap(r.p,clean(x.pose))); time=Math.max(time,Math.abs(r.time-x.t)); fail+=JSON.stringify(r.failures)!==JSON.stringify(x.failures);
    for(const [k,v] of Object.entries(r.o.mesh)) if(!['weapon_torso','weapon_head','weapon_legs','blade_arms','weapon_sheath'].includes(k)) mesh+=gap(clean(v),x.node.mesh[k])!==0; feet=Math.max(feet,gap(clean(r.o.feet),x.node.feet)); }
  result[name]={samples:f.length,poseDiff:pose,timeDiff:time,failureDiff:fail,meshDiff:mesh,feetDiff:feet,reverse:m.reverse,windows:m.windows,events:m.events}; }
const report={setupSeconds:setup,msPerSample:(performance.now()-t1)/n,samples:n,ok:Object.values(result).every(r=>r.poseDiff===0&&r.timeDiff===0&&!r.failureDiff&&!r.meshDiff&&r.feetDiff===0),paths:result,fixed:env.fixed};
fs.writeFileSync(out,JSON.stringify(report,null,1)); console.log(JSON.stringify(report,null,1).slice(0,3500));
