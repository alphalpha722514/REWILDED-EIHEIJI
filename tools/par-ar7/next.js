// AR-7：右手で鉈を持つ技（第一段・第二段 D・第三段の候補）から、旧来の動きの技（強攻撃・見切り反撃・持ち替えの技）へ移る時の、見た目だけのつなぎ。単独で入れ切りできる。本編のファイルは変えない。
// 原因：旧来の技は、鉈を体の左手（コードの armR 側）に付けて振る。右手で持つ技から移ると、鉈・両手・足が1コマで飛ぶ（今の本編の第一段 → 強攻撃でも刃先 約229cm）。
// 直し：移る瞬間に見えている姿勢から始め、本編が作る姿勢との差を T 秒で消す。鉈は「右手に付いた位置」から「本編が置いた位置」へ、足は本当の足の位置から小さく踏み替えて移る。
// 変えない物：入力・受付・技の時計・当たりの計算（旧来の技の当たりは、もともと表示の姿勢ではなく技の表から計算する）・威力・移動。当たりの始まり（a0）の前に必ず終わる。
// 使い方：api・ki15 の後、live.js の後に読む。__ar7Next.set('off'｜'n3'｜'all')。n3＝第三段の後だけ、all＝第一段・第二段の後も
window.__ar7Next=(()=>{ "use strict"; const api=window.__ar7Api, V3=THREE.Vector3, Q4=THREE.Quaternion, M4=THREE.Matrix4, O={startAttack,animatePlayer}; let mode='off', X=null, log=[];
  const soft=u=>{ u=Math.min(1,Math.max(0,u)); return u*u*u*(10-15*u+6*u*u); }, slow=u=>{ u=Math.min(1,Math.max(0,u)); return u*u*(3-2*u); };
  const right=()=>pm.armL.userData.hand, held=()=>weaponPivot.parent===right();
  const feet=()=>{ pm.g.updateMatrixWorld(true); return pm.legs.map(l=>{ const f=l.userData.shin.children[0], q=f.getWorldQuaternion(new Q4()), v=new V3(0,0,1).applyQuaternion(q), r=new V3(1,0,0).applyQuaternion(q), yaw=Math.atan2(-r.z,r.x); return {toe:f.localToWorld(new V3(0,-.075,.14)),yaw,roll:Math.atan2(-v.y,v.x*Math.sin(yaw)+v.z*Math.cos(yaw))}; }); };
  const old=id=>id!=='N1'&&id!=='N2'&&id!=='N3';
  // 移る瞬間：見えている骨・足・鉈（右手から見た位置）を写す
  startAttack=(...a)=>{ const ok0=mode!=='off'&&pm.classic&&weaponMesh&&P.weapon==='nata2'&&held()&&!P.dodge&&!(P.stagger>0)&&!P.dead, was=P.atk?.id||(P.lastMv&&S.time-P.lastMvEnd<.5?P.lastMv:null), n3=was==='N3'||window.__ar7Live?.state().phase!=null; let pre=null; if(ok0&&(mode==='all'?true:n3)){ pm.g.updateMatrixWorld(true); weaponRig.updateMatrixWorld(true); const h=right().matrixWorld.clone().invert(); pre={snap:api.snap(),feet:feet(),grip:h.multiply(weaponMesh.matrixWorld),face:P.facing,x:P.x,z:P.z,was:was||'構え'}; } const ok=O.startAttack(...a);
    if(ok){ X=null; if(pre&&P.atk&&old(P.atk.id)&&!P.atk.chop){ const at=P.atk.a0; X={...pre,a:P.atk,T:Math.min(.24,Math.max(.05,at*.92))}; log.push({next:P.atk.id,from:pre.was,T:+X.T.toFixed(3)}); } } return ok; };
  const qa=new Q4(), qb=new Q4(), I=new Q4();
  animatePlayer=(dt,...x)=>{ O.animatePlayer(dt,...x); if(!X) return; if(P.atk!==X.a||P.dodge||P.stagger>0||P.dead||P.weapon!=='nata2'||!weaponMesh){ X=null; return; } ease(P.atk.t); };
  // 毎コマ「直前に見えていた姿勢」と「本編が作った姿勢」の差を、残りの割合 kr だけ残す。始めの差だけを消す作りだと、本編の強攻撃の途中の飛び（0.117秒に右手が1コマで 56cm）がそのまま出て、鉈の回転が途中で逆回りになる
  const k0=u=>1-slow(u), hero=()=>new M4().compose(new V3(P.x,groundH(P.x,P.z),P.z),new Q4().setFromAxisAngle(new V3(0,1,0),P.facing),new V3(1,1,1));
  function ease(t){ const B=pm.skin.skeleton.bones, u=t/X.T; if(u>=1){ X=null; return; } pm.g.updateMatrixWorld(true); weaponRig.updateMatrixWorld(true); const goal=feet(), H=hero(), Hi=H.clone().invert(), W=Hi.clone().multiply(weaponMesh.matrixWorld);
    if(!X.last){ const S0=X.snap; X.last={u:0,q:S0.bones.slice(0,9).map(b=>new Q4().fromArray(b.q)),p:S0.bones.slice(0,9).map(b=>new V3().fromArray(b.p)),foot:X.feet.map(f=>({x:f.toe.x,z:f.toe.z,h:f.toe.y-groundH(f.toe.x,f.toe.z),yaw:f.yaw,roll:f.roll}))}; X.far=goal.map((g,i)=>Math.hypot(X.last.foot[i].x-g.toe.x,X.last.foot[i].z-g.toe.z)); X.first=X.far[0]>=X.far[1]?0:1; }
    // 本編の旧来の技は、骨の一部（すね・足首・手首のひねりなど）を毎コマは書かない。つなぎの形が残らないように、本編が作った形を写しておき、次のコマの本編の計算の前に戻す
    const legs=[...pm.legs.flatMap(l=>[l,l.userData.shin,l.userData.shin.children[0]]),...B.slice(0,9)].map(o=>({o,p:o.position.clone(),q:o.quaternion.clone(),s:o.scale.clone()}));
    const L=X.last, kr=k0(u)/Math.max(1e-9,k0(L.u)); B.slice(0,9).forEach((b,i)=>{ const d=qa.copy(b.quaternion).invert().multiply(L.q[i]).normalize(); if(d.w<0) d.set(-d.x,-d.y,-d.z,-d.w); b.quaternion.multiply(qb.copy(I).slerp(d,kr)).normalize(); b.position.lerp(L.p[i],kr); L.q[i].copy(b.quaternion); L.p[i].copy(b.position); }); pm.g.updateMatrixWorld(true);
    // 足：遠い方の足から、片足ずつ踏み替える（0〜0.6、0.4〜1.0）。地面の上の位置で追いかける
    // 腰が低い間は、足を高く上げない（強攻撃の沈み込みで、足が腰の横まで折れ上がって見えた）。腰から0.5m下までを上限にし、つなぎの終わりで本編の高さへ戻す
    const hip=pm.legs.reduce((v,l)=>v+l.getWorldPosition(new V3()).y,0)/2-groundH(P.x,P.z);
    goal.forEach((g,i)=>{ const f=L.foot[i], q=x=>i===X.first?x/.6:(x-.4)/.6, w=1-soft(q(u)), r=w/Math.max(1e-9,1-soft(q(L.u))), g0=g.toe.y-groundH(g.toe.x,g.toe.z), low=Math.min(g0,Math.max(.05,hip-.5)), gh=low+(g0-low)*slow((u-.7)/.3); f.x=g.toe.x+(f.x-g.toe.x)*r; f.z=g.toe.z+(f.z-g.toe.z)*r; f.h=gh+(f.h-gh)*r; f.yaw=g.yaw+angDiff(g.yaw,f.yaw)*r; f.roll=g.roll+angDiff(g.roll,f.roll)*r; const lift=Math.min(.09,X.far[i]*.16)*Math.sin(Math.PI*Math.min(1,Math.max(0,q(u))))**2; nataLegIK(pm.legs[i],new V3(f.x,groundH(f.x,f.z)+f.h+lift,f.z),f.yaw,f.roll,i?1:-1,true); });
    // 鉈：はじめは右手と一緒に動き、だんだん本編が置いた所へ移る（主人公から見た位置で追いかける）
    pm.g.updateMatrixWorld(true); const R=Hi.clone().multiply(right().matrixWorld), h=slow((u-.1)/.9), wk=k0((u-.05)/.95)/Math.max(1e-9,k0((L.u-.05)/.95)); if(!X.w){ const G=new M4().multiplyMatrices(R,X.grip); X.w={p:new V3(),q:new Q4(),s:new V3()}; G.decompose(X.w.p,X.w.q,X.w.s); X.R=R.clone(); }
    { const D=R.clone().multiply(X.R.clone().invert()), dp=new V3(), dq=new Q4(), ds=new V3(), moved=X.w.p.clone().applyMatrix4(D); D.decompose(dp,dq,ds); X.w.p.lerp(moved,1-h); X.w.q.premultiply(qa.copy(I).slerp(dq,1-h)).normalize(); X.R=R.clone(); }
    const wp=new V3(), wq=new Q4(), ws=new V3(); W.decompose(wp,wq,ws); X.w.p.lerp(wp,1-wk); X.w.q.slerp(wq,1-wk).normalize(); L.u=u;
    // 低い構えから移る時は、鉈が脚の前を横切る。通り道を、前と上へ小さくふくらませる（始めと終わりは0）
    X.low??=Math.min(1,Math.max(0,(1.0-X.w.p.y)/.25)); const b=X.low*Math.sin(Math.PI*Math.min(1,u*1.15))**2*(u<.87?1:0), arc=new V3(0,.16*b,.2*b);
    const keep={p:weaponMesh.position.clone(),q:weaponMesh.quaternion.clone()}, m=weaponMesh.parent.matrixWorld.clone().invert().multiply(H).multiply(new M4().compose(X.w.p.clone().add(arc),X.w.q,ws)), s=new V3(); m.decompose(weaponMesh.position,weaponMesh.quaternion,s); weaponMesh.updateMatrixWorld(true); X.keep=keep; keep.legs=legs; restore(); }
  // 本編は鉈の模型の位置を毎コマ書かない時がある。次のコマの計算の前に、混ぜる前の位置へ戻す
  function restore(){ const w=weaponMesh, k=X.keep; const f=animatePlayerBefore; animatePlayerBefore=()=>{ w.position.copy(k.p); w.quaternion.copy(k.q); for(const b of k.legs){ b.o.position.copy(b.p); b.o.quaternion.copy(b.q); b.o.scale.copy(b.s); } animatePlayerBefore=null; }; }
  let animatePlayerBefore=null; { const g=animatePlayer; animatePlayer=(...x)=>{ if(animatePlayerBefore) animatePlayerBefore(); return g(...x); }; }
  return {set(m='all'){ mode=m; X=null; log=[]; },mode:()=>mode,log:()=>log,on:()=>!!X};
})();
