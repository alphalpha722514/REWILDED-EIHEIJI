// KI-20R：走りながら第一段を出した時に、両足の間が脚の届く長さを超えて腰が沈む不具合を直す、独立した部品（研究。本編・CF-1-F の部品は変えない）。
// 原因：攻撃を始めた瞬間、走りの蹴り出しの直後で両足とも宙にあると、①体の後ろ遠くの宙にある左足が、次の1コマでその場の地面に固定されて支える足になり、②右足はそこからさらに前へ踏み込む
// 直し（案B）：宙にある左足を、その場の真下ではなく、届く所へ降ろして支える足にする。降ろす途中の足は、走りの時と同じく腰を縛らない（縛りは、着くまでに少しずつ入れる）。足りない時だけ、右足の着く先も手前にする
//   どれだけ寄せるかは、ゲーム自身の腰の計算（parSupportHeight）で踏み込みを先に試し、腰が下がり過ぎる時だけ、必要な最小の量。立ち止まり・歩き・左足が前の走りでは何もしない。位置・時計・当たり・威力は触らない
// 案A（比べる用）：左足は動かさず、右足の着く先だけを手前にする
window.__ki20=(()=>{ "use strict"; let mode='off', last=null, busy=false, live=null;
  // ok＝骨盤の下がり（立った高さが 0）。これより下がらないなら何もしない（ふつうの走りの踏み込みは -0.15〜-0.24）。下がり過ぎる時は ok〜ok−give の間へ、連続に抑える。land＝左足を降ろし終える時刻（秒。直前のコマから 0.06秒は掛ける）。full＝この距離より短い時は、降ろす時間も短くする。soft＝下がり過ぎがこの大きさになるまで、直しを少しずつ効かせる。near＝下がり過ぎがこれより小さい時は、寄せる量も 0 へ連続に小さくする
  const C={ok:-.245,give:.03,land:.08,full:.12,soft:.06,near:.02,cut:.6,times:[.008,.017,.025,.034,.042,.05,.06,.07,.083,.1,.117,.133,.15,.167,.2,.233,.267,.3]};
  const F=p98Feet, H=parSupportHeight, V=()=>new THREE.Vector3(), SM=THREE.MathUtils.smoothstep, ease=u=>u*u*(3-2*u), go=u=>1.25*u-.25*u*u*u*u*u, /* 走りの勢いのまま動き、着く時だけゆるめる */ up=f=>Math.max(0,f.toe.y-groundH(f.toe.x,f.toe.z)-.016), sit=v=>{ v.y=groundH(v.x,v.z)+.016; return v; };
  function feet(s,b,t,q){ const pl=P98_PLAN.R, keep=pl.lunge; pl.lunge=keep-q.cut; try{ F(s,b,b.wB?p99Warp(b.wB,t):t); }finally{ pl.lunge=keep; }
    if(t<q.tau){ const k=go(clamp((t-q.t0)/(q.tau-q.t0),0,1)), L=s.feet[1]; L.toe.lerpVectors(q.fromL,q.toL,k); L.toe.y=groundH(L.toe.x,L.toe.z)+.016+q.hL*(1-k); L.roll*=k; }
    if(q.turn) q.turn.forEach((c,i)=>{ if(!c||t>=c.end) return; const f=s.feet[i], k=ease(clamp((t-q.t0)/(c.end-q.t0),0,1)); if(!(i?t<q.tau:q.hR)) f.toe.y+=c.h*(1-k); spin(f,f.yaw+c.d*(1-k)); f.toe.x+=c.x*(1-k); f.toe.z+=c.z*(1-k); });
    if(q.hR&&t<q.endR) s.feet[0].toe.y+=q.hR*q.a*(1-ease(clamp((t-q.t0)/(q.endR-q.t0),0,1))); } // 宙にある右足を、踏み切る前に1コマだけ地面へ置かない
  // 腰を縛る強さ：宙にある足は、着くまでに 0→1。直しが小さい時は 1（元の計算）へ連続につながる
  const bind=(t,q)=>{ const e=q.t0, w=i=>q.turn&&q.turn[i]?SM(t,lerp(e,q.turn[i].end,.3),q.turn[i].end):1; return [Math.min(w(0),q.hR?lerp(1,SM(t,.05,.125),q.a):1), Math.min(w(1),q.tau?lerp(1,SM(t,lerp(e,q.tau,.25),q.tau),q.a):1)]; };
  function support(s,t,q){ const y=s.base.body.position.y, [r,l]=bind(t,q), one=(a,b)=>{ if(!a&&!b) return [y,0]; const s2={...s,run:{feet:[{stance:a,u:.5},{stance:b,u:.5}]},cutShiftZ:0}; return [Math.min(y,H(s2,1,true)),s2.cutShiftZ]; }; let h=0, z=0;
    for(const [w,a,b] of [[r*l,true,true],[r*(1-l),true,false],[(1-r)*l,false,true],[(1-r)*(1-l),false,false]]) if(w>1e-6){ const o=one(a,b); h+=w*o[0]; z+=w*o[1]; } s.cutShiftZ=z; return h; }
  // 踏み込みを写しの上で試し、骨盤がいちばん下がった時の下がり（m）を返す。攻撃で体が進む分（坂の登り降り）も入れる
  function low(s,b,q){ const s2={...s,feet:b.feet0.map(f=>({toe:f.toe.clone(),from:f.toe.clone(),goal:f.toe.clone(),yaw:f.yaw,fromYaw:f.yaw,roll:0})),pose:s.pose.slice()}, b2={...b,fx:false,F2:false,land:[null,null],rLand:null,lFrom:null,feet0:b.feet0.map(f=>({toe:f.toe.clone(),yaw:f.yaw}))}; if(q.toL) b2.feet0[1].toe.copy(q.toL);
    const x=P.x, z=P.z, g=pm.g.position.clone(), g0=groundH(x,z), a=b.a; let m=9; try{ for(const t of C.times){ if(t<=q.t0) continue; const d=a.lungeV*Math.max(0,Math.min(t/a.sp,a.a1)-b.t/a.sp); P.x=x+Math.sin(P.facing)*d; P.z=z+Math.cos(P.facing)*d; pm.g.position.set(g.x+P.x-x,g.y+groundH(P.x,P.z)-g0,g.z+P.z-z); pm.g.updateWorldMatrix(true,false);
        feet(s2,b2,t,q); parResetBase(s2); p97Pose(s2,b2,t); m=Math.min(m,support(s2,t,q)*pm.root.scale.y); } }finally{ P.x=x; P.z=z; pm.g.position.copy(g); pm.g.updateWorldMatrix(true,false); } return m; }
  const aim=h=>C.ok-C.give*(1-Math.exp(-(C.ok-h)/C.give));
  // 足りる量のうち、いちばん小さい物。どこでも足りない時は、いちばん良くなる量のうち、小さい物
  function solve(f,want){ let p=f(0), best=[p,0]; if(p>=want) return 0; for(let i=1;i<=10;i++){ const v=f(i/10); if(v>=want){ let a=(i-1)/10,b=i/10; for(let j=0;j<9;j++){ const c=(a+b)/2; if(f(c)<want) a=c; else b=c; } return b; } if(v>best[0]+.002) best=[v,i/10]; } return best[1]; }
  // 宙にある足の向き：走りで後ろへ蹴り上げた足は上下が返り、水平に写した向きが前後ひっくり返る。そのまま着くと、つま先が後ろ向きの足になる。体の向きと 90°以上違う宙の足だけ、宙にある間（TURN 秒。右足は踏み切るまで、左足は降ろすまで）に、体の向きから ±0.35 の中へ回す
  //   着いた時の足首の位置は元と同じにするので、着いた後の脚と腰は元のまま。上下が返っている足は、本当の向き（反対側）に読み直し、描かれていたつま先の位置からなめらかに移す。返っていない足（振り向いた直後など）は、今の向きから足首を軸に回す
  const YAW=.35, TURN=[.045,.075], spin=(f,y)=>{ const o=.14*pm.root.scale.y, h=up(f); f.toe.x+=o*(Math.sin(y)-Math.sin(f.yaw)); f.toe.z+=o*(Math.cos(y)-Math.cos(f.yaw)); f.toe.y=groundH(f.toe.x,f.toe.z)+.016+h; f.yaw=y; };
  const odd=f=>up(f)>.014&&Math.abs(angDiff(P.facing,f.yaw))>Math.PI/2, over=i=>{ const o=pm.legs[i].userData.shin.children[0]; return V().set(0,1,0).applyQuaternion(o.getWorldQuaternion(new THREE.Quaternion())).y<0; };
  const N0=parN1Feet; parN1Feet=(s,a,...r)=>{ const first=mode==='B'&&a.id==='N1'&&(s.strike!==a||!s.entryPose), was=first?[over(0),over(1)]:null, o=N0(s,a,...r); if(first) s.kiT0={a,t:r[0]}; if(first) s.feet.forEach((f,i)=>{ if(odd(f)&&was[i]){ f.yaw+=Math.PI; f.fromYaw=f.yaw; (s.kiOver=s.kiOver&&s.kiOver.a===a?s.kiOver:{a})[i]=true; } }); return o; };
  function turns(s,b,t0){ return b.feet0.map((f,i)=>{ const d=angDiff(P.facing,f.yaw), ov=s.kiOver&&s.kiOver.a===b.a&&s.kiOver[i]; if(!odd(f)&&!ov) return null; const from=f.yaw, h=up(f), x0=f.toe.x, z0=f.toe.z, o=.28*pm.root.scale.y; if(ov){ f.toe.x+=o*Math.sin(from); f.toe.z+=o*Math.cos(from); } const ox=f.toe.x, oz=f.toe.z; spin(f,P.facing+clamp(d,-YAW,YAW)); return {d:angDiff(f.yaw,from),h,x:x0-ox,z:z0-oz,end:Math.max(TURN[i],t0+(i?.06:.03))}; }); }
  function plan(s,b){ const t0=s.kiT0&&s.kiT0.a===b.a?s.kiT0.t:0, turn=mode==='B'?turns(s,b,t0):[null,null], any=turn.some(Boolean), none={toL:null,cut:0,tau:0,a:0,hL:0,hR:0,turn:any?turn:null,t0,endR:Math.max(.05,t0+.03)}, h0=low(s,b,none), hL=up(b.feet0[1]), hR=up(b.feet0[0]), r={h0:+h0.toFixed(4),h:+h0.toFixed(4),L:0,cut:0,tau:0,airL:hL>.014,airR:hR>.014}; r.turn=any; last=r; if(h0>=C.ok) return any?none:null;
    const w0=SM(C.ok-h0,0,C.near), want=aim(h0), q={...none,fromL:b.feet0[1].toe.clone(),hL,a:SM(C.ok-h0,0,C.soft)}; if(mode==='B'&&r.airR) q.hR=hR;
    if(mode==='B'&&r.airL){ const nom=parRestToe(s,1,V()), full=Math.hypot(nom.x-q.fromL.x,nom.z-q.fromL.z), to=k=>k?{...q,toL:sit(q.fromL.clone().lerp(nom,k)),tau:t0+Math.max(C.land-t0,.06)*SM(full*k,0,C.full)}:q, k=solve(x=>low(s,b,to(x)),want)*w0; Object.assign(q,to(k)); r.L=+(full*k).toFixed(4); }
    if(low(s,b,q)<want-.02){ const k=solve(x=>low(s,b,{...q,cut:C.cut*x}),want-.02)*w0; q.cut=C.cut*k; r.cut=+q.cut.toFixed(4); }
    r.h=+low(s,b,q).toFixed(4); r.tau=+q.tau.toFixed(4); r.a=+q.a.toFixed(3); if(q.toL) b.feet0[1].toe.copy(q.toL); return q; }
  p98Feet=(s,b,t)=>{ live=null; if(busy||mode==='off'||!b.a||b.a.id!=='N1'||b.n2) return F(s,b,t); if(b.ki===undefined){ busy=true; try{ b.ki=plan(s,b); if(b.ki||last.turn) b.kiInfo={...last}; }finally{ busy=false; } } if(!b.ki) return F(s,b,t); feet(s,b,b.t,b.ki); live=b; };
  // 本番の腰の計算。宙の足が脚の届く外にある時は、足の目標を届く所まで引き寄せる（脚だけが伸び切って、足が目標に追い付かない事が無いように）
  parSupportHeight=(s,g,fit=false,...r)=>{ const b=live; if(!b||busy||!fit||s.b97!==b||b.t>=.16) return H(s,g,fit,...r); const q=b.ki, h=support(s,b.t,q), k=pm.root.scale.y, B=s.base.body;
    for(const i of [0,1]){ if(!((i?b.t<q.tau:q.hR&&b.t<.125)||q.turn&&q.turn[i]&&b.t<q.turn[i].end)) continue; const f=s.feet[i], leg=pm.legs[i], sh=leg.userData.shin, len=(-sh.position.y-sh.children[0].position.y)*k*.985, hip=V().copy(leg.position).sub(s.pelvis).applyQuaternion(B.quaternion).add(s.pelvis); hip.x+=B.position.x; hip.y+=h; hip.z+=B.position.z+s.cutShiftZ; hip.multiplyScalar(k).applyMatrix4(pm.g.matrixWorld);
      for(let n=0;n<3;n++){ const x=Math.sin(f.yaw), z=Math.cos(f.yaw), o=.20*k, p=Math.atan2(groundH(f.toe.x-o*x,f.toe.z-o*z)-groundH(f.toe.x,f.toe.z),o)+(f.roll||0), back=(.14*Math.cos(p)-.075*Math.sin(p))*k, d=V().set(f.toe.x-back*x,f.toe.y+(.075*Math.cos(p)+.14*Math.sin(p))*k,f.toe.z-back*z).sub(hip), L=d.length(); if(L<=len) break; f.toe.addScaledVector(d,-(L-len)/L); } }
    return h; };
  return {set(m){ if(!['off','A','B'].includes(m)) throw new Error('off・A・B のどれか'); mode=m; },mode:()=>mode,last:()=>last,C};
})();
