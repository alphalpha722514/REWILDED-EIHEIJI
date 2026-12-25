// AR-7：候補（本体）と、入口ごとの動き（B案）を live.js 用の表にする。本体は 1/480秒ごと（0〜0.72秒）の姿勢。入口ごとの動きは、骨9本の回転と骨盤の位置だけ（0〜0.46秒）。
// 使い方：node tools/par-ar7/table.cjs DATA 出力.json.gz 本体.json [入口=D の時計=案.json …]
const fs=require('node:fs'), zlib=require('node:zlib'), {environment,read,clean}=require('../par-ar3/env.cjs'), {builder}=require('./motion.cjs');
const entries=()=>JSON.parse(read(fs.existsSync('docs/par/ar7/entries.json')?'docs/par/ar7/entries.json':'docs/par/ar3/entries.json'));
function table(env,C,L=[]){ const E=entries(), B=builder(env,E), m=B(C), hz=480, pose=[], e=E[C.entry]; for(let i=0;i<=346;i++){ const t=Math.min(i/hz,m.duration), x=m.at(t); pose.push({pose:x.pose,hero:x.pose.hero.p}); }
  const r=(v,k)=>+v.toFixed(k), list=L.map(({d0,motion})=>{ const q=[], p=[], b=B(motion); for(let i=0;i<=221;i++){ const x=b.at(i/hz).pose.bones; q.push(x.slice(0,9).flatMap(o=>o.q.map(v=>r(v,6)))); p.push(x[0].p.map(v=>r(v,6))); } return {d0,hz,q,p}; }).sort((a,b)=>a.d0-b.d0);
  return clean({hz,pose,feet:C.feet,rest:e.guardFeet.map(f=>({x:f.p[0]-e.guardHero[0],z:f.p[2]-e.guardHero[2]})),guard:env.c.guard,guardPose:JSON.parse(read('docs/par/ar5/guard-pose.json')).pose,...(list.length?{entries:list}:{})}); }
module.exports={table};
if(require.main===module){ const {ledger}=require('./ledger.cjs'), [data,out,file,...L]=process.argv.slice(2), e=ledger('table',file), env=e.watch(environment(data)), rd=f=>JSON.parse(fs.readFileSync(f,'utf8')).motion; fs.writeFileSync(out,zlib.gzipSync(JSON.stringify(table(env,rd(file),L.map(x=>{ const [,d0,f]=x.split('='); return {d0:+d0,motion:rd(f)}; }))))); console.log(out,fs.statSync(out).size); }
