// QA 専用・隔離した試作（本編には入れない）：PA-R 通常攻撃1段目の全身動作の再建試験（2026-12-11、Claude）。
// ゲームの時計を止めた試遊版の中で、主人公の模型（makeHumanClassic・PA-R の骨と同じ作業姿勢の流れ）に、試作の時刻 τ の姿勢を作る。
// 今までの作り（全身30値のキーを同じ時刻で直線につなぐ）をやめ、次の4層で作る。
//   1 支持の計画：左右の足の接地・離地・着地の時刻と世界の位置（足は IK で地面に置く）。主人公の位置 P は本編の1段目と同じ（0〜0.2秒で前へ 0.35m）。
//   2 骨盤と重心：骨盤の位置（前後・左右・高さ）と向きを、部位ごとの時刻のずれを持つなめらかな曲線（キー間の速さが連続）で作る。腰が先、胸が後。
//   3 腕と鉈：鉈を持つ手（体の右）の手首の通り道と、刃の向き（振りの面）を世界で決め、肩・肘・手首を IK で解く。前腕のひねりは手首から前腕へ移す。
//   4 頭と首：的（敵の胸）を見る。胸の回りに少しだけ引かれ（0.15）、ばねで遅れて追い、着地と接触でうなずく。胸に対する回りに限り（左右 ±60°・上下 ±30°）。
// 時刻はゲームの1段目の時計に合わせてある（接触 0.167 秒＝刃先が正面。a0＝0.11・a1＝0.20）。ヒットストップは入れない（第1関門）。
(()=>{
const D2R=Math.PI/180, V=()=>new THREE.Vector3(), Q=()=>new THREE.Quaternion();
const sm=(e0,e1,x)=>THREE.MathUtils.smoothstep(x,e0,e1);
// キー [[t,v],…] を、端の速さ0・キーの間の速さが連続する3次の曲線でつなぐ（キーごとに止まらない）
function curve(keys,t){
  const n=keys.length; if(t<=keys[0][0]) return keys[0][1]; if(t>=keys[n-1][0]) return keys[n-1][1];
  let i=0; while(t>keys[i+1][0]) i++;
  const [t0,v0]=keys[i],[t1,v1]=keys[i+1], h=t1-t0, u=(t-t0)/h;
  const m=j=>(j<=0||j>=n-1)?0:(keys[j+1][1]-keys[j-1][1])/(keys[j+1][0]-keys[j-1][0]);
  const m0=m(i)*h, m1=m(i+1)*h, u2=u*u, u3=u2*u;
  return (2*u3-3*u2+1)*v0+(u3-2*u2+u)*m0+(-2*u3+3*u2)*v1+(u3-u2)*m1;
}
const vcurve=(keys,t,out)=>out.set(curve(keys.map(k=>[k[0],k[1][0]]),t),curve(keys.map(k=>[k[0],k[1][1]]),t),curve(keys.map(k=>[k[0],k[1][2]]),t));
const B97=window.B97={cfg:{T:.80,D:.35,Pv:1.75,head:1,pitchW:.5,headFollow:.15,headW:28,neck:[60,30],eyes:1,ik:1}};
// ---- 1 支持の計画（O：攻撃を始めた所。x＝体の左・z＝前。足の「つま先」の点） ----
// 体の左足：0.03〜0.135秒で前へ踏み込む（接触の前に着く）。接触から振り抜きで体重を乗せ、0.42〜0.56秒で少しだけ引いて構えの幅へ。
// 体の右足：接触まで支持。0.17〜0.24秒にかかとを上げてつま先で内へ回り（腰の回りについて行く）、0.22〜0.38秒で前へ運んで構えの前足へ。
B97.plan={
  L:{lift:[.030,.135],land:[.035,.10],h:.07,yawLand:12, settle:[.42,.56],sh:.012}, // 体の左足（feet[1]）。land＝構えの位置＋P の移動からのずれ [x,z]
  R:{pivot:[.165,.24],roll:.38,yawPivot:28,lift:[.225,.385],h:.06}                  // 体の右足（feet[0]）
};
// ---- 2 骨盤と胸（骨盤＝股関節の中点の位置は O の座標、m。向きは度） ----
B97.keys={
  // 骨盤の位置：構えからのずれ（P の移動 0.35m を含む世界の位置）
  pelZ:[[0,0],[.045,-.012],[.10,.07],[.135,.17],[.17,.25],[.22,.33],[.30,.37],[.45,.355],[.65,.35]],
  pelX:[[0,0],[.06,-.035],[.12,-.005],[.17,.045],[.25,.05],[.40,.005],[.60,0]],
  pelY:[[0,0],[.06,-.022],[.115,-.012],[.175,-.058],[.25,-.052],[.40,-.02],[.60,0]],
  // 骨盤の回り：Y＝体の左へ＋（溜めで右へ、接触の前に先に返り、振り抜きで左へ）・X＝前傾・Z＝横の傾き
  pelYaw:[[0,0],[.03,-2],[.085,-16],[.125,2],[.167,24],[.22,36],[.28,38],[.42,16],[.62,0]],
  pelPit:[[0,0],[.07,3],[.17,7],[.26,6],[.45,2],[.62,0]],
  pelRol:[[0,0],[.06,4],[.17,-5],[.28,-4],[.45,-1],[.62,0]],
  // 胸の骨盤に対する回り（遅れて追い、追い越す）
  chYaw:[[0,0],[.04,-6],[.105,-30],[.135,-20],[.167,-2],[.215,10],[.27,12],[.36,6],[.55,0]],
  chPit:[[0,0],[.08,-4],[.17,4],[.25,5],[.40,2],[.58,0]],
  chRol:[[0,0],[.09,-6],[.17,4],[.26,7],[.42,2],[.58,0]],
  // 空いた腕（体の左）：溜めで前へ伸ばして的を指し、振りで体へ引き寄せる（振りの反動）。X・Y・Z・肘
  frX:[[0,0],[.10,-38],[.17,-10],[.24,18],[.36,6],[.58,0]],
  frZ:[[0,0],[.10,8],[.17,16],[.26,22],[.40,8],[.58,0]],
  frE:[[0,0],[.10,10],[.17,-25],[.26,-45],[.40,-15],[.58,0]],
  // 鉈を持つ手（体の右）の手首：P からの位置（x＝体の左・y＝地面から・z＝前）。0 と最後は構えの手首（始めに測る）
  hand:[[.05,[-.42,1.04,.08]],[.10,[-.50,1.10,-.08]],[.13,[-.46,1.00,.24]],[.167,[-.10,.93,.58]],[.20,[.16,.90,.62]],[.25,[.21,.86,.62]],[.32,[.15,.85,.58]],[.42,[-.06,.92,.54]]],
  // 刃の向き（握りから刃先へ。P の向きの座標）。溜め：右後ろの上へ寝かせる→右へ遅れて残る→接触で正面→振り抜きで左後ろへ
  // 刃の向きは「水平の方位（0＝前・＋＝体の左、度）」と「仰角（度）」の曲線（向きの成分を直接つなぐと、反対向きの間で刃が縮んで下を向いた）
  bladeAz:[[.05,-125],[.10,-150],[.13,-104],[.167,0],[.20,52],[.25,74],[.32,62],[.42,10]],
  bladeEl:[[.05,30],[.10,24],[.13,6],[.167,-6],[.20,-14],[.25,-26],[.32,-34],[.42,8]],
  swingN:[-.12,1,.10],     // 振りの面の法線（右上→左下へ少し斜めの横薙ぎ）。刃（刃の付いた縁）＝法線×刃の向き＝振る向きの前
  armW:[[0,0],[.035,1],[.36,1],[.58,0]],   // 手首の通り道と刃の向きの重み（0＝構えの腕のまま）
  pole:[[0,[-.70,-.40,-.55]],[.10,[-.75,-.45,-.45]],[.167,[-.35,-.92,.10]],[.25,[.0,-.75,.65]],[.45,[-.55,-.65,-.40]],[.60,[-.70,-.40,-.55]]] // 肘の向き（胸の座標）
};
// ---- 試作の状態 ----
const st={}; B97.st=st;
B97.begin=function(){
  const s=pm.par93||(pm.par93=withFxRandom(()=>parRig(pm)));
  st.s=s; st.O={x:P.x,z:P.z,f:P.facing,y:groundH(P.x,P.z)};
  st.sf=Math.sin(P.facing); st.cf=Math.cos(P.facing);
  st.guardPose=(s.pose.length?s.pose:PAR_GUARD[0]).slice(0,26);
  st.feet0=s.feet.map(f=>({toe:f.toe.clone(),yaw:f.yaw}));
  s.guard=1; s.pace=0; if(s.run){s.run.w=0;s.run.feet=null;} s.step=null;
  st.on=true;
  // 構えのまま1コマ作り、構えの手首・肘・刃の向き・骨盤を測る（τ=0 と最後をここにそろえる）
  B97.frame(0,true);
  const w=s.work, hand=w.handL, fore=w.foreL;
  st.wrist0=toP(hand.getWorldPosition(V()),0);
  st.elbow0=fore.getWorldPosition(V());
  const meshQ=weaponMesh.getWorldQuaternion(Q()), handQ=pm.armL.userData.hand.getWorldQuaternion(Q());
  st.h2m=handQ.clone().invert().multiply(meshQ);          // 手の骨→鉈の模型（一定）
  st.mesh0=rotP(meshQ.clone(),0,true);                     // 構えの鉈の向き（P の向きの座標）
  bladeAxes();
  st.pel0=hipMid(s);
  st.elbowPole0=toChest(st.elbow0.clone().sub(w.armL.getWorldPosition(V())).normalize());
  return 0;
};
B97.end=function(){ st.on=false; return 0; };
// P の向きの座標（x 左・y 上・z 前、原点は時刻 τ の P の真下）と世界の行き来
function Pz(t){ return B97.cfg.Pv*Math.min(t,B97.cfg.D/B97.cfg.Pv); }
function toW(v,t){ const z=v.z+Pz(t), x=v.x; return V().set(st.O.x+x*st.cf+z*st.sf, st.O.y+v.y, st.O.z-x*st.sf+z*st.cf); }
function toP(w,t){ const dx=w.x-st.O.x, dz=w.z-st.O.z; return V().set(dx*st.cf-dz*st.sf, w.y-st.O.y, dx*st.sf+dz*st.cf-Pz(t)); }
const fQ=()=>Q().setFromAxisAngle(V().set(0,1,0),st.O.f);
function rotP(q,t,inv){ return inv?fQ().invert().multiply(q):fQ().multiply(q); }
function dirW(v){ return v.clone().applyAxisAngle(V().set(0,1,0),st.O.f); }
function hipMid(s){ return s.work.legL.getWorldPosition(V()).add(s.work.legR.getWorldPosition(V())).multiplyScalar(.5); }
function toChest(v){ const q=st.s.work.chest.getWorldQuaternion(Q()).invert(); return v.clone().applyQuaternion(q); }
// 鉈の模型の局所の軸：刃の向き（握り→刃先）と、刃の付いた縁の向き（幅の向きのうち薄い側）
function bladeAxes(){
  const m=weaponMesh; m.updateMatrixWorld(true); const inv=new THREE.Matrix4().copy(m.matrixWorld).invert(), w=V(), l=V();
  const pts=[]; m.traverse(o=>{ if(!o.isMesh||!o.visible) return; const A=o.geometry.attributes.position; for(let i=0;i<A.count;i++){ w.fromBufferAttribute(A,i).applyMatrix4(o.matrixWorld); l.copy(w).applyMatrix4(inv); pts.push(l.clone()); } });
  const blade=pts.filter(p=>p.y<-.36); let tip=blade[0]; for(const p of blade) if(p.y<tip.y) tip=p;
  const rootP=V(); let n=0; for(const p of pts) if(p.y<-.30&&p.y>-.38){ rootP.add(p); n++; } rootP.multiplyScalar(1/Math.max(1,n));
  const ax=tip.clone().sub(rootP).normalize();
  // 幅の向き：刃の点を軸に垂直な面へ写し、広がりの大きい向き
  const e1=V().set(1,0,0).sub(ax.clone().multiplyScalar(ax.x)).normalize(), e2=V().crossVectors(ax,e1);
  let r1=[9,-9],r2=[9,-9]; for(const p of blade){ const a=p.dot(e1),b=p.dot(e2); r1=[Math.min(r1[0],a),Math.max(r1[1],a)]; r2=[Math.min(r2[0],b),Math.max(r2[1],b)]; }
  const wide=(r1[1]-r1[0])>(r2[1]-r2[0])?e1:e2, thin=wide===e1?e2:e1, rw=wide===e1?r1:r2;
  const side=(sgn)=>{ const lim=sgn>0?rw[1]-(rw[1]-rw[0])*.15:rw[0]+(rw[1]-rw[0])*.15; let lo=9,hi=-9; for(const p of blade){ const a=p.dot(wide); if(sgn>0?a>=lim:a<=lim){ const b=p.dot(thin); lo=Math.min(lo,b); hi=Math.max(hi,b);} } return hi-lo; };
  const edge=side(1)<side(-1)?wide.clone():wide.clone().negate();
  st.axL=ax; st.edgeL=edge; st.bladeLen=tip.distanceTo(rootP);
  B97.info={axis:ax.toArray().map(x=>+x.toFixed(3)),edge:edge.toArray().map(x=>+x.toFixed(3)),thickPos:+side(1).toFixed(4),thickNeg:+side(-1).toFixed(4)};
}
function basisQ(a1,b1,a2,b2){ // 局所の (a1,b1) を世界の (a2,b2) へ写す回転
  const A1=a1.clone().normalize(), B1=b1.clone().sub(A1.clone().multiplyScalar(b1.dot(A1))).normalize(), C1=V().crossVectors(A1,B1);
  const A2=a2.clone().normalize(), B2=b2.clone().sub(A2.clone().multiplyScalar(b2.dot(A2))).normalize(), C2=V().crossVectors(A2,B2);
  const M1=new THREE.Matrix4().makeBasis(A1,B1,C1), M2=new THREE.Matrix4().makeBasis(A2,B2,C2);
  return Q().setFromRotationMatrix(M2.multiply(M1.transpose()));
}
// ---- 1コマ ----
B97.frame=function(t,first){
  const s=st.s, cfg=B97.cfg, K=B97.keys;
  // 主人公の位置（本編の1段目と同じ移動）
  const pz=Pz(t); P.x=st.O.x+st.sf*pz; P.z=st.O.z+st.cf*pz; P.facing=st.O.f;
  pm.g.position.set(P.x,groundH(P.x,P.z),P.z); pm.g.rotation.y=P.facing; pm.g.updateMatrixWorld(true);
  parMount(s,true);
  // 1 足
  if(!first) placeFeet(s,t);
  parResetBase(s);
  const pose=st.guardPose.slice();
  if(!first){
    const sc=pm.root.scale.y;
    // 骨盤の位置：設計した世界のずれから P の移動を引き、模型の単位へ
    const dz=curve(K.pelZ,t)-pz, dx=curve(K.pelX,t), dy=curve(K.pelY,t);
    pose[0]+=dx/sc; pose[1]+=dz/sc; pose[2]+=dy/sc;
    pose[3]+=curve(K.pelPit,t); pose[4]+=curve(K.pelYaw,t); pose[5]+=curve(K.pelRol,t);
    pose[6]+=curve(K.chPit,t); pose[7]+=curve(K.chYaw,t); pose[8]+=curve(K.chRol,t);
    pose[16]+=curve(K.frX,t); pose[18]+=curve(K.frZ,t); pose[19]+=curve(K.frE,t);
  }
  parApplyKey(s,pose);
  const lift=first?0:Math.min(0,parSupportHeight(s,1,true)-s.base.body.position.y);
  st.lift=lift;
  parPelvis(s);
  pm.root.position.set(0,0,0);
  parBeginSolve(s);
  if(!first){ s.work.body.position.z+=s.cutShiftZ||0; s.work.body.position.y+=lift; }
  s.work.body.updateMatrixWorld(true);
  for(const [i,side] of ['L','R'].entries()){
    const f=s.feet[i]; nataLegIK(s.work['leg'+side],f.toe,f.yaw,f.roll||0,i?1:-1,true);
  }
  s.root.updateMatrixWorld(true);
  if(!first&&cfg.ik) armIK(s,t);
  if(!first&&cfg.head) headLook(s,t);
  parDisplay(s);
  parWeapon(s,null);
  if(typeof HOL!=='undefined'&&HOL.hip) parHolster(s,HOL.hip);
  pm.g.updateMatrixWorld(true);
  return 0;
};
function placeFeet(s,t){
  const pl=B97.plan, D=B97.cfg.D, fw=V().set(st.sf,0,st.cf), lf=V().set(st.cf,0,-st.sf);
  const R=s.feet[0], L=s.feet[1], r0=st.feet0[0], l0=st.feet0[1];
  const ease=u=>u*u*u*(10+u*(-15+6*u));
  const put=(f,a,b,u,h,yaw)=>{ const k=ease(u); f.toe.lerpVectors(a,b,k); f.toe.y=groundH(f.toe.x,f.toe.z)+.016+h*Math.sin(Math.PI*u); f.yaw=yaw; };
  // 体の左足：踏み込み → 落ち着き
  const lLand=l0.toe.clone().addScaledVector(fw,D+pl.L.land[1]).addScaledVector(lf,pl.L.land[0]);
  const lEnd=l0.toe.clone().addScaledVector(fw,D);
  const u1=clamp((t-pl.L.lift[0])/(pl.L.lift[1]-pl.L.lift[0]),0,1), u2=clamp((t-pl.L.settle[0])/(pl.L.settle[1]-pl.L.settle[0]),0,1);
  if(u2<=0) put(L,l0.toe,lLand,u1,pl.L.h,l0.yaw+pl.L.yawLand*D2R*ease(u1));
  else put(L,lLand,lEnd,u2,pl.L.sh,l0.yaw+pl.L.yawLand*D2R*(1-ease(u2)));
  L.roll=0;
  // 体の右足：支持 → かかとを上げて内へ回る → 前へ運ぶ
  const rEnd=r0.toe.clone().addScaledVector(fw,D);
  const pv=clamp((t-pl.R.pivot[0])/(pl.R.pivot[1]-pl.R.pivot[0]),0,1), u3=clamp((t-pl.R.lift[0])/(pl.R.lift[1]-pl.R.lift[0]),0,1);
  const pivotYaw=pl.R.yawPivot*D2R*ease(pv)*(1-ease(u3));
  put(R,r0.toe,rEnd,u3,pl.R.h,r0.yaw+pivotYaw);
  R.roll=pl.R.roll*Math.sin(Math.PI*.5*ease(pv))*(1-ease(clamp(u3*1.6,0,1)));
}
// ---- 3 腕の IK（鉈を持つ体の右腕＝作業姿勢の armL・foreL・handL） ----
function armIK(s,t){
  const K=B97.keys, w=s.work, arm=w.armL, fore=w.foreL, hand=w.handL;
  const wgt=curve(K.armW,t); if(wgt<=0) return;
  // 手首の目標（P の座標のキー。端は構えの手首）
  const keys=[[0,st.wrist0.toArray()],...K.hand,[.58,st.wrist0.toArray()]];
  const tgt=toW(vcurve(keys,t,V()),t);
  // 刃の向き・刃の縁
  const az=curve(K.bladeAz,t)*D2R, el=curve(K.bladeEl,t)*D2R;
  const dirP=V().set(Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)*Math.cos(el));
  const nP=V().fromArray(K.swingN).normalize();
  const edgeP=V().crossVectors(nP,dirP).normalize();
  const qSwingP=basisQ(st.axL,st.edgeL,dirP,edgeP);
  // 鉈の向き：構え（P の座標で一定）から振りの向きへ（キーの区間の外は構えへ戻る）
  const inSwing=sm(.035,.07,t)*(1-sm(.42,.58,t));
  const qMeshW=rotP(st.mesh0.clone().slerp(qSwingP,inSwing),t,false);
  // 2 本の骨の IK
  const S=arm.getWorldPosition(V()), sc=arm.getWorldScale(V()).x;
  const u1=fore.position.clone(), u2=hand.position.clone(); const l1=u1.length()*sc, l2=u2.length()*sc;
  const to=tgt.clone().sub(S); let d=to.length(); d=clamp(d,Math.abs(l1-l2)+1e-3,l1+l2-1e-3); const dir=to.normalize();
  const poleC=vcurve(K.pole,t,V()).normalize(); const pole=poleC.applyQuaternion(w.chest.getWorldQuaternion(Q()));
  const perp=pole.clone().sub(dir.clone().multiplyScalar(pole.dot(dir))).normalize();
  const a=(l1*l1-l2*l2+d*d)/(2*d), h=Math.sqrt(Math.max(0,l1*l1-a*a));
  const E=S.clone().addScaledVector(dir,a).addScaledVector(perp,h), Wp=S.clone().addScaledVector(dir,d);
  const d1=E.clone().sub(S).normalize(), d2=Wp.clone().sub(E).normalize();
  let n=V().crossVectors(d1,d2); if(n.lengthSq()<1e-8) n.copy(perp).cross(d1); n.normalize();
  const qArmW=basisQ(u1,V().set(1,0,0),d1,n.clone().negate());
  const qForeW=basisQ(u2,V().set(1,0,0),d2,n.clone().negate());
  const chestW=arm.parent.getWorldQuaternion(Q());
  const armL=chestW.clone().invert().multiply(qArmW), foreL=qArmW.clone().invert().multiply(qForeW);
  // 手首：鉈の向きから手の骨の向き。前腕の軸まわりのひねりは前腕へ移す（手首だけが不自然にねじれない）
  const qHandW=qMeshW.clone().multiply(st.h2m.clone().invert());
  let handL=qForeW.clone().invert().multiply(qHandW);
  const ax=u2.clone().normalize(), pr=ax.clone().multiplyScalar(ax.x*handL.x+ax.y*handL.y+ax.z*handL.z);
  const tw=Q().set(pr.x,pr.y,pr.z,handL.w).normalize();
  const foreT=foreL.clone().multiply(tw); handL=tw.clone().invert().multiply(handL);
  // 重み：構えの腕（作業姿勢のまま）からの切り替え
  arm.quaternion.slerp(armL,wgt); fore.quaternion.slerp(foreT,wgt); hand.quaternion.slerp(handL,wgt);
  arm.updateMatrixWorld(true);
  st.ik={target:tgt.toArray(),reach:+(to.length?d/(l1+l2):0).toFixed(3)};
}
// ---- 4 頭と首 ----
function headLook(s,t){
  const cfg=B97.cfg, w=s.work, head=w.head;
  const foe=window.__b97target||window.__foe; const hp=head.getWorldPosition(V()).add(V().set(0,.30*pm.root.scale.y,0));
  const tx=foe?foe.x:P.x+st.sf*1.9, tz=foe?foe.z:P.z+st.cf*1.9, ty=(foe?groundH(foe.x,foe.z):st.O.y)+.95;
  const chestQ=w.chest.getWorldQuaternion(Q()); const cf=V().set(0,0,1).applyQuaternion(chestQ);
  const chestYaw=Math.atan2(cf.x,cf.z);
  // ばね（臨界減衰）で遅れて追う：τ=0 から一定の刻みで積分（同じ τ なら同じ結果）
  const aimYaw=t2=>{ return Math.atan2(tx-hp.x,tz-hp.z); };
  if(!st.hs||t<st.hs.t-1e-9){ st.hs={t:0,y:0,v:0,p:0,pv:0}; }
  const H=st.hs, Wn=cfg.headW, dt=1/480;
  const goal=(tt)=>{ const ty_=curveChestYaw(tt); return cfg.headFollow*ty_; }; // 的の方向からのずれ（rad）：胸の回りに少し引かれる
  while(H.t<t-1e-9){ const h=Math.min(dt,t-H.t); const g=goal(H.t); const acc=Wn*Wn*(g-H.y)-2*Wn*H.v; H.v+=acc*h; H.y+=H.v*h;
    const gp=nod(H.t); const accp=Wn*Wn*(gp-H.p)-2*Wn*H.pv; H.pv+=accp*h; H.p+=H.pv*h; H.t+=h; }
  const yaw=aimYaw()+H.y;
  const pitch=B97.cfg.pitchW*Math.atan2(ty-hp.y,Math.hypot(tx-hp.x,tz-hp.z))*-1+H.p; // 下を見る＝＋X（構えの水平な視線から的の方へ半分だけ）
  const roll=-.25*curve(B97.keys.chRol,t)*D2R-.15*curve(B97.keys.pelRol,t)*D2R;
  const want=Q().setFromEuler(new THREE.Euler(pitch,yaw,roll,'YXZ'));
  // 胸に対する回りに限る（首の範囲）
  const loc=chestQ.clone().invert().multiply(want), e=new THREE.Euler().setFromQuaternion(loc,'YXZ');
  e.y=clamp(e.y,-cfg.neck[0]*D2R,cfg.neck[0]*D2R); e.x=clamp(e.x,-cfg.neck[1]*D2R,cfg.neck[1]*D2R);
  const lq=Q().setFromEuler(e);
  const wgt=cfg.head*sm(0,.09,t)*(1-sm(.48,.72,t));
  const base=head.quaternion.clone(); head.quaternion.copy(base).slerp(lq,wgt); head.updateMatrixWorld(true);
  st.head={yawErr:+(H.y/D2R).toFixed(2),nod:+(H.p/D2R).toFixed(2)};
}
// 胸の向き（P の向きに対する、度→rad）：骨盤＋胸のキーから（ばねの目標に使う）
function curveChestYaw(t){ const K=B97.keys; return (curve(K.pelYaw,t)+curve(K.chYaw,t))*D2R; }
// うなずき：踏み込みの着地と接触で頭が少し下がり、振り抜きで戻る（rad、＋＝下）
function nod(t){ return (5*sm(.11,.17,t)*(1-sm(.24,.40,t))-2*sm(.0,.08,t)*(1-sm(.08,.13,t)))*D2R; }
return 0;
})();
