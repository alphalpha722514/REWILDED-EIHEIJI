// AR-5：KI-15 の直し（p97Blend の目標を先に写す）を入れた時と入れない時で、全部の骨・鉈を1コマずつ比べ、違いが出た区間を書く。攻撃の体が変わっていない証拠に使う。
// 使い方：node tools/par-ar5/blendproof.cjs three.min.jsのフォルダ 出力.json
const fs=require('node:fs'), {open,runJob,JOBS}=require('./flow.cjs'), {ledger}=require('./ledger.cjs');
const [data,out]=process.argv.slice(2), e=ledger('blendproof','KI-15 on/off'), names=['n1','n1Miss','n1walk','n1run','n1runSide','d','dMiss','dwalk','drun','drunSide','n1dodge','ddodge','idleRun','idleWalk'], G=open(data), R=[];
const run=(j,fix)=>runJob(G,null,{...JOBS[j],check:false,pose:'all'},fix?{blendFix:'slerp'}:{});
const flat=p=>{ const o=[]; const w=v=>{ if(typeof v==='number') o.push(v); else if(v&&typeof v==='object') for(const k of Object.keys(v).sort()) w(v[k]); }; w(p); return o; };
for(const j of names){ const a=run(j,false), b=run(j,true), seg={}; let n=0; for(let i=0;i<Math.min(a.rows.length,b.rows.length);i++){ const x=a.rows[i], y=b.rows[i], u=flat(x.pose), v=flat(y.pose); let d=u.length===v.length?0:9; for(let k=0;k<u.length;k++) d=Math.max(d,Math.abs(u[k]-v[k])); const id=x.id?'攻撃 '+x.id:x.phase==='tail'?'戻り':'自由', s=seg[id]??={frames:0,differ:0,max:0,at:[]}; s.frames++; if(d>1e-9){ s.differ++; s.at.push(x.key||i); } s.max=Math.max(s.max,d); n++; }
  for(const s of Object.values(seg)) s.at=s.at.length?[s.at[0],s.at.at(-1)]:[]; R.push({job:j,frames:[a.rows.length,b.rows.length],seg,sameEvents:JSON.stringify(a.events)===JSON.stringify(b.events)}); console.log(j,a.rows.length===b.rows.length?'':'コマ数が違う',a.rows[0].pose?'':'姿勢なし',Object.entries(seg).map(([k,s])=>`${k} ${s.frames}コマ中 違い${s.differ}${s.differ?' '+s.at.join('〜')+' 最大'+s.max.toFixed(3):''}`).join(' / '),'始まり・命中',JSON.stringify(a.events)===JSON.stringify(b.events)?'同じ':'違う'); }
fs.writeFileSync(out,JSON.stringify(R)); e.exit=0;
