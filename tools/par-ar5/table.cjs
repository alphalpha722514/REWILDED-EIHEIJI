// AR-5：候補を live.js 用の表にする。姿勢は 1/480秒ごと（0〜0.72秒）。足は予定（plants）のまま渡し、本当の足から計算させる。
const fs=require('node:fs'), zlib=require('node:zlib'), {environment,read,clean}=require('../par-ar3/env.cjs'), {builder}=require('./motion.cjs');
function table(env,C){ const E=JSON.parse(read('docs/par/ar3/entries.json')), m=builder(env,E)(C), hz=480, pose=[], e=E[C.entry]; for(let i=0;i<=346;i++){ const t=Math.min(i/hz,m.duration), x=m.at(t); pose.push({pose:x.pose,hero:x.pose.hero.p}); }
  return clean({hz,pose,feet:C.feet,rest:e.guardFeet.map(f=>({x:f.p[0]-e.guardHero[0],z:f.p[2]-e.guardHero[2]})),guard:env.c.guard,guardPose:JSON.parse(read('docs/par/ar5/guard-pose.json')).pose}); }
module.exports={table};
if(require.main===module){ const {ledger}=require('./ledger.cjs'), [data,out,file,key]=process.argv.slice(2), e=ledger('table',file), env=e.watch(environment(data)); let J=JSON.parse(fs.readFileSync(file,'utf8')); if(key) J=J[key]; fs.writeFileSync(out,zlib.gzipSync(JSON.stringify(table(env,J.motion)))); console.log(out,fs.statSync(out).size); }
