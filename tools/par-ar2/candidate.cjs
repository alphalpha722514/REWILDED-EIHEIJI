// AR-2 の新しい候補の動き。JSON の書き方：
// { "名前": { "duration":秒, "start":開始の扱い, "keys":[ {"t":0,"ref":"guard|map:p2194|entry:late|pose","pose":{…},"edit":{"armL":[x,y,z 度の足し算 YXZ]},"hip":[x,y,z],"slow":0〜1 }, … ],
//   "feet":[ {"plants":[{"from":0,"to":0.1,"p":[x,.016,z],"yaw":0,"roll":0}|{"from":…,"to":…,"like":"キーの番号"}], "lift":.055}, 体の左の足 ], "motion":null|"late|normal|early", "legBlend":秒, "hitWindow":[.12,.22] } }
// - 上体（骨 0〜8）と装備の取り付けは、キーを通る C1（速さがつながる）の曲線。キーごとの速さは前後のキーから決め、slow で弱める（0＝そこで止まる）。最初と最後の速さは 0（startSpeed・endSpeed:true で端の傾きを使う）。
// - 足は plants の間は世界に固定し、次の plants までの間だけ動かす（遊脚）。脚は本編の nataLegIK（api.project）で解く。主人公が動いても足は付いて行かない。
// - 数の単位は m・秒・度。体の右＝コードの L（feet[0]）。
const {domain,flatDistance,mix,lerp,round,clean,oldMotion}=require('./lib.cjs');
const rad=Math.PI/180, KEEP=['hip','pivot','mesh','rig'];
function build(env,json,key,job={}){
  const C=json[key]; if(!C) throw Error('候補が無い: '+key); const {api,c}=env, T=env.G.THREE, states=build.states??=Object.fromEntries(require('./lib.cjs').gz('docs/par/ar1/map.json.gz').states.map(x=>[x.id,x.p]));
  const old=C.motion?oldMotion(env,C.motion):null, D=C.duration, Q=q=>new T.Quaternion(...q).normalize();
  const get=k=>{ let p=k.pose??(k.ref==='guard'?c.guard:k.ref?.startsWith('map:')?states[k.ref.slice(4)]:k.ref?.startsWith('entry:')?env.runs[k.ref.slice(6)].entry:null); if(!p) throw Error('姿勢が無い '+JSON.stringify(k.ref)); p=structuredClone(p);
    for(const [n,e] of Object.entries(k.edit||{})){ const b=p.bones[c.names.indexOf(n)], a=c.euler(b.q); b.q=c.quat(a.map((v,i)=>v+e[i])); } if(k.hip) p.bones[0].p=p.bones[0].p.map((v,i)=>v+k.hip[i]); return p; };
  const keys=C.keys.map(k=>({...k,p:get(k)})), t=keys.map(k=>k.t); if(t[0]!==0||Math.abs(t.at(-1)-D)>1e-12||t.some((x,i)=>i&&x<=t[i-1])) throw Error('キーの時刻が 0〜duration の順でない');
  const base=old?old.at(0):keys[0].p.hero.p, hero=s=>old?old.at(s):base;
  // 回転：キーの間を3次のベジエ（四元数）、速さは前後の平均角速度。位置：3次エルミート
  const log=q=>{ const w=Math.min(1,Math.max(-1,q.w)), s=Math.sqrt(1-w*w), a=2*Math.acos(w); return s<1e-9?new T.Vector3(2*q.x,2*q.y,2*q.z):new T.Vector3(q.x,q.y,q.z).multiplyScalar(a/s); };
  const exp=v=>{ const a=v.length(); return a<1e-12?new T.Quaternion(v.x/2,v.y/2,v.z/2,1).normalize():new T.Quaternion().setFromAxisAngle(v.clone().divideScalar(a),a); };
  const near=(a,b)=>a.dot(b)<0?new T.Quaternion(-b.x,-b.y,-b.z,-b.w):b;
  const slow=(i)=>keys[i].slow??1, n=keys.length;
  function rotation(list){ const q=list.map(Q); for(let i=1;i<n;i++) q[i]=near(q[i-1],q[i]); const d=[]; for(let i=1;i<n;i++) d.push(log(q[i-1].clone().conjugate().multiply(q[i])).divideScalar(t[i]-t[i-1]));
    const w=q.map((_,i)=>i===0?(C.startSpeed?d[0].clone():new T.Vector3()):i===n-1?(C.endSpeed?d[n-2].clone():new T.Vector3()):d[i-1].clone().multiplyScalar(t[i+1]-t[i]).add(d[i].clone().multiplyScalar(t[i]-t[i-1])).divideScalar(t[i+1]-t[i-1])); w.forEach((v,i)=>v.multiplyScalar(slow(i)));
    return s=>{ const i=seg(s), h=t[i+1]-t[i], u=(s-t[i])/h, a=q[i], b=q[i+1], p1=a.clone().multiply(exp(w[i].clone().multiplyScalar(h/3))), p2=b.clone().multiply(exp(w[i+1].clone().multiplyScalar(-h/3))), S=(x,y,v)=>x.clone().slerp(y,v), x=S(a,p1,u), y=S(p1,p2,u), z=S(p2,b,u); return S(S(x,y,u),S(y,z,u),u).normalize().toArray(); }; }
  function vector(list){ const d=[]; for(let i=1;i<n;i++) d.push(list[i].map((v,k)=>(v-list[i-1][k])/(t[i]-t[i-1]))); const w=list.map((v,i)=>v.map((_,k)=>slow(i)*(i===0?(C.startSpeed?d[0][k]:0):i===n-1?(C.endSpeed?d[n-2][k]:0):(d[i-1][k]*(t[i+1]-t[i])+d[i][k]*(t[i]-t[i-1]))/(t[i+1]-t[i-1]))));
    return s=>{ const i=seg(s), h=t[i+1]-t[i], u=(s-t[i])/h, u2=u*u, u3=u2*u; return list[i].map((a,k)=>(2*u3-3*u2+1)*a+(u3-2*u2+u)*h*w[i][k]+(3*u2-2*u3)*list[i+1][k]+(u3-u2)*h*w[i+1][k]); }; }
  const seg=s=>{ let i=0; while(i<n-2&&s>t[i+1]) i++; return i; };
  const tr=f=>({p:vector(keys.map(k=>f(k.p).p)),q:rotation(keys.map(k=>f(k.p).q)),s:f(keys[0].p).s});
  const curves=keys[0].p.bones.map((_,i)=>tr(p=>p.bones[i])), gear=Object.fromEntries(KEEP.map(k=>[k,tr(p=>p[k])])), at=(x,s)=>({p:x.p(s),q:x.q(s),s:x.s});
  // 足：キーの姿勢から測った目標（like）か、世界の値
  const measured=new Map(), target=i=>{ if(!measured.has(i)) measured.set(i,c.targets(c.measure(keys[i].p).o)); return measured.get(i); };
  const feet=C.feet.map((f,j)=>({lift:f.lift??.055,plants:f.plants.map(p=>{ const o=p.like!=null?target(p.like)[j]:p, off=old&&p.like!=null&&p.follow?hero(p.from).map((v,i)=>v-keys[p.like].p.hero.p[i]):[0,0,0]; return {from:p.from,to:p.to,p:o.p.map((v,i)=>v+off[i]),yaw:o.yaw??0,roll:o.roll??0}; })}));
  for(const f of feet) f.plants.forEach((p,i,l)=>{ if(p.to<p.from||(i&&p.from<=l[i-1].to)) throw Error('足の接地の時刻が順でない'); });
  const soft=u=>{ u=Math.min(1,Math.max(0,u)); return u*u*u*(10-15*u+6*u*u); }; // 足の離れ・着きで速さと加速度が 0
  const walk=(s,j)=>{ const l=feet[j].plants, i=l.findIndex(p=>s<=p.to+1e-12); const on=i>=0&&s>=l[i].from-1e-12; if(on) return {...l[i],p:l[i].p.slice(),plant:true}; const b=i<0?l.at(-1):l[i], a=i>0?l[i-1]:b; if(a===b) return {...b,p:b.p.slice(),plant:true}; const v=(s-a.to)/(b.from-a.to), u=soft(v), p=mix(a.p,b.p,u); p[1]+=feet[j].lift*Math.sin(Math.PI*u); return {p,yaw:lerp(a.yaw,b.yaw,u),roll:lerp(a.roll,b.roll,u),plant:false}; };
  function pose(u){ const s=round(u*D), p=structuredClone(keys[0].p); p.hero.p=hero(s).slice(); p.bones=curves.map(x=>at(x,s)); for(const k of KEEP) p[k]=at(gear[k],s); let out=p, r=0;
    if(u===0&&C.exactStart!==false){ out=structuredClone(keys[0].p); out.hero.p=hero(0).slice(); }
    else { const goal=[0,1].map(j=>walk(s,j)), q=api.project(p,goal); out=q.pose; r=q.error;
      if(C.legBlend&&s<C.legBlend){ const v=soft(s/C.legBlend), from=keys[0].p.bones.slice(9); out.bones.splice(9,6,...out.bones.slice(9).map((b,i)=>({p:mix(from[i].p,b.p,v),q:new T.Quaternion(...from[i].q).slerp(new T.Quaternion(...b.q),v).normalize().toArray(),s:b.s}))); api.apply(out); r=Math.max(...api.feetInfo().map((f,j)=>Math.hypot(...f.target.map((x,k)=>x-goal[j].p[k])))); } }
    return {pose:clean(out),residual:r,time:s}; }
  function measure(u){ const {pose:p,residual,time}=pose(u), item=c.measure(p,residual), failures=item.check.failures.slice(), actual=c.targets(item.o), goal=[0,1].map(j=>walk(time,j));
    const slip=Math.max(0,...item.check.support.filter(j=>goal[j].plant).map(j=>flatDistance(actual[j].p,goal[j].p))); if(slip>domain.plantSlip) failures.push('slip');
    if(!item.check.support.some(j=>goal[j].plant)) failures.push('plantPhase');
    const s=env.probe.state(), deep=item.o.max>domain.poseLimit?clean(env.probe.deep(s,item.o.mesh)):{};
    return {deep,u,time,p,residual,o:item.o,check:item.check,role:item.role,failures,slip,state:{frames:s.frames,pts:s.pts,skip:s.skip,blade:s.blade},detail:clean(env.probe.detail(s,item.o.mesh))}; }
  const marks=[...t,...feet.flatMap(f=>f.plants.flatMap(p=>[p.from,p.to])),...(C.hitWindow||[]),...(C.legBlend?[C.legBlend]:[]),...(C.marks||[])].filter(x=>x>0&&x<D);
  // 両足がついている重なり（支持足の交代の間）の最短
  const grid=Array.from({length:961},(_,i)=>i/960*D), both=grid.map(s=>walk(s,0).plant&&walk(s,1).plant), one=grid.map(s=>walk(s,0).plant||walk(s,1).plant), swings=feet.flatMap((f,j)=>f.plants.slice(1).map((p,i)=>[j,f.plants[i].to,p.from])).sort((x,y)=>x[1]-y[1]);
  return {duration:D,pose,measure,events:[...new Set(marks)].map(x=>x/D).sort((x,y)=>x-y),windows:feet.map(f=>f.plants.map(p=>[p.from,p.to])),walk,keys,old,
    handoff:{swings:swings.map(([j,a,b])=>({foot:j?'体の左':'体の右',from:a,to:b})),minOverlap:swings.length>1?Math.min(...swings.slice(1).map((x,i)=>x[1]-swings[i][2])):null,alwaysSupported:one.every(Boolean),bothSeconds:both.filter(Boolean).length/961*D}}; }
module.exports={build};
