// AR-4：候補を live.js 用の表にする。姿勢は 1/240秒ごと（0〜0.72秒）、刃の線は 1/1920秒ごと（主人公から見た鋼の刃元・刃先と、主人公の前への移動）。
const fs=require('node:fs'), zlib=require('node:zlib'), {environment,read,clean}=require('../par-ar3/env.cjs'), {builder}=require('../par-ar3/motion.cjs');
function table(env,m){ const {api}=env, ends=env.evaluate('__n3rMotion.endpoints()').map(v=>v.clone()), mesh=env.evaluate('weaponMesh'), pose=[], line=[], h0=m.hero(0);
  for(let i=0;i<=173;i++){ const t=Math.min(i/240,m.duration), x=m.at(t); pose.push({t,pose:x.pose,hero:x.pose.hero.p,feet:x.goal.map(g=>({p:g.p,yaw:g.yaw}))}); }
  for(let i=0;i<=.27*1920;i++){ const p=m.at(i/1920).pose, h=p.hero.p; api.apply(p); const [a,b]=ends.map(v=>mesh.localToWorld(v.clone()).toArray().map((x,k)=>x-h[k])); line.push([...a,...b,h[2]-h0[2]].map(x=>+x.toFixed(6))); }
  return clean({pose,line,lineHz:1920,guard:env.c.guard}); }
module.exports={table};
if(require.main===module){ const {ledger}=require('./ledger.cjs'), [data,out,file,key]=process.argv.slice(2), e=ledger('table',file), env=e.watch(environment(data)); let J=JSON.parse(fs.readFileSync(file,'utf8')); if(key) J=J[key]; const m=builder(env,JSON.parse(read('docs/par/ar3/entries.json')))(J.motion); fs.writeFileSync(out,zlib.gzipSync(JSON.stringify(table(env,m)))); console.log(out,fs.statSync(out).size); }
