// AR-6（AR-3 の motion.cjs の写し。違いは、踏み替えごとに足の高さ〔plants の lift〕を決められる事だけ。V では同じ姿勢になる）
// AR-3 の動き。候補の JSON から、第三段の時計 t（秒。0＝D から切り替わった瞬間）の全身の姿勢を作る。
// AR-2 の candidate.cjs との違い（根本）：
//  1) 始まりは「最後に表示された D（0.3333秒）」でなく、切替の瞬間の D（0.35秒）。位置だけでなく、その時の D の骨の速さから始める（1コマの静止が無い）。
//  2) 上体は、骨ごとの回転ベクトルの3次スプライン（速さも加速度もキーで途切れない）。キーで止まらない。
//  3) 脚は最初から最後まで本編の nataLegIK だけで解く。入口の脚と混ぜる処理（legBlend）は無い（入口の足の目標で解けば D と同じ脚になる）。
//  4) 攻撃の時計は 0.46秒のまま。その後は、採用済みの第一段と D と同じ「戻りの続き」（PAR_BODY97.tail＝0.72秒まで。操作は止めない）で構えに戻る。
// JSON：{entry:'late', keys:[{t, pel:[x,y,z], rot:{骨:[x,y,z] 度 YXZ}}, …], feet:[{lift, plants:[{from,to,rel:'entry'|[x,z,yaw]}]}, …]（0＝体の右）, tail:0.72 }。最後のキー（t＝tail）は構え。
const {domain,flatDistance,mix,lerp,round,clean,oldMotion}=require('../par-ar2/lib.cjs');
const UPPER=['body','chest','head','armL','foreL','handL','armR','foreR','handR'], KEEP=['hip','pivot','mesh','rig'];
const soft5=u=>{ u=Math.min(1,Math.max(0,u)); return u*u*u*(10-15*u+6*u*u); };
// 3次スプライン（両端の速さを指定）。y は [点][成分]
function spline(t,y,v0,v1){ const n=t.length, h=t.slice(1).map((x,i)=>x-t[i]), K=y[0].length, m=Array.from({length:n},()=>Array(K).fill(0));
  const a=Array(n).fill(0), b=Array(n).fill(0), c=Array(n).fill(0); a[0]=0; b[0]=2*h[0]; c[0]=h[0]; for(let i=1;i<n-1;i++){ a[i]=h[i-1]; b[i]=2*(h[i-1]+h[i]); c[i]=h[i]; } a[n-1]=h[n-2]; b[n-1]=2*h[n-2];
  for(let k=0;k<K;k++){ const d=Array(n); d[0]=6*((y[1][k]-y[0][k])/h[0]-v0[k]); for(let i=1;i<n-1;i++) d[i]=6*((y[i+1][k]-y[i][k])/h[i]-(y[i][k]-y[i-1][k])/h[i-1]); d[n-1]=6*(v1[k]-(y[n-1][k]-y[n-2][k])/h[n-2]);
    const cp=Array(n), dp=Array(n); cp[0]=c[0]/b[0]; dp[0]=d[0]/b[0]; for(let i=1;i<n;i++){ const w=b[i]-a[i]*cp[i-1]; cp[i]=c[i]/w; dp[i]=(d[i]-a[i]*dp[i-1])/w; } m[n-1][k]=dp[n-1]; for(let i=n-2;i>=0;i--) m[i][k]=dp[i]-cp[i]*m[i+1][k]; }
  return s=>{ let i=0; while(i<n-2&&s>t[i+1]) i++; const A=(t[i+1]-s)/h[i], B=(s-t[i])/h[i]; return y[i].map((_,k)=>A*y[i][k]+B*y[i+1][k]+((A*A*A-A)*m[i][k]+(B*B*B-B)*m[i+1][k])*h[i]*h[i]/6); }; }
