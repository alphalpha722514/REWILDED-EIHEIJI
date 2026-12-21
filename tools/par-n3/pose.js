// 撮影と数値診断の間だけ表示階層にキーを当てる。攻撃オブジェクトに書き込まない。
window.__n3Pose = (() => {
  const rad = Math.PI/180;
  const V = (...xyz) => new THREE.Vector3(...xyz);
  const Q = () => new THREE.Quaternion();
  const wp = object => object.getWorldPosition(V());
  const wq = object => object.getWorldQuaternion(Q());
  const up = V(0,1,0);
  const skinBones = () => pm.skin.skeleton.bones;
  const state = o => [o, o.parent, o.position.clone(), o.quaternion.clone(), o.scale.clone()];
  function restore([o, parent, p, q, s]) {
    if(o.parent!==parent) parent.add(o);
    o.position.copy(p);o.quaternion.copy(q);o.scale.copy(s);
  }
  function load(o,t) {
    o.position.fromArray(t.p);o.quaternion.fromArray(t.q);o.scale.fromArray(t.s);
  }
  function fromDegrees(degrees) {
    return Q().setFromEuler(new THREE.Euler(...degrees.map(x=>x*rad),'YXZ'));
  }
  function setWQ(o,q) { o.quaternion.copy(wq(o.parent).invert().multiply(q)); }
  function armSolve(arm,target,pole) {
    const fore=arm.userData.fore, hand=arm.userData.hand;
    const start=wp(arm), sc=arm.getWorldScale(V()).x;
    const l1=fore.position.length()*sc, l2=hand.position.length()*sc;
    const line=target.clone().sub(start);
    const d=THREE.MathUtils.clamp(line.length(),Math.abs(l1-l2)+.005,l1+l2-.02);
    line.normalize();
    const a=(l1*l1-l2*l2+d*d)/(2*d);
    const b=Math.sqrt(Math.max(0,l1*l1-a*a));
    const normal=pole.clone().addScaledVector(line,-line.dot(pole));
    if(normal.lengthSq()<1e-7) throw Error('肩と手首の線に肘の向きが重なりました');
    const u=line.clone().multiplyScalar(a).addScaledVector(normal.normalize(),b).normalize();
    const v=line.clone().multiplyScalar(d).addScaledVector(u,-l1).normalize();
    const hinge=V().crossVectors(v,u).normalize();
    setWQ(arm,p97BasisQ(fore.position,V(1,0,0),u,hinge));
    setWQ(fore,p97BasisQ(hand.position,V(1,0,0),v,hinge));
    return hand;
  }
  function withPose(key,entry,capture) {
    if(!key||key.anchor==='guard') return capture();
    if(!entry) throw Error('接続直前の D の姿勢がありません');
    const saved=[pm.g,pm.root,...skinBones(),weaponPivot,weaponMesh,HOL.hip].map(state);
    const savedOffset=HOL.hip.userData.p2HolZ;
    try {
      const origin=V(P.x,groundH(P.x,P.z),P.z);
      const yaw=Q().setFromAxisAngle(up,P.facing);
      pm.armL.userData.hand.add(weaponPivot);
      weaponPivot.add(weaponMesh);
      weaponMesh.position.set(0,0,0);weaponMesh.quaternion.identity();
      weaponMesh.scale.setScalar(f47WeaponScale(P.weapon));
      load(HOL.hip,entry.hip);
      load(weaponPivot,entry.weaponPivot);
      // 結合直前の D の世界姿勢を保つ。P0 の足の位置は本体の移動更新1回分を含めて復元する。
      if(key.anchor==='entry'){
        pm.g.position.fromArray(entry.hero);
        load(pm.root,entry.root);
        for(const b of skinBones()) load(b,entry.bones[b.name]);
        HOL.hip.userData.p2HolZ=entry.hipOffset;
        return capture();
      }
      pm.root.position.set(0,0,0);
      pm.body.position.fromArray(key.bodyM).divideScalar(pm.root.scale.y);
      pm.body.quaternion.copy(fromDegrees(key.pelvisDeg));
      pm.body.scale.set(1,1,1);
      pm.chest.quaternion.copy(fromDegrees(key.chestDeg));
      setWQ(pm.head,yaw.clone().multiply(fromDegrees(key.headDeg)));
      const bodyPoint = coords=>V(...coords).applyQuaternion(yaw).add(origin);
      const localDir = coords=>V(...coords).applyQuaternion(yaw);
      const left=armSolve(pm.armR,bodyPoint(key.left.wrist),localDir(key.left.pole));
      left.quaternion.copy(fromDegrees(key.left.handDeg));
      const right=armSolve(pm.armL,bodyPoint(key.right.wrist),localDir(key.right.pole));
      const [az,el,roll]=key.right.blade.map(x=>x*rad);
      const dir=localDir([Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)*Math.cos(el)]);
      // 刃の +z を横断する向きに置く。刃先の +Y 成分は別途仰角で決める。
      const edge=V().crossVectors(dir,up).normalize().applyAxisAngle(dir,roll);
      const wBlade=p97BasisQ(V(0,-1,0),V(0,0,1),dir,edge);
      const wHand=wBlade.multiply(weaponPivot.quaternion.clone().invert());
      // 同じ刃の向きを保ったまま、前腕の長軸まわりの成分を前腕へ配分する。
      const fore=right.parent;
      const handLocal=wq(fore).invert().multiply(wHand);
      const axis=right.position.clone().normalize();
      const twist=axis.multiplyScalar(axis.x*handLocal.x+axis.y*handLocal.y+axis.z*handLocal.z);
      fore.quaternion.multiply(Q().set(twist.x,twist.y,twist.z,handLocal.w).normalize());
      setWQ(right,wHand);
      for(const [leg,side] of [[pm.legs[0],'right'],[pm.legs[1],'left']]){
        const p=key[side+'Foot'];
        const toe=localDir([p.toe[0],0,p.toe[2]]).add(V(...entry.start));
        toe.y=groundH(toe.x,toe.z)+p.toe[1];
        nataLegIK(leg,toe,P.facing+p.yaw*rad,p.pitch*rad,side==='right'?-1:1,true);
      }
      HOL.hip.position.z+=(entry.hipOffset-key.sheathOffsetM)/pm.root.scale.z;
      HOL.hip.userData.p2HolZ=key.sheathOffsetM;
      return capture();
    } finally {
      for(const s of saved) restore(s);
      if(savedOffset===undefined) delete HOL.hip.userData.p2HolZ;
      else HOL.hip.userData.p2HolZ=savedOffset;
      pm.g.updateMatrixWorld(true);
      weaponRig.updateMatrixWorld(true);
    }
  }
  // 診断用のキー間補間。候補をゲームに組み込んだ時の動作とは区別する。
  function between(a,b,u,read){
    const saved=[pm.g,pm.root,...skinBones(),weaponPivot,weaponMesh,HOL.hip].map(state);
    const savedOffset=HOL.hip.userData.p2HolZ;
    function mix(o,x,y){
      o.position.fromArray(x.p).lerp(V(...y.p),u);
      o.quaternion.fromArray(x.q).slerp(Q().fromArray(y.q),u);
      o.scale.fromArray(x.s).lerp(V(...y.s),u);
    }
    try{
      pm.g.position.fromArray(a.hero).lerp(V(...b.hero),u);
      mix(pm.root,a.root,b.root);
      for(const bone of skinBones())mix(bone,a.bones[bone.name],b.bones[bone.name]);
      mix(HOL.hip,a.hip,b.hip);
      HOL.hip.userData.p2HolZ=THREE.MathUtils.lerp(a.hipOffset,b.hipOffset,u);
      pm.armL.userData.hand.add(weaponPivot);
      mix(weaponPivot,a.weaponPivot,b.weaponPivot);
      weaponPivot.add(weaponMesh);
      weaponMesh.position.set(0,0,0);
      weaponMesh.quaternion.identity();
      weaponMesh.scale.setScalar(f47WeaponScale(P.weapon));
      return read();
    }finally{
      for(const s of saved) restore(s);
      if(savedOffset===undefined) delete HOL.hip.userData.p2HolZ;
      else HOL.hip.userData.p2HolZ=savedOffset;
      pm.g.updateMatrixWorld(true);
      weaponRig.updateMatrixWorld(true);
    }
  }
  return {withPose,between};
})();
