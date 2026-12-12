// QA 専用・隔離した試作（本編には入れない）：PA-R 通常攻撃1段目 E「右手・右足の斜め斬撃」（2026-12-12、Claude）。
// 制作方式 D（tools/par97/body97.js）の4層（支持の計画・部位ごとの曲線・腕と鉈の IK・頭の独立した制御）をそのまま使い、主要ポーズと値を E 専用に新しく作った。
// 体の右手で鉈・体の右足（前足、feet[0]＝コードの legL）で踏み込む。体の右上（頭上）から体の左下へ抜ける大きな斜めの斬撃。
// 主要ポーズ：構え → 沈み（後ろの左足へ体重・腰を落とす）→ 振りかぶり（0.10：鉈を右肩の上へ、胸を反らせ右へ捻る、空いた左手で的を指す）
//   → 踏み込み（0.055〜0.15：右足を高く上げて大きく前へ。左足はつま先で押す）→ 斬撃（0.13〜0.22：鉈が右上→正面→左下へ鋭く）
//   → 決め（0.22〜0.32：深い踏み込みで腰を落とし、上体を前へ倒し、鉈は体の左下・空いた左手は後ろへ。残心）→ 左足の引き付け（0.30〜0.44）→ 構えへ（0.44〜0.62）。
// cfg.amp：骨盤・胸・空いた腕・踏み込みの大きさの倍率（1＝誇張した案、0.6＝自然寄りの案）。時刻は今の1段目の時計（接触 0.167秒）に合わせた（A 案の時間で成り立つかを見るため）。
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
const B97=window.B97={cfg:{T:.80,D:.35,Pv:1.75,head:1,pitchW:.3,headFollow:.30,headW:28,neck:[60,30],eyes:1,ik:1,amp:1,tw:1}};
// ---- 1 支持の計画（O：攻撃を始めた所。x＝体の左・z＝前。足の「つま先」の点） ----
// 体の左足：0.03〜0.135秒で前へ踏み込む（接触の前に着く）。接触から振り抜きで体重を乗せ、0.42〜0.56秒で少しだけ引いて構えの幅へ。
// 体の右足：接触まで支持。0.17〜0.24秒にかかとを上げてつま先で内へ回り（腰の回りについて行く）、0.22〜0.38秒で前へ運んで構えの前足へ。
B97.plan={
  // 体の右足（feet[0]）：踏み込み（離地→着地、前へ D＋lunge）→ 構えの位置へ少し戻る
  R:{lift:[.055,.150],lunge:.17,dx:-.02,h:.11,settle:[.46,.60],sh:.012},
  // 体の左足（feet[1]）：つま先で押す（かかとを上げる）→ 引き付け（構えの位置＋D へ低く運ぶ）
  L:{push:[.07,.15],roll:.45,drag:[.30,.44],dh:.035}
};
B97.keys={
  pelZ:[[0,0],[.05,-.05],[.10,-.025],[.15,.24],[.19,.36],[.24,.41],[.30,.42],[.40,.40],[.55,.36],[.65,.35]],
  pelX:[[0,0],[.05,.04],[.15,-.01],[.22,-.03],[.32,-.03],[.45,-.01],[.60,0]],
  pelY:[[0,0],[.05,-.04],[.10,-.02],[.16,-.10],[.22,-.14],[.30,-.13],[.40,-.08],[.55,-.02],[.65,0]],
  pelYaw:[[0,0],[.04,-6],[.10,-14],[.15,8],[.20,26],[.34,28],[.47,10],[.62,0]],
  pelPit:[[0,0],[.05,2],[.10,0],[.18,10],[.25,14],[.34,13],[.48,5],[.62,0]],
  pelRol:[[0,0],[.08,-4],[.18,6],[.28,6],[.45,2],[.62,0]],
  chYaw:[[0,0],[.04,-8],[.11,-28],[.14,-20],[.17,4],[.21,26],[.34,26],[.46,8],[.60,0]],
  chPit:[[0,0],[.06,-3],[.11,-4],[.15,4],[.20,6],[.26,4],[.34,3],[.46,2],[.60,0]],
  chRol:[[0,0],[.10,-6],[.17,-12],[.25,-16],[.34,-12],[.48,-4],[.60,0]],
  frX:[[0,0],[.10,-55],[.16,-20],[.22,35],[.34,40],[.47,10],[.60,0]],
  frZ:[[0,0],[.10,10],[.22,35],[.32,35],[.48,8],[.60,0]],
  frE:[[0,0],[.10,-10],[.22,-35],[.32,-30],[.50,0]],
  // 鉈を持つ手（体の右）の手首：P からの位置（x 体の左・y 地面から・z 前）。0 と 0.58 は構えの手首
  hand:[[.04,[-.40,1.20,.06]],[.10,[-.52,1.30,-.04]],[.13,[-.48,1.32,.12]],[.15,[-.42,1.26,.34]],[.167,[-.22,1.10,.54]],[.20,[.14,.82,.58]],[.24,[.48,.72,.34]],[.34,[.50,.70,.30]],[.42,[.20,.80,.50]],[.50,[-.16,.92,.50]]],
  // 刃の向き（方位 0＝前・＋体の左、仰角）。斜めの面の中で 右上→前→左下 へ回る
  bladeAz:[[.04,-120],[.10,-150],[.13,-130],[.167,-8],[.20,55],[.24,140],[.34,150],[.42,70],[.50,15]],
  bladeEl:[[.04,55],[.10,70],[.13,65],[.167,5],[.20,-45],[.24,-58],[.34,-60],[.42,-50],[.50,-30]],
  swingN:[.68,.70,.20],    // 斜めの振りの面の法線。刃の縁＝法線×刃の向き（右上→左下へ進む側）
  armW:[[0,0],[.03,1],[.50,1],[.62,0]],
  pole:[[0,[-.70,-.40,-.55]],[.10,[-.90,.20,-.25]],[.167,[-.50,-.60,.20]],[.24,[0,-.80,.50]],[.45,[-.55,-.65,-.40]],[.60,[-.70,-.40,-.55]]]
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
    const A=cfg.amp, dz=(curve(K.pelZ,t)-pz*(1))+(A-1)*(curve(K.pelZ,t)-Pz(t)), dx=A*curve(K.pelX,t), dy=A*curve(K.pelY,t);
    pose[0]+=dx/sc; pose[1]+=dz/sc; pose[2]+=dy/sc;
    pose[3]+=A*curve(K.pelPit,t); pose[4]+=A*curve(K.pelYaw,t); pose[5]+=A*curve(K.pelRol,t);
    pose[6]+=A*curve(K.chPit,t); pose[7]+=A*curve(K.chYaw,t); pose[8]+=A*curve(K.chRol,t);
    pose[16]+=A*curve(K.frX,t); pose[18]+=A*curve(K.frZ,t); pose[19]+=A*curve(K.frE,t);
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
  const pl=B97.plan, D=B97.cfg.D, A=B97.cfg.amp, fw=V().set(st.sf,0,st.cf), lf=V().set(st.cf,0,-st.sf);
  const R=s.feet[0], L=s.feet[1], r0=st.feet0[0], l0=st.feet0[1];
  const ease=u=>u*u*u*(10+u*(-15+6*u));
  const put=(f,a,b,u,h,yaw)=>{ const k=ease(u); f.toe.lerpVectors(a,b,k); f.toe.y=groundH(f.toe.x,f.toe.z)+.016+h*Math.sin(Math.PI*u); f.yaw=yaw; };
  // 体の右足：大きく踏み込み → 構えの位置（P の移動後）へ少し戻る
  const rLand=r0.toe.clone().addScaledVector(fw,D+A*pl.R.lunge).addScaledVector(lf,pl.R.dx), rEnd=r0.toe.clone().addScaledVector(fw,D);
  const u1=clamp((t-pl.R.lift[0])/(pl.R.lift[1]-pl.R.lift[0]),0,1), u2=clamp((t-pl.R.settle[0])/(pl.R.settle[1]-pl.R.settle[0]),0,1);
  // 足を高く上げてから前へ（上げの山を前寄りではなく早めに：膝を引き上げる踏み込み）
  if(u2<=0){ put(R,r0.toe,rLand,u1,0,r0.yaw); R.toe.y+=pl.R.h*(.5+.5*A)*Math.sin(Math.PI*Math.pow(u1,.75)); }
  else put(R,rLand,rEnd,u2,pl.R.sh,r0.yaw);
  R.roll=0;
  // 体の左足：つま先で押す（かかとを上げる）→ 引き付け
  const lEnd=l0.toe.clone().addScaledVector(fw,D);
  const p=clamp((t-pl.L.push[0])/(pl.L.push[1]-pl.L.push[0]),0,1), u3=clamp((t-pl.L.drag[0])/(pl.L.drag[1]-pl.L.drag[0]),0,1);
  put(L,l0.toe,lEnd,u3,pl.L.dh,l0.yaw);
  L.roll=A*pl.L.roll*ease(p)*(1-ease(u3));
}
// ---- 3 腕の IK（鉈を持つ体の右腕＝作業姿勢の armL・foreL・handL） ----
function armIK(s,t){
  const K=B97.keys, w=s.work, arm=w.armL, fore=w.foreL, hand=w.handL;
  const wgt=curve(K.armW,t); if(wgt<=0) return;
  // 手首の目標（P の座標のキー。端は構えの手首）
  const keys=[[0,st.wrist0.toArray()],...K.hand,[.62,st.wrist0.toArray()]];
  const tgt=toW(vcurve(keys,t,V()),t);
  // 刃の向き・刃の縁
  const az=curve(K.bladeAz,t)*D2R, el=curve(K.bladeEl,t)*D2R;
  const dirP=V().set(Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)*Math.cos(el));
  const nP=V().fromArray(K.swingN).normalize();
  const edgeP=V().crossVectors(nP,dirP).normalize();
  const qSwingP=basisQ(st.axL,st.edgeL,dirP,edgeP);
  // 鉈の向き：構え（P の座標で一定）から振りの向きへ（キーの区間の外は構えへ戻る）
  const inSwing=sm(.03,.06,t)*(1-sm(.48,.62,t));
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
function nod(t){ return (3*sm(.13,.20,t)*(1-sm(.34,.50,t))-4*sm(.0,.08,t)*(1-sm(.10,.15,t)))*D2R; } // 振りかぶりで少し顎を上げ、斬撃で引き、決めで的を見下ろす
return 0;
})();
