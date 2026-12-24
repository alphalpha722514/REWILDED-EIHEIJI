// AR-4：本編の更新の順（updatePlayer → startAttack → animatePlayer）の中で、第三段だけを候補の姿勢・候補の刃に置き換える研究用の部品。Node の治具と Chromium の本編の両方で同じ物を使う。本編のファイルは変えない。
// 第三段が「右手の姿勢の仕組み」（PA-R）に入ったと仮定した時の引き継ぎを、本編の関数（parRig の状態・p97Snap・p97Blend・p97Begin）で行う。構えの姿勢を途中で差し込むことはしない。
window.__ar4Live=(()=>{
  const api=window.__ar1; let T=null, base=[0,0,0], face0=0, S3=null, st={phase:null,t:0,a:null}, log=[], opt={}; const O={startAttack,animatePlayer,endAttack,swingPts};
  const key=t=>Math.round(t*240), at=t=>T.pose[Math.min(T.pose.length-1,key(t))];
  const place=p=>{ const q=JSON.parse(JSON.stringify(p)), y=P.facing-face0, c=Math.cos(y), s=Math.sin(y); q.hero.p=[P.x,groundH(P.x,P.z),P.z]; if(Math.abs(y)>1e-12){ const h=new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0),y).multiply(new THREE.Quaternion(...q.hero.q)); q.hero.q=h.toArray(); } return q; };
  const feet=t=>{ const e=at(t), y=P.facing-face0, c=Math.cos(y), s=Math.sin(y); return e.feet.map(f=>{ const x=f.p[0]-e.hero[0], z=f.p[2]-e.hero[2], w=new THREE.Vector3(P.x+x*c+z*s,0,P.z-x*s+z*c); const j=e.feet.indexOf(f), k=shiftW(j,t); w.x+=shift[j][0]*k; w.z+=shift[j][1]*k; w.y=groundH(w.x,w.z)+f.p[1]; return {toe:w,from:w.clone(),goal:w.clone(),yaw:f.yaw+y,fromYaw:f.yaw+y}; }); };
  // 入口の足（opt.feet の時だけ。研究用）：D の足の位置は当たり・空振りで変わる。保存した1例の足との差を、切替の瞬間に測り、体の右足は最初の踏み出し（0.012〜0.138秒）、体の左足は支えを終えた後の運び（0.182〜0.302秒）の中で 0 にする。支えている間は世界の位置を動かさない
  let shift=[[0,0],[0,0]]; const shiftW=(j,t)=>{ const [a,b]=j?[.182,.302]:[.012,.138], x=Math.min(1,Math.max(0,(t-a)/(b-a))); return 1-x*x*x*(10-15*x+6*x*x); };
  const show=t=>{ const q=place(at(t).pose); if(Math.max(...shift.map((v,j)=>Math.hypot(...v)*shiftW(j,t)))<1e-9) return api.apply(q); api.project(q,feet(t).map(f=>({p:f.toe.toArray(),yaw:f.yaw,roll:0}))); };
  // D の時の右手の姿勢の状態を生かしたまま、足だけ候補の今の位置にする
  function revive(){ const s=S3; pm.par93=s; s.b97=null; s.step=null; s.strike=null; s.nextFoot=null; if(s.run) s.run.feet=null; s.guard=1; s.pace=0; s.px=P.x; s.pz=P.z; s.feet=feet(st.t); s.pose=[]; return s; } // pose が空＝本編で旧N3 の後に作り直される時と同じ（p97Begin は PAR_GUARD[0] を体の表の土台に使う）
  // 引き継ぎ（opt.hand>0 の時だけ。研究用・本編には無い）：第一段は採用済みの「構えから始めた動き」をそのまま計算し（始まりの手首・鉈の向きは構えの値。表示はしない）、最初の opt.hand 秒だけ、第三段の実際に表示した姿勢から混ぜて表示する。脚は第一段の足の予定で解き直す
  let mixin=null; const begin0=p97Begin; p97Begin=(s,a,...r)=>{ if(!mixin||mixin.a!==a||mixin.begun) return begin0(s,a,...r); mixin.begun=true; const keep=api.snap(), g=JSON.parse(JSON.stringify(T.guard)); api.apply(place(g)); const b=begin0(s,a,...r); api.apply(keep); return b; };
  const Q4=q=>new THREE.Quaternion(...q), lerp3=(a,b,u)=>a.map((v,i)=>v+(b[i]-v)*u), blendTrs=(a,b,u)=>({p:lerp3(a.p,b.p,u),q:Q4(a.q).slerp(Q4(b.q),u).normalize().toArray(),s:lerp3(a.s,b.s,u)});
  function mixShow(){ const m=mixin, t=P.atk.t*P.atk.sp, x=Math.min(1,t/opt.hand), u=x*x*x*(10-15*x+6*x*x); if(x>=1){ mixin=null; return; } const n=api.snap(), q=JSON.parse(JSON.stringify(n)); q.bones=n.bones.map((b,i)=>i<9?blendTrs(m.from.bones[i],b,u):b); for(const k of ['hip','pivot','mesh','rig']) if(k!=='rig') q[k]=blendTrs(m.from[k],n[k],u); const s=pm.par93; api.project(q,s.feet.map(f=>({p:f.toe.toArray(),yaw:f.yaw,roll:f.roll||0}))); }
  startAttack=(...x)=>{ const was=P.atk, live=st.phase; if(live&&was?.id!=='N3'&&live==='n3') st.phase=null; const shown=live&&api.snap(); const ok=O.startAttack(...x); if(!ok) return ok;
    if(P.atk.id==='N3'&&T){ S3=pm.par93||S3; st={phase:'n3',t:0,a:P.atk}; shift=[[0,0],[0,0]]; if(opt.feet&&S3){ const now=feet(0); shift=S3.feet.map((f,j)=>[f.toe.x-now[j].toe.x,f.toe.z-now[j].toe.z]); log.push({shiftCm:shift.map(v=>+(Math.hypot(...v)*100).toFixed(1))}); } } else if(live){ if(opt.hand&&P.atk.id==='N1') mixin={from:shown,a:P.atk}; revive(); log.push({next:P.atk.id,from:st.t,phase:live}); st={phase:null,t:st.t,a:null}; } return ok; };
  endAttack=a=>{ O.endAttack(a); if(st.phase==='n3'&&a===st.a){ st.phase='tail'; st.t=a.t*a.sp; st.fresh=true; } };
  animatePlayer=(dt,spd)=>{ const moved=Math.hypot(P.x-(S3?.px??P.x),P.z-(S3?.pz??P.z));
    if(st.phase==='n3'&&P.atk===st.a&&!P.dodge&&!(P.stagger>0)&&!P.dead){ O.animatePlayer(dt,spd); st.t=P.atk.t*P.atk.sp; show(st.t); S3.px=P.x; S3.pz=P.z; return; }
    if(st.phase==='tail'&&!P.atk&&!P.dodge&&!(P.stagger>0)&&!P.dead){ if(!st.fresh) st.t+=dt; st.fresh=false; const s=S3; if(moved<=dt*.17&&st.t<.72){ revive(); O.animatePlayer(dt,spd); pm.par93=null; api.apply(place(at(st.t).pose)); return; }
      pm.par93=s; revive(); p97Snap(s); st.phase=null; log.push({exit:moved>dt*.17?'move':'tailEnd',t:st.t}); return O.animatePlayer(dt,spd); } // 本編と同じ：動き出すか 0.72秒で、表示の骨を写して p97Blend へ
    if(st.phase&&(P.dodge||P.stagger>0||P.dead)){ revive(); log.push({exit:P.dodge?'dodge':'stagger',t:st.t}); st.phase=null; }
    O.animatePlayer(dt,spd); if(mixin){ if(P.atk===mixin.a&&!P.dodge&&!(P.stagger>0)&&!P.dead) mixShow(); else mixin=null; } };
  // 研究用の判定：表示する鋼の刃元・刃先。更新の中の時刻 t の刃を、その時の主人公の位置（今の位置から戻した所）に置く
  swingPts=(a,t,out,lift)=>{ const s=O.swingPts(a,t,out,lift); if(!(T&&opt.blade&&a===st.a&&a.id==='N3')) return s; const L=T.line, u=Math.min(L.length-1,Math.max(0,t*a.sp*T.lineHz)), i=Math.min(L.length-2,Math.floor(u)), w=u-i, m=L[i].map((v,k)=>v+(L[i+1][k]-v)*w), now=Math.min(L.length-1,Math.max(0,a.t*a.sp*T.lineHz)), j=Math.min(L.length-2,Math.floor(now)), hz=L[j][6]+(L[j+1][6]-L[j][6])*(now-j), back=m[6]-hz, c=Math.cos(P.facing), d=Math.sin(P.facing), g=groundH(P.x,P.z);
    const W=(k)=>[P.x+m[k]*c+(m[k+2]+back)*d,g+m[k+1],P.z-m[k]*d+(m[k+2]+back)*c]; s[1].set(...W(0)); s[2].set(...W(3)); return s; };
  return {set(t,o={}){ T=t; opt=o; face0=0; st={phase:null,t:0,a:null}; S3=null; log=[]; mixin=null; },state:()=>({...st,a:st.a?.id||null}),log:()=>log,at,opt:()=>opt};
})();
