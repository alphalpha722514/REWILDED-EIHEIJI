// AR-6A：早押しの角速度の原因分析。D だけを続けた時・X・AR-5 のつなぎ を、同じ刻み（240Hz）で並べ、骨ごとの局所の角速度を分ける。
// 角速度＝正規化した四元数の相対回転角（|内積| で符号の反転を除く）÷ 実際の時間差。攻撃の時計と実経過時間は別に持つ。正式な検査は使わない。
// 使い方：node tools/par-ar6/cause.cjs DATA 出力.json 名前=表.json.gz
const fs=require('node:fs'), zlib=require('node:zlib'), {open,runJob,JOBS}=require('./flow.cjs'), {ledger}=require('./ledger.cjs');
const [data,out,arg]=process.argv.slice(2), e=ledger('cause',arg), G=open(data), tab=JSON.parse(zlib.gunzipSync(fs.readFileSync(arg.split('=')[1]))), N='body chest head armL foreL handL armR foreR handR'.split(' '), LIM={armL:760,foreL:740,handL:600,armR:690,foreR:700,handR:600};
const ang=(p,q)=>{ const n=Math.hypot(...p)*Math.hypot(...q); return 2*Math.acos(Math.min(1,Math.abs(p[0]*q[0]+p[1]*q[1]+p[2]*q[2]+p[3]*q[3])/n))*180/Math.PI; }, sgn=(p,q)=>p[0]*q[0]+p[1]*q[1]+p[2]*q[2]+p[3]*q[3]<0;
const OPT={hand:{torso:.12,arm:.1,head:.08,free:.12},ki15:'ar6'}, R={};
const X=t=>{ const x=Math.min(tab.pose.length-1,t*tab.hz); return tab.pose[Math.round(x)].pose.bones; };
for(const [name,at,foe] of [['早い',.05,0],['早い空振り',.05,9],['通常',.2,0],['通常空振り',.2,9],['0.25秒',.24,0],['0.30秒',.29,0],['遅い',.32,0],['遅い空振り',.32,9]]){
  const base={press:[['N1',.1],['N2',at]],check:false,pose:'all',tailTime:.02,...(foe?{foe}:{})}, x=runJob(G,tab,{...base,fine:{id:'N3',from:0,to:.17,hz:240}},OPT), t0=x.rows.findIndex(r=>r.id==='N3'), d0=x.log.find(l=>l.N3from).N3from;
  const d=runJob(G,null,{...base,press:[['N1',.1]],fine:{id:'N2',from:Math.max(0,d0-1/60-1e-6),to:.4,hz:240}},{}), DR=d.rows.filter(r=>r.id==='N2'||r.i>0&&d.rows.some(q=>q.id==='N2')&&!r.id), k=DR.findIndex(r=>r.id==='N2'&&r.t>=d0-1e-6), D0=DR[k].pose.bones;
  const row={d0,D:{},X:{},live:{},sum:{},need:{},flips:0,clock:[]}; // D：D だけを続けた時の最大、X：候補の 0〜0.12秒の最大
  for(let i=k+1;i<DR.length&&DR[i].dt;i++) N.forEach((n,b)=>{ const v=ang(DR[i-1].pose.bones[b].q,DR[i].pose.bones[b].q)/DR[i].dt; if(DR[i].stop) return; const o=row.D[n]??=[0,0]; if(v>o[0]) row.D[n]=[Math.round(v),+(DR[i].t??0).toFixed(4)]; });
  for(let i=1;i<=.12*480;i++) N.forEach((n,b)=>{ const v=ang(tab.pose[i-1].pose.bones[b].q,tab.pose[i].pose.bones[b].q)*480; if(v>(row.X[n]?.[0]||0)) row.X[n]=[Math.round(v),+(i/480).toFixed(4)]; });
  let real=0; for(let i=t0+1;i<x.rows.length&&x.rows[i].id==='N3'&&x.rows[i].t<=.13;i++){ const a=x.rows[i-1],b=x.rows[i], dt=b.dt; real+=dt; row.clock.push([+b.t.toFixed(4),+real.toFixed(4),b.stop?1:0]); N.forEach((n,q)=>{ if(sgn(a.pose.bones[q].q,b.pose.bones[q].q)) row.flips++; const v=ang(a.pose.bones[q].q,b.pose.bones[q].q)/dt; if(v>(row.live[n]?.[0]||0)) row.live[n]=[Math.round(v),+b.t.toFixed(4)]; }); }
  // 理論の下限：切り替えの瞬間の D の姿勢から、時刻 T の X の姿勢まで、等速の最短の回り方で行く速さ（これより低い速さは、どんなつなぎ方でも無い）
  for(const n of Object.keys(LIM)){ const b=N.indexOf(n), f=T=>ang(D0[b].q,X(T)[b].q)/T; row.need[n]={at:Object.fromEntries([.06,.08,.1,.12,.14].map(T=>[T,Math.round(f(T))])),angle12:Math.round(f(.12)*.12),firstUnder:null}; for(let T=.02;T<=.3;T+=.0025) if(f(T)<=LIM[n]){ row.need[n].firstUnder=+T.toFixed(4); break; } }
  R[name]=row; const s=o=>['armL','foreL','handL','armR'].map(n=>n+' '+(o[n]||[0,0]).join('@')).join('  ');
  console.log(`\n## ${name} D ${d0}秒　符号の反転 ${row.flips}　時計と実時間 ${row.clock.at(-1)}`); console.log('  D だけ   ',s(row.D)); console.log('  X だけ   ',s(row.X)); console.log('  AR-5     ',s(row.live)); console.log('  下限(°/s) ',['armL','foreL','handL','armR'].map(n=>`${n} 差${row.need[n].angle12}° 0.08:${row.need[n].at[.08]} 0.10:${row.need[n].at[.1]} 0.12:${row.need[n].at[.12]} 上限内に入る時刻${row.need[n].firstUnder}`).join(' | ')); }
fs.writeFileSync(out,JSON.stringify(R)); e.exit=0;
