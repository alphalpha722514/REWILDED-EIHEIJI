// AR-3 工程D：3つの出口。連携（0.30秒で第一段へ）・通常の終わり（戻りの続き。motion.cjs）・移動（終わった直後に歩き出す）。
// 第一段と歩きは、候補の足の位置を渡して本編の関数が動かした物。そこへの混ぜだけが研究用（上体は 0.12秒＝本編の PAR_BODY97.blendOut で混ぜ、脚は本編の足の目標で解き直す）。
// 本編の今の p97Blend は回転が混ざらない（KI-15）。その値は gameMove に別に採る。
const {recorder}=require('./env.cjs'), {soft5}=require('./motion.cjs'), {mix,clean}=require('../par-ar2/lib.cjs');
const PRESS=[{after:'N1',t:.10},{after:'N2',t:.32}], END=28/60; // 60Hz で攻撃が終わる更新の時計 0.4667秒
function toeOf(env,p){ env.api.apply(p); return env.c.targets({feet:env.api.feetInfo()}).map(f=>({toe:f.p,yaw:f.yaw})); }
function recordExits(env,data,m){ const rec=recorder(data), a=m.at(.30).pose, b=m.at(END).pose, move={after:0,x:0,z:1};
  return {chain:rec({presses:[...PRESS,{after:'N3',t:.10}],frames:110,rig:{at:'N1',feet:toeOf(env,a)}}),move:rec({presses:PRESS,frames:120,rig:{at:'end',feet:toeOf(env,b)},move}),gameMove:rec({presses:PRESS,frames:120,rig:{at:'end',feet:toeOf(env,b),bones:b.bones},move})}; }
function exits(env,m,R,{blend=.12}={}){ const {c,api,G}=env, T=G.THREE, last=(x,i,l)=>i===l.length-1||l[i+1].k>x.k;
  const pick=(rows,from,key)=>rows.slice(from).filter(x=>key(x)!=null).map(x=>({k:key(x),pose:x.pose})).filter(last), cut=R.chain.rows.findIndex((x,i)=>x.clock?.id==='N1'&&i>30), end=r=>r.rows.findIndex((x,i)=>i>30&&!x.clock&&r.rows[i-1].clock?.id==='N3');
  const e=end(R.move), t0=R.move.rows[e].time, N1=pick(R.chain.rows,cut,x=>x.clock?.id==='N1'?x.clock.t:null), W=pick(R.move.rows,e,x=>x.time-t0);
  const find=(L,t)=>{ const i=L.findIndex(x=>x.k>=t-1e-9); if(i<=0) return L[Math.max(0,i)].pose; const a=L[i-1],b=L[i]; return c.interpolate(a.pose,b.pose,(t-a.k)/(b.k-a.k)); }, goals=p=>{ api.apply(p); return c.targets({feet:api.feetInfo()}); };
  const into=(L,start)=>t=>{ const n=find(L,t), goal=goals(n); if(t>=blend) return {pose:n,residual:0,goal}; const a=m.at(Math.min(start+t,m.duration)).pose, u=soft5(t/blend), p=structuredClone(n);
    p.bones=a.bones.map((v,i)=>i<9?{p:mix(v.p,n.bones[i].p,u),q:new T.Quaternion(...v.q).slerp(new T.Quaternion(...n.bones[i].q),u).normalize().toArray(),s:v.s}:n.bones[i]); for(const k of ['hip','pivot','mesh','rig']) p[k]={p:mix(a[k].p,n[k].p,u),q:new T.Quaternion(...a[k].q).slerp(new T.Quaternion(...n[k].q),u).normalize().toArray(),s:n[k].s}; const q=api.project(p,goal); return {pose:q.pose,residual:q.error,goal}; };
  return {chain:into(N1,.30),move:into(W,END),N1,walk:W,END,gameMove:R.gameMove.rows.slice(end(R.gameMove))}; }
module.exports={exits,recordExits,END};
if(require.main===module){ const fs=require('node:fs'), {environment,read}=require('./env.cjs'), {builder}=require('./motion.cjs'), [data,file,out]=process.argv.slice(2), env=environment(data), m=builder(env,JSON.parse(read('docs/par/ar3/entries.json')))(JSON.parse(fs.readFileSync(file,'utf8')).motion); fs.writeFileSync(out,JSON.stringify(clean(recordExits(env,data,m)))); console.log(out); }