function builder(env,entries){
  const {api,c}=env, T=env.G.THREE, N=c.names, Q=q=>new T.Quaternion(...q).normalize();
  const log=q=>{ if(q.w<0) q=new T.Quaternion(-q.x,-q.y,-q.z,-q.w); const s=Math.hypot(q.x,q.y,q.z); if(s<1e-12) return [2*q.x,2*q.y,2*q.z]; const a=2*Math.atan2(s,q.w)/s; return [q.x*a,q.y*a,q.z*a]; };
  const exp=v=>{ const a=Math.hypot(...v); if(a<1e-12) return new T.Quaternion(v[0]/2,v[1]/2,v[2]/2,1).normalize(); const s=Math.sin(a/2)/a; return new T.Quaternion(v[0]*s,v[1]*s,v[2]*s,Math.cos(a/2)); };
  const old={};
  return function build(C){
    const E=entries[C.entry], tail=C.tail??.72, guard=c.guard, H=old[C.entry]??=oldMotion(env,E.run||C.entry), hero=s=>H.at(Math.min(s,H.duration)), h0=hero(0), hEnd=hero(H.duration);
    const mid=C.keys.map(k=>k.t), t=[0,...mid,tail]; if(t.some((x,i)=>i&&x<=t[i-1]+1e-9)) throw Error('キーの時刻の順');
    // 骨ごとの曲線。基準の向きは真ん中のキー。回転ベクトルは前のキーから近い方を選ぶ
    const curve=UPPER.map((n,i)=>{ const qs=[Q(E.pose.bones[i].q),...C.keys.map(k=>Q(c.quat(k.rot[n]))),Q(guard.bones[i].q)], ref=qs[Math.min(qs.length-1,C.ref??3)].clone(), ri=ref.clone().conjugate(), y=qs.map(q=>log(ri.clone().multiply(q)));
      // 始まりの速さ：D の前後1コマ（切替の瞬間の前と後）の姿勢の、同じ回転ベクトルでの中心差分
      const a=log(ri.clone().multiply(Q(E.before.bones[i].q))), b=log(ri.clone().multiply(Q(E.after.bones[i].q))), v0=a.map((x,k)=>(b[k]-x)/(E.gap*2)), f=spline(t,y,v0,[0,0,0]); return s=>ref.clone().multiply(exp(f(s))).normalize().toArray(); });
    const pel=spline(t,[E.pose.bones[0].p,...C.keys.map(k=>k.pel),guard.bones[0].p],E.pose.bones[0].p.map((_,k)=>(E.after.bones[0].p[k]-E.before.bones[0].p[k])/(E.gap*2)),[0,0,0]);
    const settle=C.settle??.30, tr=(a,b,s)=>{ const u=soft5(s/settle); return {p:mix(a.p,b.p,u),q:Q(a.q).slerp(Q(b.q),u).normalize().toArray(),s:mix(a.s,b.s,u)}; };
    const start=E.feet, rest=E.guardFeet.map(f=>({p:[f.p[0]-E.guardHero[0]+hEnd[0],f.p[1],f.p[2]-E.guardHero[2]+hEnd[2]],yaw:f.yaw,roll:0}));
    const feet=C.feet.map((f,j)=>({lift:f.lift,skew:f.skew??1,plants:f.plants.map(p=>({from:p.from,to:p.to??tail,lift:p.lift,...(p.at==='entry'?{p:start[j].p,yaw:start[j].yaw,roll:start[j].roll||0}:{p:[rest[j].p[0]+(p.dx||0),rest[j].p[1],rest[j].p[2]+(p.dz||0)],yaw:rest[j].yaw+(p.yaw||0)*Math.PI/180,roll:0})}))}));
    const walk=(s,j)=>{ const l=feet[j].plants, on=l.find(p=>s>=p.from-1e-12&&s<=p.to+1e-12); if(on) return {p:on.p.slice(),yaw:on.yaw,roll:on.roll,plant:true}; const i=l.findIndex(p=>p.from>s), a=l[i-1], b=l[i], v=(s-a.to)/(b.from-a.to), u=soft5(v), p=mix(a.p,b.p,u); p[1]+=(b.lift??feet[j].lift)*Math.sin(Math.PI*Math.pow(v,feet[j].skew))**2; return {p,yaw:lerp(a.yaw,b.yaw,u),roll:lerp(a.roll,b.roll,u),plant:false}; };
    function upper(s){ const p=structuredClone(E.pose); p.hero.p=hero(s).slice(); p.bones.forEach((b,i)=>{ if(i<9){ b.q=curve[i](s); if(i) b.p=tr(E.pose.bones[i],guard.bones[i],s).p; } }); p.bones[0].p=pel(s); for(const k of KEEP) p[k]=tr(E.pose[k],guard[k],s); return p; }
    function at(s){ const p=upper(s), goal=[0,1].map(j=>walk(s,j)), q=api.project(p,goal); return {pose:q.pose,residual:q.error,goal}; }
    function pose(u){ const s=round(u*tail), x=at(s); return {pose:clean(x.pose),residual:x.residual,time:s,goal:x.goal}; }
    function judge(p,residual,goal,time){ const item=c.measure(p,residual), failures=item.check.failures.slice(), actual=c.targets(item.o), slip=Math.max(0,...[0,1].filter(j=>goal[j].plant).map(j=>flatDistance(actual[j].p,goal[j].p)));
      if(slip>domain.plantSlip) failures.push('slip'); if(!item.check.support.some(j=>goal[j].plant)) failures.push('plantPhase'); for(const j of [0,1]) if(goal[j].plant&&!item.check.support.includes(j)) failures.push('plantContact'); return {item,failures,slip}; }
    function measure(u){ const {pose:p,residual,time,goal}=pose(u), {item,failures,slip}=judge(p,residual,goal,time), s=env.probe.state(), deep=item.o.max>domain.poseLimit?clean(env.probe.deep(s,item.o.mesh)):{};
      return {deep,u,time,p,residual,o:item.o,check:item.check,role:item.role,failures:[...new Set(failures)],slip,state:{frames:s.frames,pts:s.pts,skip:s.skip,blade:s.blade},detail:clean(env.probe.detail(s,item.o.mesh))}; }
    const marks=[...mid,...feet.flatMap(f=>f.plants.flatMap(p=>[p.from,p.to])),.12,.22,.24,.30,.46,...(C.marks||[])].filter(x=>x>0&&x<tail), swings=feet.flatMap((f,j)=>f.plants.slice(1).map((p,i)=>({foot:j?'体の左':'体の右',from:f.plants[i].to,to:p.from,moveM:flatDistance(f.plants[i].p,p.p)}))).sort((a,b)=>a.from-b.from);
    return {duration:tail,at,pose,measure,judge,walk,hero,feet,events:[...new Set(marks)].sort((a,b)=>a-b).map(x=>x/tail),windows:feet.map(f=>f.plants.map(p=>[p.from,p.to])),handoff:{swings,minOverlap:swings.length>1?Math.min(...swings.slice(1).map((x,i)=>x.from-swings[i].to)):null}}; };
}
module.exports={builder,spline,UPPER,soft5};
