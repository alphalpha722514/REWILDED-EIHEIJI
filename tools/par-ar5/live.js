// AR-5：本編の更新の順（updatePlayer → startAttack → animatePlayer）の中で、第三段だけを候補の動き・候補の刃に置き換える研究用の部品。Node の治具・Chromium の本編・隔離した研究版で同じ物を使う。本編のファイルは変えない。
// 入口：切り替わる瞬間の本当の姿勢・足・D の動きから続ける（早い・通常＝D の動きを続けながら、0.1秒で第三段へ混ぜる。遅い＝足の差だけ、最初の一歩の中で消す。D の戻りから＝D の戻りを続けながら、0.09秒で混ぜる）。固定の姿勢へは飛ばさない。
// 判定：表示と同じ計算の姿勢（同じ時刻・同じ主人公の位置）から、鋼の刃元・刃先を読む。
// 出口：第一段へは、第三段の動きを続けながら混ぜる。移動へは本編の p97Snap・p97Blend（KI-15 の直しは opt.blendFix の時だけ）。受付・窓・威力・時計は変えない。
window.__ar5Live=(()=>{
  const api=window.__ar5Api, V3=THREE.Vector3, Q4=THREE.Quaternion, O={startAttack,animatePlayer,endAttack,swingPts,p97Begin,p97Blend}, soft=u=>{ u=Math.min(1,Math.max(0,u)); return u*u*u*(10-15*u+6*u*u); };
  let T=null, opt={}, S=null, D=null, n=null, mix=null, log=[]; // S＝右手の姿勢の仕組み（parRig）、D＝第二段の動き（b97）、n＝第三段の状態
  // ---- 候補の表（T.hz ごと）を、間は回転の補間で読む
  const lerp3=(a,b,u)=>[a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u,a[2]+(b[2]-a[2])*u], qa=new Q4(), qb=new Q4(), sl=(a,b,u)=>qa.fromArray(a).slerp(qb.fromArray(b),u).normalize().toArray(), trs=(a,b,u)=>({p:lerp3(a.p,b.p,u),q:sl(a.q,b.q,u),s:lerp3(a.s,b.s,u)});
  const mixPose=(a,b,u,g)=>({hero:b.hero,root:b.root,parents:b.parents,rig:b.rig,bones:b.bones.map((x,i)=>trs(a.bones[i],x,g?g(i):u)),hip:trs(a.hip,b.hip,u),pivot:trs(a.pivot,b.pivot,g?g(5):u),mesh:trs(a.mesh,b.mesh,g?g(5):u)});
  const tab=t=>{ const x=Math.min(T.pose.length-1,Math.max(0,t*T.hz)), i=Math.min(T.pose.length-2,Math.floor(x)); return x-i<1e-7?T.pose[i].pose:i+1-x<1e-7?T.pose[i+1].pose:mixPose(T.pose[i].pose,T.pose[i+1].pose,x-i); };
  const adv=t=>{ const x=Math.min(T.pose.length-1,Math.max(0,t*T.hz)), i=Math.min(T.pose.length-2,Math.floor(x)); return T.pose[i].hero[2]+(T.pose[i+1].hero[2]-T.pose[i].hero[2])*(x-i)-T.pose[0].hero[2]; }; // 予定の前進
  const heroAt=back=>{ const f=P.facing; return [P.x-Math.sin(f)*back,P.z-Math.cos(f)*back]; };
  const place=(p,back=0)=>{ const [x,z]=heroAt(back); return {...p,hero:{p:[x,groundH(x,z),z],q:new Q4().setFromAxisAngle(new V3(0,1,0),P.facing).toArray(),s:p.hero.s}}; };
  // ---- 足：T.feet＝[体の右,体の左] の予定（lift・skew・plants[{from,to,dx,dz,yaw}]）。最初の足場は切替の瞬間の本当の足。着いたら世界の位置に固定する
  const rel=(j,p)=>{ const r=T.rest[j]; return [r.x+(p.dx||0),r.z+(p.dz||0),(p.yaw||0)*Math.PI/180]; };
  function footPlan(t){ // 1コマに1回、時刻 t へ進める
    const f=P.facing, sf=Math.sin(f), cf=Math.cos(f), ratio=n.moved>.02?Math.min(1,Math.max(0,n.real/n.moved)):1, left=(adv(9)-adv(t))*ratio;
    n.foot.forEach((F,j)=>{ const plan=n.plan[j].plants; for(;;){ const next=plan[F.k+1]; if(!next) break; const lift=F.k?plan[F.k].to:Math.max(plan[0].to,F.wait||0); if(t<=lift) break; if(!F.swing){ F.swing=true; F.from=F.at.clone(); F.h0=F.h; F.fromYaw=F.yaw; F.lift=lift; }
        const v=Math.min(1,(t-F.lift)/(next.from-F.lift)); if(v<.86||!F.to){ const [x,z,yaw]=rel(j,next); F.to=new V3(P.x+x*cf+(z+left)*sf,0,P.z-x*sf+(z+left)*cf); F.toYaw=f+yaw; } // 残りの前進（敵や壁で止まった分は減らす）を見込む。着く手前からは動かさない
        const u=soft(v); F.at.set(F.from.x+(F.to.x-F.from.x)*u,0,F.from.z+(F.to.z-F.from.z)*u); F.h=(F.h0||0)*(1-u)+(next.lift??n.plan[j].lift)*Math.sin(Math.PI*Math.pow(v,n.plan[j].skew??1))**2; F.yaw=F.fromYaw+angDiff(F.fromYaw,F.toYaw)*u; if(v<1) break; F.k++; F.swing=false; F.to=null; F.h=0; }
      if(F.drop&&F.k===0&&!F.swing) F.h=F.drop*(1-soft(t/.03)); // D の戻りの途中で浮いていた体の左足は、その場へ下ろしてから支えにする
      F.at.y=groundH(F.at.x,F.at.z)+.016+F.h; }); }
  // 壁や敵で前へ進めない時：接地している足が体から遠く、脚を伸ばしても届かない分だけ、腰を足の方へ寄せる（届く時は何もしない。最大 14cm）
  function reach(){ const sc=pm.root.getWorldScale(new V3()).y, L=pm.legs.map(l=>{ const k=l.userData.shin; return (k.position.length()+k.children[0].position.length())*sc*.993; }), sum=new V3(); for(let it=0;it<3;it++){ const add=new V3(); let c=0; n.foot.forEach((F,i)=>{ if(F.swing||F.h>.01) return; const hip=pm.legs[i].getWorldPosition(new V3()), an=new V3(F.at.x-Math.sin(F.yaw)*.14*sc,F.at.y+.075*sc,F.at.z-Math.cos(F.yaw)*.14*sc).sub(hip), ex=an.length()-L[i]; if(ex>0){ add.addScaledVector(an,ex/an.length()); c++; } }); if(!c) break; add.divideScalar(c); if(sum.clone().add(add).length()>.14) add.multiplyScalar(Math.max(0,.14-sum.length())/Math.max(1e-6,add.length())); sum.add(add); const b=pm.skin.skeleton.bones[0], q=b.parent.getWorldQuaternion(new Q4()).invert(); b.position.add(add.clone().applyQuaternion(q).divideScalar(sc)); b.updateMatrixWorld(true); } const was=n.shift, keep=was?was.clone().multiplyScalar(Math.max(0,1-n.dt/.08)):null; if(keep&&keep.length()>sum.length()+1e-6){ const d=keep.clone().sub(sum), b=pm.skin.skeleton.bones[0], q=b.parent.getWorldQuaternion(new Q4()).invert(); b.position.add(d.applyQuaternion(q).divideScalar(sc)); b.updateMatrixWorld(true); sum.copy(keep); } n.shift=sum.length()>1e-5?sum:null; } // 要らなくなったら 0.08秒で戻す
  const legs=()=>{ reach(); n.foot.forEach((F,i)=>nataLegIK(pm.legs[i],F.at.clone(),F.yaw,i&&n.push?n.push*soft(n.now/.07)*(1-soft((n.now-.1)/.1)):0,i?1:-1,true)); /* 構えに近い足からの踏み込みは、後ろの足のかかとを上げて押す（第一段と同じ） */ pm.g.updateMatrixWorld(true); };
  // ---- 第二段 D の姿勢を、D の時計 td で本編の関数に作らせる（D の物の時計だけを借りる）
  function ghost(td,dt,spd){ const real=P.atk, a=D.a, keep=a.t; a.t=td/a.sp; P.atk=a; pm.par93=S; S.b97=D; inGhost=true; try{ O.animatePlayer(dt,spd); }finally{ inGhost=false; a.t=keep; P.atk=real; } }
  // ---- 入口：t の時の上体。D の動きを続けながら、第三段の動きへ混ぜる
  const open=(q,t)=>{ const k=(opt.out??12)*Math.PI/180*Math.sin(Math.PI*Math.min(1,t/n.end))**2; if(k) q.bones[3]={...q.bones[3],q:new Q4().setFromAxisAngle(new V3(0,0,1),-k).multiply(qa.fromArray(q.bones[3].q)).normalize().toArray()}; return q; }; // 2つの姿勢の間を混ぜると右の上腕・柄が脇や腰を通るので、混ぜる間だけ、上腕を体の外（右）へ少し開く
  function upper(t){ const c=tab(t); return n.entry&&t<n.end&&n.dPose?open(mixPose(n.dPose,c,soft((t-n.w0)/(n.end-n.w0))),t):c; }
  function begin(was,shown){ // 切替の瞬間（startAttack の直後。表示はまだ D の最後のコマ）
    const d0=was?was.t*was.sp:(D?D.t:.35), late=d0>=.345; n={phase:'n3',a:P.atk,t:0,d0,x0:[P.x,P.z],real:0,moved:0,shown,entry:null,end:0};
    n.foot=S.feet.map((f,j)=>{ const at=f.toe.clone(), h=at.y-groundH(at.x,at.z)-.016; return {k:0,swing:false,at,yaw:f.yaw,roll:0,h:Math.max(0,h),wait:0}; });
    if(!late){ n.entry='D'; n.w0=opt.w0??0; n.end=opt.w1||.1; }
    else if(d0>.36||!was){ n.entry='off'; n.w0=0; n.end=.09; const L=n.foot[1]; if(L.h>.004){ L.drop=L.h; n.foot[0].wait=.03; } }
    // 踏み込みの順番：D の終わりは体の左足が前に残っている（+0.24m）。構えに近い足（前後の差が小さい）から始まる時は、前へ出る体に左足が置き去りになって脚が伸び切るので、右足を早く着け、左足も早く運ぶ
    const f=P.facing, L=n.foot[1].at, z=(L.x-P.x)*Math.sin(f)+(L.z-P.z)*Math.cos(f), s=late?Math.min(1,Math.max(0,(.24-z)/.24)):0, mixT=(a,b)=>a+(b-a)*s; n.plan=JSON.parse(JSON.stringify(T.feet)); if(s>0){ const [R0,L0]=n.plan, G=opt.stance||[-.3,.1,.104]; R0.plants[0].to=mixT(R0.plants[0].to,0); R0.plants[1].from=mixT(R0.plants[1].from,G[1]); R0.plants[1].dz=mixT(R0.plants[1].dz||0,G[0]); L0.plants[0].to=mixT(L0.plants[0].to,G[2]); L0.plants[1].from=mixT(L0.plants[1].from,.24); } n.stance=+s.toFixed(3); n.push=.45*s; }
  // ---- 1コマ：第三段の姿勢を表示する
  function show(t,dt,spd){ const now=[P.x,P.z]; n.real=Math.hypot(now[0]-n.x0[0],now[1]-n.x0[1]); n.moved=adv(Math.min(t,.46));
    let td=n.entry==='D'?Math.min(.35,n.d0+t*(opt.rate||1.2)):Math.min(.72,n.d0+t); ghost(td,dt,spd);
    if(n.entry&&t<n.end) n.dPose=api.snap();
    if(n.entry==='D'&&t<n.end){ // 早い・通常：D の足が着くまでは D の足。体の右足は、体の左足が着いてから出す
      n.foot.forEach((F,j)=>{ const f=S.feet[j], h=f.toe.y-groundH(f.toe.x,f.toe.z)-.016; if(F.k===0&&!F.swing&&!F.free){ F.at.copy(f.toe); F.yaw=f.yaw; F.h=Math.max(0,h); F.roll=0; F.air=h>.004; } }); const L=n.foot[1], R=n.foot[0]; if(!n.go){ if(L.air) R.wait=Math.min(.06,t+dt); else { n.go=true; } } if(n.go) n.foot.forEach(F=>{ F.free=true; }); if(t>.06) n.foot.forEach(F=>{ F.free=true; n.go=true; }); }
    n.now=t; n.dt=dt; footPlan(t); api.apply(place(upper(t))); legs(); n.t=t; S.b97=D; if(n.phase==='n3') slash(n.a,dt); else if(slash0) slash0(null,dt); }
  const hand=()=>{ const s=S; pm.par93=s; s.b97=null; s.b97blend=null; s.step=null; s.strike=null; s.nextFoot=null; if(s.run) s.run.feet=null; s.guard=1; s.pace=0; s.px=P.x; s.pz=P.z; s.pose=[]; s.feet=n.foot.map(F=>({toe:F.at.clone(),from:F.at.clone(),goal:F.at.clone(),yaw:F.yaw,fromYaw:F.yaw})); return s; };
  // ---- 第三段 → 第一段：第一段は採用済みの「構えから始めた動き」をそのまま計算し、最初の短い間だけ、続いている第三段の動きから混ぜる
  p97Begin=(s,a,...r)=>{ if(!mix||mix.a!==a||mix.begun) return O.p97Begin(s,a,...r); mix.begun=true; const keep=api.snap(), f=P.facing, sf=Math.sin(f), cf=Math.cos(f); // 第一段は、始まりの足を「戻る先」と踏み込みの元にも使う。広い足幅から始めると踏み込みが伸びて腰が下がるので、予定は構えの足で計算し、実際の足との差は、その足が次に動く間に消す
    mix.off=s.feet.map((F,j)=>{ const q=T.rest[j], to=new V3(P.x+q.x*cf+q.z*sf,0,P.z-q.x*sf+q.z*cf); to.y=groundH(to.x,to.z)+.016; const o={d:F.toe.clone().sub(to),yaw:angDiff(f,F.yaw)}; F.toe.copy(to); F.from.copy(to); F.goal.copy(to); F.yaw=F.fromYaw=f; return o; });
    api.apply(place(JSON.parse(JSON.stringify(T.guard)))); s.pose=T.guardPose.slice(); const b=O.p97Begin(s,a,...r); mix.b=b; api.apply(keep); return b; };
  const offW=(j,t)=>{ const b=mix.b, w=b.wB?p99Warp(b.wB,t):t, k=j?P98_PLAN.L.drag:P98_PLAN.R.lift; return 1-soft((w-k[0])/(k[1]-k[0])); };
  const offLegs=t=>S.feet.forEach((f,i)=>{ const k=offW(i,t), o=mix.off[i], p=f.toe.clone(); p.x+=o.d.x*k; p.z+=o.d.z*k; p.y+=o.d.y*(1-soft(t/.04)); /* 着く直前の足の高さは、すぐに下ろす */ nataLegIK(pm.legs[i],p,f.yaw+o.yaw*k,f.roll||0,i?1:-1,true); });
  function mixShow(){ const t=P.atk.t*P.atk.sp, H=opt.hand, last=Math.max(...Object.values(H)); if(t<last){ const g=i=>soft(t/(i<2?H.torso:i===2?H.head:i<6?H.arm:H.free)), nowP=api.snap(), src=place(tab(Math.min(.72,mix.t+t))); api.apply(mixPose(src,nowP,soft(t/H.torso),i=>i>8?1:g(i))); offLegs(t); } else if(offW(1,t)>1e-4||offW(0,t)>1e-4){ pm.g.updateMatrixWorld(true); offLegs(t); } else { mix=null; return; } pm.g.updateMatrixWorld(true); }
  startAttack=(...x)=>{ if(mix&&mix.begun&&S&&pm.par93===S){ const t=P.atk?P.atk.t*P.atk.sp:9; S.feet.forEach((f,i)=>{ const k=offW(i,t); f.toe.x+=mix.off[i].d.x*k; f.toe.z+=mix.off[i].d.z*k; f.yaw+=mix.off[i].yaw*k; }); mix=null; } const was=P.atk&&{id:P.atk.id,t:P.atk.t,sp:P.atk.sp}, live=n&&n.phase, before=pm.par93, shown=(live||before)?api.snap():null, ok=O.startAttack(...x); if(!ok) return ok;
    if(P.atk.id==='N3'&&T&&before&&before.b97&&(p2On(before.b97.a)||before.b97.a.id==='N2')&&!live){ S=before; D=before.b97; begin(was&&was.id==='N2'?was:null,shown); log.push({N3from:+n.d0.toFixed(4),kind:n.entry||'late'}); }
    else if(live){ if(opt.hand&&P.atk.id==='N1') mix={t:n.t,a:P.atk}; hand(); log.push({next:P.atk.id,from:+n.t.toFixed(4),phase:n.phase}); n=null; } return ok; };
  endAttack=a=>{ O.endAttack(a); if(n&&n.phase==='n3'&&a===n.a){ n.phase='tail'; n.t=a.t*a.sp; n.fresh=true; } };
  animatePlayer=(dt,spd)=>{ if(n){ const busy=P.dodge||P.stagger>0||P.dead, moved=Math.hypot(P.x-(S.px??P.x),P.z-(S.pz??P.z));
      if(n.phase==='n3'&&P.atk===n.a&&!busy) return show(P.atk.t*P.atk.sp,dt,spd);
      if(n.phase==='tail'&&!P.atk&&!busy){ const t=n.fresh?n.t:n.t+dt; n.fresh=false; if(moved<=dt*.17&&t<.72) return show(t,dt,spd); n.t=Math.min(.72,t); log.push({exit:moved>dt*.17?'move':'tailEnd',t:+n.t.toFixed(4)}); const s=hand(); p97Snap(s); n=null; return O.animatePlayer(dt,spd); }
      log.push({exit:P.dodge?'dodge':P.stagger>0?'stagger':'other',t:+n.t.toFixed(4)}); hand(); n=null; }
    O.animatePlayer(dt,spd); if(mix){ if(P.atk===mix.a&&!P.dodge&&!(P.stagger>0)&&!P.dead) mixShow(); else mix=null; } };
  // ---- 表示と同じ姿勢から刃を読む。当たりの計算（移動の後・表示の前）では、主人公は今の位置。時刻 t の主人公の位置は、同じコマの中の前進の割合で戻す
// 腰を寄せる補正（reach）と足運びも、判定の時刻で計算してから読み、足の状態は元へ戻す
  const feetKeep=()=>n.foot.map(F=>({...F,at:F.at.clone(),from:F.from&&F.from.clone(),to:F.to&&F.to.clone()}));
  swingPts=(a,t,out,lift)=>{ const s=O.swingPts(a,t,out,lift); if(!(T&&n&&opt.blade&&a===n.a)) return s; const tt=t*a.sp, now=a.t*a.sp, was={real:n.real,moved:n.moved,dt:n.dt,shift:n.shift,foot:feetKeep()}; n.real=Math.hypot(P.x-n.x0[0],P.z-n.x0[1]); n.moved=adv(Math.min(now,.46)); const r=n.moved>.02?Math.min(1,Math.max(0,n.real/n.moved)):1, back=Math.max(0,(adv(now)-adv(tt)))*r, keep=api.snap(); if(tt>n.t){ n.dt=(tt-n.t)/a.sp; footPlan(tt); }
    api.apply(place(upper(tt),back)); if(tt>n.t) reach(); else if(n.shift) pm.skin.skeleton.bones[0].position.add(n.shift.clone().applyQuaternion(pm.skin.skeleton.bones[0].parent.getWorldQuaternion(new Q4()).invert()).divideScalar(pm.root.getWorldScale(new V3()).y)); pm.g.updateMatrixWorld(true);
    const L=api.ends().map(v=>weaponMesh.localToWorld(v.clone())); api.apply(keep); n.real=was.real; n.moved=was.moved; n.dt=was.dt; n.shift=was.shift; n.foot=was.foot; s[1].copy(L[0]); s[2].copy(L[1]); return s; };
  // ---- 斬撃の流線（既存の SLASH。色・加算・濃さ・消える速さは変えない）。点は判定と同じ＝表示の刃。本編は1コマに1点だけ足すので速い振りでは弧が角ばり、命中で止まる間は同じ点が重なる。第三段だけ、コマの間（1/240秒）の刃も足し、止まっている間は足さない
  let inGhost=false; const slash0=typeof slashTick==='function'?slashTick:null; if(slash0) slashTick=(a,dt,held)=>{ if(!inGhost) return slash0(a,dt,held); };
  function slash(a,dt){ if(!slash0) return; if(opt.trail===false||typeof SLASH==='undefined'){ slash0(a,dt); return; } const now=a.t*a.sp, end=.235; if(now<.12-1e-9||now>end||a.hit===undefined){ if(n.slash==null||now<.12) slash0(a,dt); else { SLASH.mat.opacity=Math.max(0,SLASH.mat.opacity-dt*3.5); if(SLASH.mat.opacity<=.02) SLASH.cnt=0; slashDraw(); } return; }
    slashInit(); if(n.slash==null){ SLASH.cnt=0; SLASH.comet=false; SLASH.lin=false; n.slash=.12-1/240; if(typeof SLF!=='undefined'&&SLF.mesh&&(SLF.mesh.visible||SLF.accT>0)) slashF2(null,dt); }
    for(let u=n.slash+1/240;u<=now+1e-9;u+=1/240){ const q=SLASH.pts[SLASH.head], w=swingPts(a,u/a.sp,SLASH.out); q.b.copy(w[1]); q.t.copy(w[2]); q.c=[1,.95,.8]; SLASH.head=(SLASH.head+1)%SLASH.n; SLASH.cnt=Math.min(SLASH.cnt+1,SLASH.n); n.slash=u; } SLASH.mat.opacity=1; slashDraw(); }
  // ---- KI-15：移る先の回転を先に写してから混ぜる（本編は、書き換えた後の骨を読むので混ざらない）。足は、歩き・走りの足の予定の位置へ解き直す
  p97Blend=(s,dt)=>{ if(!opt.blendFix||!s.b97blend) return O.p97Blend(s,dt); const B=s.b97blend; B.t+=dt; const w=THREE.MathUtils.smoothstep(B.t,0,PAR_BODY97.blendOut); s.bones.forEach(({bone},i)=>{ const q=bone.quaternion.clone(), p=bone.position.clone(); bone.position.lerpVectors(B.bones[i].p,p,w); bone.quaternion.copy(B.bones[i].q).slerp(q,w); });
    if(opt.blendFix==='feet'&&w<1&&s.feet.length===2){ const to=s.bones.map(({bone})=>bone.quaternion.clone()); pm.g.updateMatrixWorld(true); s.feet.forEach((f,i)=>nataLegIK(pm.legs[i],f.toe.clone(),f.yaw,0,i?1:-1,true)); }
    if(w>=1) s.b97blend=null; };
  return {set(t,o={}){ T=t; opt={blade:true,...o}; if(opt.hand&&typeof opt.hand==='number') opt.hand={torso:opt.hand,arm:opt.hand,head:opt.hand,free:opt.hand}; if(!opt.hand) opt.hand=null; n=mix=S=D=null; log=[]; },state:()=>({phase:n?.phase||null,t:n?.t??null,entry:n?.entry||null,d0:n?.d0??null,shift:n?.shift?.length()||0,foot:n?n.foot.map(F=>({k:F.k,swing:F.swing})):null}),log:()=>log,opt:()=>opt};
})();
