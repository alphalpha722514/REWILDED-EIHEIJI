// KI-15 の独立修正（AR-6B-1）。第三段の部品（live.js）には依存しない。攻撃の後に歩き・走りへ移る間（PAR_BODY97.blendOut＝0.12秒）の混ぜ方だけを置き換える。
// 原因：p97Blend は、骨へ「止めた姿」の回転を書いた後に、同じ骨から「移る先」を読む（引数は後に評価される）。移る先が失われ、混ざらずに止まってから飛ぶ。
// mode：'off'＝今の本編のまま、'ar5'＝移る先を先に写す（回転だけ）、
//   'ar6'＝上体と腰は 'ar5' と同じ。脚は、直前に見えていた足の世界の位置から、歩き・走りの足の位置へ、決めた速さ以内で追いつかせ、本編の nataLegIK で解き直す。
//   接地している足は目標が動かないので、すべらない。走り出しで目標が一気に飛ぶ時（本編の作り）も、1コマで飛ばずに踏み替える。追いついたら何もしない。攻撃の後の 0.6秒だけ働き、攻撃・回避・よろけでは働かない。
window.__ki15=(()=>{ "use strict";
  const V3=THREE.Vector3, Q4=THREE.Quaternion, O={animatePlayer,p97Blend}, soft=u=>{ u=Math.min(1,Math.max(0,u)); return u*u*u*(10-15*u+6*u*u); }; let mode='off', pre=null, opt={};
  // 足の世界の位置（つま先）・向き・つま先の上げ下げ。nataLegIK と同じ取り方
  function feet(){ pm.g.updateMatrixWorld(true); return pm.legs.map(l=>{ const f=l.userData.shin.children[0], toe=f.localToWorld(new V3(0,-.075,.14)), v=new V3(0,0,1).applyQuaternion(f.getWorldQuaternion(new Q4())), yaw=Math.atan2(v.x,v.z), z=.20*pm.root.scale.y, slope=Math.atan2(groundH(toe.x-z*Math.sin(yaw),toe.z-z*Math.cos(yaw))-groundH(toe.x,toe.z),z); return {toe,yaw,roll:Math.asin(Math.max(-1,Math.min(1,-v.y)))-slope}; }); }
  const HOLD=.6, SLOW=10.1, RUN=2.85; let K=null; // K＝追いかけている足。速さの上限（m/秒）は、10.1 か 体の速さの2.85倍の大きい方
  animatePlayer=(dt,...x)=>{ if(mode!=='ar6'||!pm.legs) return O.animatePlayer(dt,...x); pre=feet(); const r=O.animatePlayer(dt,...x); if(K) chase(dt); return r; }; // pre＝このコマで動かす前＝直前に見えていた足
  const O97=p97Snap; p97Snap=s=>{ O97(s); if(mode==='ar6') K={t:0,f:null,px:null}; };
  function chase(dt){ if(P.atk||P.dodge||P.stagger>0||P.dead){ K=null; return; } K.t+=dt; const goal=K.goal||feet(), ease=1-soft(K.t/PAR_BODY97.blendOut); if(!K.off) K.off=goal.map((g,i)=>pre[i].toe.clone().sub(g.toe)); goal.forEach((g,i)=>{ const o=K.off[i], far=Math.hypot(o.x,o.z); g.toe.addScaledVector(o,ease); g.toe.y+=Math.min(.06,far*.12)*Math.sin(Math.PI*Math.min(1,K.t/PAR_BODY97.blendOut))**2; }); /* 始めのずれは 0.12秒で消す */ const v=K.px&&dt>0?Math.hypot(P.x-K.px[0],P.z-K.px[1])/dt:0, cap=Math.max(opt.slow||SLOW,(opt.run||RUN)*v)*dt; K.px=[P.x,P.z]; K.goal=null; if(!K.f) K.f=pre.map(p=>({toe:p.toe.clone(),yaw:p.yaw,roll:p.roll,h:0}));
    const D=K.f.map((f,i)=>Math.hypot(goal[i].toe.x-f.toe.x,goal[i].toe.z-f.toe.z)), lead=D[0]>=D[1]?0:1, two=Math.min(...D)>.03&&Math.max(...D)>cap&&(K.wait=(K.wait||0)+dt)<(opt.hold??.03); /* 両足とも遠い時は、遠い方の足から踏み替え、もう片方はその間、地面に残す（最大 0.03秒） */ let far=0; const u=Math.min(1,K.t/PAR_BODY97.blendOut), k=1-Math.exp(-dt/.035); pm.g.updateMatrixWorld(true); /* 腰を混ぜた後の位置で、脚を解き直す */ K.f.forEach((f,i)=>{ const g=goal[i], dx=g.toe.x-f.toe.x, dz=g.toe.z-f.toe.z, d=Math.hypot(dx,dz), m=two&&i!==lead?0:d>cap?cap/d:1; f.toe.x+=dx*m; f.toe.z+=dz*m; const rest=d*(1-m), lift=Math.min(.09,rest*.3), y=g.toe.y-groundH(g.toe.x,g.toe.z)+groundH(f.toe.x,f.toe.z); f.h+=(lift-f.h)*(u<1||rest>1e-4?.5:1); f.toe.y=y+f.h; f.yaw+=angDiff(f.yaw,g.yaw)*(rest>1e-4||K.t<.12?k:1); f.roll+=(g.roll-f.roll)*(rest>1e-4||K.t<.12?k:1); far=Math.max(far,rest,f.h,Math.abs(angDiff(f.yaw,g.yaw))*.1); nataLegIK(pm.legs[i],f.toe.clone(),f.yaw,f.roll,i?1:-1,true); }); pm.g.updateMatrixWorld(true); if(K.t>HOLD&&far<1e-3) K=null; }
  p97Blend=(s,dt)=>{ if(mode==='off'||!s.b97blend) return O.p97Blend(s,dt); const B=s.b97blend, T=PAR_BODY97.blendOut; B.t+=dt; const w=THREE.MathUtils.smoothstep(B.t,0,T); if(mode==='ar6'&&K) K.goal=feet(); /* 腰を混ぜる前の、歩き・走りの足の位置 */
    s.bones.forEach(({bone},i)=>{ const q=bone.quaternion.clone(), p=bone.position.clone(); if(mode==='ar6'&&K&&i>8) return; /* 脚は、混ぜずに目標のまま（後で chase が解き直す） */ bone.position.lerpVectors(B.bones[i].p,p,w); bone.quaternion.copy(B.bones[i].q).slerp(q,w); });
    if(w>=1) s.b97blend=null; };
  return {set(m,o={}){ mode=m; opt=o; },mode:()=>mode,feet};
})();
