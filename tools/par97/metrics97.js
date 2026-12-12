// QA 専用（本編には入れない）：第97回準備の全身の時系列の記録（2026-12-11、PA-R 全身動作の再建試験）。
// window.__m97() が1コマの値を返す。座標は「主人公の向き」の局所（x＝体の左、z＝前、y＝上。原点は攻撃を始めた時の P の真下の地面＝window.__m97o）。
// 重心は近似（デフォルメの体の目安の重さの配分＋鉈。人の体の正確な重心ではない）。
(()=>{
  const v=new THREE.Vector3(), q=new THREE.Quaternion(), q2=new THREE.Quaternion(), e=new THREE.Euler();
  const R3=x=>+x.toFixed(4);
  window.__m97o=null;
  window.__m97origin=function(){ window.__m97o={x:P.x,y:groundH(P.x,P.z),z:P.z,f:P.facing}; return 0; };
  const loc=(w)=>{ const o=window.__m97o||{x:P.x,y:groundH(P.x,P.z),z:P.z,f:P.facing}; const sf=Math.sin(o.f), cf=Math.cos(o.f); const dx=w.x-o.x, dz=w.z-o.z; return [R3(dx*cf-dz*sf), R3(w.y-o.y), R3(dx*sf+dz*cf)]; };
  const wp=o=>{ o.getWorldPosition(v); return v.clone(); };
  window.__m97=function(){
    const o=window.__m97o||{x:P.x,y:groundH(P.x,P.z),z:P.z,f:P.facing};
    const L=pm.legs[0], R=pm.legs[1];
    const footL=L.getObjectByName('footL'), footR=R.getObjectByName('footR');
    const J={body:wp(pm.body),chest:wp(pm.chest),head:wp(pm.head),armL:wp(pm.armL),armR:wp(pm.armR),foreL:wp(pm.armL.userData.fore),foreR:wp(pm.armR.userData.fore),
      handL:wp(pm.armL.userData.hand),handR:wp(pm.armR.userData.hand),legL:wp(L),legR:wp(R),shinL:wp(L.userData.shin),shinR:wp(R.userData.shin),ankL:wp(footL),ankR:wp(footR)};
    const mid=(a,b)=>a.clone().add(b).multiplyScalar(.5);
    // 頭の中心（首の付け根の骨から頭の中ほど）
    const headC=new THREE.Vector3(0,.30,0); pm.head.localToWorld(headC);
    const Wt=[[mid(J.body,J.chest),0.20],[mid(J.chest,J.head),0.22],[headC,0.12],[mid(J.armL,J.foreL),0.025],[mid(J.armR,J.foreR),0.025],[mid(J.foreL,J.handL),0.02],[mid(J.foreR,J.handR),0.02],
      [mid(J.legL,J.shinL),0.09],[mid(J.legR,J.shinR),0.09],[mid(J.shinL,J.ankL),0.05],[mid(J.shinR,J.ankR),0.05],[J.ankL,0.02],[J.ankR,0.02]];
    let bl=null; { const m=weaponMesh; if(m&&m.visible){ m.updateMatrixWorld(true); const inv=new THREE.Matrix4().copy(m.matrixWorld).invert(), w=new THREE.Vector3(), l=new THREE.Vector3(); let tip=null,tipY=1e9,root=null,rootY=-1e9;
      m.traverse(ob=>{ if(!ob.isMesh||!ob.visible) return; const A=ob.geometry.attributes.position; const st=Math.max(1,Math.floor(A.count/1500)); for(let i=0;i<A.count;i+=st){ w.fromBufferAttribute(A,i).applyMatrix4(ob.matrixWorld); l.copy(w).applyMatrix4(inv); if(l.y<-0.25){ if(l.y<tipY){tipY=l.y;tip=w.clone();} if(l.y>rootY){rootY=l.y;root=w.clone();} } } });
      if(tip&&root){ bl={root,tip}; Wt.push([mid(root,tip),0.02]); } } }
    let sw=0; const c=new THREE.Vector3(); for(const [p,w] of Wt){ sw+=w; c.addScaledVector(p,w); } c.multiplyScalar(1/sw);
    const out={com:loc(c)};
    for(const k of ['body','chest','head','armL','armR','foreL','foreR','handL','handR','legL','legR','shinL','shinR','ankL','ankR']) out[k]=loc(J[k]);
    out.headC=loc(headC); out.pelvis=loc(mid(J.legL,J.legR)); out.shL=loc(J.armL); out.shR=loc(J.armR);
    if(bl){ out.bladeRoot=loc(bl.root); out.bladeTip=loc(bl.tip); }
    // かかと・つま先と地面（足首の骨の局所点。pose-capture.py と同じ）
    for(const [k,f] of [['L',footL],['R',footR]]){ const h=new THREE.Vector3(0,-.075,-.06), t=new THREE.Vector3(0,-.075,.14); f.localToWorld(h); f.localToWorld(t);
      out['heel'+k]=[...loc(h),R3(h.y-groundH(h.x,h.z))]; out['toe'+k]=[...loc(t),R3(t.y-groundH(t.x,t.z))]; }
    // 向き（主人公の向きに対する角度、度）：骨盤・胸・頭の yaw、頭の胸に対する相対（YXZ）、頭の正面と的（敵）の方向の差
    const yawOf=(obj)=>{ obj.getWorldQuaternion(q); const f=new THREE.Vector3(0,0,1).applyQuaternion(q); return R3(angDiff(o.f,Math.atan2(f.x,f.z))*180/Math.PI); };
    out.yawBody=yawOf(pm.body); out.yawChest=yawOf(pm.chest); out.yawHead=yawOf(pm.head);
    pm.chest.getWorldQuaternion(q2); pm.head.getWorldQuaternion(q); q2.invert().multiply(q); e.setFromQuaternion(q2,'YXZ'); out.headRel=[R3(e.x*180/Math.PI),R3(e.y*180/Math.PI),R3(e.z*180/Math.PI)];
    pm.body.getWorldQuaternion(q2); pm.chest.getWorldQuaternion(q); q2.invert().multiply(q); e.setFromQuaternion(q2,'YXZ'); out.chestRel=[R3(e.x*180/Math.PI),R3(e.y*180/Math.PI),R3(e.z*180/Math.PI)];
    pm.head.getWorldQuaternion(q); e.setFromQuaternion(q,'YXZ'); out.headWorld=[R3(e.x*180/Math.PI),R3(angDiff(o.f,e.y)*180/Math.PI),R3(e.z*180/Math.PI)];
    const foe=window.__b97target||window.__foe; if(foe){ const fy=groundH(foe.x,foe.z)+.75; const dir=new THREE.Vector3(foe.x-headC.x,fy-headC.y,foe.z-headC.z); const hf=new THREE.Vector3(0,0,1).applyQuaternion(q);
      out.gazeErr=R3(Math.acos(clamp(dir.normalize().dot(hf),-1,1))*180/Math.PI); out.gazeYaw=R3(angDiff(Math.atan2(dir.x,dir.z),Math.atan2(hf.x,hf.z))*180/Math.PI); out.gazePitch=R3((Math.asin(clamp(hf.y,-1,1))-Math.asin(clamp(dir.y,-1,1)))*180/Math.PI); out.foe=loc(new THREE.Vector3(foe.x,0,foe.z)); }
    out.P=loc(new THREE.Vector3(P.x,o.y,P.z)); out.facing=R3(angDiff(o.f,P.facing)*180/Math.PI);
    if(P.atk){ out.atk={id:P.atk.id,t:R3(P.atk.t*P.atk.sp)}; const s=swingPts(P.atk,P.atk.t); out.hitRoot=loc(s[1]); out.hitTip=loc(s[2]); }
    out.hitstop=R3(S.hitstop||0);
    // 2026-12-12（E+ の監査）：流線（SLASH）の表示・不透明度・点の数・いちばん新しい点、刃先の画面上の位置（0〜1）
    try{ if(typeof SLF!=='undefined'){ const tip=new THREE.Vector3(),bs=new THREE.Vector3(); if(typeof parN1Trail==='function'&&weaponMesh) parN1Trail(bs,tip); const n=SLF.smp[SLF.smp.length-1]; let cover=0;
      if(SLF.mesh&&SLF.mesh.visible){ const hd=slashF2Head(), A=SLF.geo.attributes.rgba.array, Pp=SLF.geo.attributes.position.array, v=new THREE.Vector3(); let tot=0,inn=0; for(let i=0;i<SLF.N*2;i++){ const a=A[i*4+3]; if(a<.02) continue; v.set(Pp[i*3],Pp[i*3+1],Pp[i*3+2]).project(camera); tot+=a; if(Math.hypot(v.x-hd.x,v.y-hd.y)<hd.r) inn+=a; } cover=tot?inn/tot:0; }
      out.slf={vis:!!(SLF.mesh&&SLF.mesh.visible),a:R3(SLF.a),cut:R3(SLF.cut),n:SLF.smp.length,hit:SLF.hit,acc:R3(SLF.accT),lag:n?R3(n.t.distanceTo(tip)):null,headCover:R3(cover),accVis:!!(SLF.acc&&SLF.acc.g.visible),accScr:SLF.acc&&SLF.acc.p?(v=>[R3(v.x),R3(v.y)])(SLF.acc.p.clone().project(camera)):null,accOp:SLF.acc?R3(SLF.acc.a.material.opacity):null,accSc:SLF.acc?R3(SLF.acc.g.scale.x):null,head:SLF.mesh?(h=>[R3(h.x),R3(h.y),R3(h.r)])(slashF2Head()):null,rows:SLF.mesh&&SLF.mesh.visible?Array.from({length:10},(_,k)=>{ const i=Math.round(k*(SLF.N-1)/9), P_=SLF.geo.attributes.position.array, A_=SLF.geo.attributes.rgba.array, v=new THREE.Vector3(P_[i*6+3],P_[i*6+4],P_[i*6+5]); const q=v.clone().project(camera); return [R3(q.x),R3(q.y),R3(A_[i*8+7]),Number.isFinite(v.x)]; }):null,tipScr:(q=>[R3(q.x),R3(q.y)])(tip.clone().project(camera))}; } }catch(e){ out.slfErr=String(e); }
    try{ if(typeof SLASH!=='undefined'&&SLASH.mesh){ const h=SLASH.pts[(SLASH.head-1+SLASH.n)%SLASH.n]; out.slash={vis:SLASH.mesh.visible,op:R3(SLASH.mat.opacity),cnt:SLASH.cnt,newest:h?loc(h.t):null,oldest:SLASH.cnt?loc(SLASH.pts[(SLASH.head-SLASH.cnt+SLASH.n*2)%SLASH.n].t):null}; } }catch(e){}
    if(bl){ const c=window.__camObj||camera; const v2=bl.tip.clone().project(c); out.tipScreen=[R3((v2.x+1)/2),R3((1-v2.y)/2)]; }
    return out;
  };
  return 0;
})();
