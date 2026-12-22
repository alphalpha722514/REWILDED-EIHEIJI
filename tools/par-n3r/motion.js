// 第116回の一案。旧判定座標や A/B のキーを参照せず、関節から鉈を前向きに計算する。
window.__n3rMotion = (() => {
  const V = (...a) => new THREE.Vector3(...a);
  const Q = () => new THREE.Quaternion();
  const world = o => o.getWorldPosition(V());
  const worldQ = o => o.getWorldQuaternion(Q());
  const turn = a => Q().setFromAxisAngle(V(0,1,0),a);
  const sm = (t,a,b) => THREE.MathUtils.smoothstep(t,a,b);
  const trs = o => ({p:o.position.clone(),q:o.quaternion.clone(),s:o.scale.clone()});
  const set = (o,v) => { o.position.copy(v.p);o.quaternion.copy(v.q);o.scale.copy(v.s); };
  const bones = () => pm.skin.skeleton.bones;
  const right = () => pm.armL.userData.hand;
  const foot = i => pm.legs[i].userData.shin.children[0];
  const toe = i => foot(i).localToWorld(V(0,-.075,.14));
  const rad = Math.PI/180;
  const euler = angles => Q().setFromEuler(new THREE.Euler(...angles.map(x=>x*rad),'YXZ'));
  const ground = (x,z) => groundH(x,z);
  // 右腕上腕・前腕の局所 Euler、右手首、左上腕・肘・手首。肘は体の前で曲げる。
  const keys = [
    {t:.10, body:[11,-23,-4], chest:[4,-26,-6], head:[-10,38,7],
      right:[15,10,-25], elbow:[-36,0,10], wrist:[8,-6,-5], left:[-23,0,28], free:[-77,0,-10], palm:[12,0,8], hip:[-.025,-.13,-.10]},
    {t:.145, body:[11,-6,-4], chest:[1,-8,-6], head:[-8,14,7],
      right:[-42,-40,-26], elbow:[-34,0,4], wrist:[3,-4,-5], left:[-15,0,29], free:[-69,0,-10], palm:[12,0,8], hip:[-.02,-.12,-.065]},
    {t:.192, body:[7,14,-2], chest:[-7,20,-3], head:[-3,-32,4],
      right:[-65,1,-16], elbow:[-33,0,2], wrist:[-6,2,0], left:[4,0,28], free:[-63,0,-10], palm:[9,0,7], hip:[.005,-.09,-.09]},
    {t:.256, body:[2,25,2], chest:[-8,27,0], head:[0,-46,-3],
      right:[-78,7,-19], elbow:[-52,0,2], wrist:[-8,5,3], left:[9,0,25], free:[-66,0,-10], palm:[9,0,7], hip:[.025,-.065,-.11]},
    {t:.365, body:[4,24,0], chest:[0,-13,1], head:[-5,-10,-1],
      right:[-54,0,-26], elbow:[-54,0,5], wrist:[-5,1,5], left:[-12,0,28], free:[-76,0,-10], palm:[10,0,8], hip:[.01,-.10,-.12]},
    {t:.46, body:[5,25,0], chest:[5,-19,2], head:[-9,-6,-2],
      right:[-56,-13,-35], elbow:[-42,0,4], wrist:[0,0,0], left:[-26,0,33], free:[-80,0,-12], palm:[10,0,8], hip:[0,-.11,-.12]}
  ];
  function endpoints(){
    // GLB 原形の y=-.42 より先は鋼板。柄と口金を除き、同じ刃先を使う。
    weaponMesh.updateWorldMatrix(true,true);
    const inverse=weaponMesh.matrixWorld.clone().invert();
    let base,tip;
    weaponMesh.traverse(o=>{
      if(!o.isMesh||!o.visible||o.userData.isOutline||!o.geometry?.attributes.position)return;
      const matrix=inverse.clone().multiply(o.matrixWorld), p=o.geometry.attributes.position;
      for(let i=0;i<p.count;i++){
        if(p.getY(i)>-.42)continue;
        const v=V().fromBufferAttribute(p,i).applyMatrix4(matrix);
        if(!base||v.y>base.y+1e-11)base=v;
        if(!tip||v.y<tip.y-1e-11)tip=v;
      }
    });
    if(!base||!tip)throw Error('鉈 GLB の刃元と刃先を認識できません');
    return [base,tip];
  }
  function snapshot(){
    return {hero:trs(pm.g),root:trs(pm.root),bones:bones().map(trs),hip:trs(HOL.hip),
      pivot:trs(weaponPivot),mesh:trs(weaponMesh),pp:weaponPivot.parent,mp:weaponMesh.parent};
  }
  function restore(p){
    set(pm.g,p.hero);set(pm.root,p.root);
    bones().forEach((o,i)=>set(o,p.bones[i]));
    set(HOL.hip,p.hip);
    if(weaponPivot.parent!==p.pp)p.pp.add(weaponPivot);
    if(weaponMesh.parent!==p.mp)p.mp.add(weaponMesh);
    set(weaponPivot,p.pivot);set(weaponMesh,p.mesh);
    pm.g.updateMatrixWorld(true);
    weaponMesh.updateWorldMatrix(true,true);
  }
  function entry(a){
    if(weaponMesh.parent!==weaponPivot||weaponPivot.parent!==right())throw Error('入口で右手の保持を確認できません');
    const src=snapshot();
    return {src,endpoints:endpoints(),start:V(P.x,ground(P.x,P.z),P.z),facing:a.aimAngle??P.facing,
      feet:pm.legs.map((_,i)=>{
        const p=toe(i),axis=V(0,0,1).applyQuaternion(worldQ(foot(i)));
        return {p,yaw:Math.atan2(axis.x,axis.z),clearance:p.y-ground(p.x,p.z)};
      })};
  }
  const loc = (p,o) => p.clone().applyMatrix4(o.matrixWorld.clone().invert());
  function apply(e,t,state){
    restore(e.src);
    if(t<=0)return null;
    const {x,y,z,facing}=state;
    const fade=sm(t,0,.10);
    const f=e.src.hero.q.clone().slerp(turn(facing),fade);
    pm.g.position.set(x,y,z); pm.g.quaternion.copy(f);
    const j=keys.findIndex((k,i)=>i>0&&t<=k.t);
    const a=j<0?keys.at(-1):keys[j-1], b=j<0?a:keys[j];
    const u=a===b?0:sm(t,a.t,b.t);
    const rot=(o,key)=>o.quaternion.slerp(euler(a[key]).slerp(euler(b[key]),u),fade);
    const pos=V(...a.hip).lerp(V(...b.hip),u);
    // 入口の骨盤の世界位置を使用。以後は接地点の間に残し、ゲームの衝突円を変更しない。
    const offset=e.src.bones[0].p.clone().add(e.src.root.p);
    const initial=e.src.hero.p.clone().add(offset.multiplyScalar(pm.root.scale.y).applyQuaternion(e.src.hero.q));
    pm.root.position.lerp(V(),fade);
    const hipGoal=V(x,y,z).add(pos.applyQuaternion(turn(facing)));
    const desired=initial.lerp(hipGoal,fade);
    pm.g.updateMatrixWorld(true);
    pm.body.position.copy(loc(desired,pm.root));
    rot(pm.body,'body');rot(pm.chest,'chest');rot(pm.head,'head');
    rot(pm.armL,'right');rot(pm.armR,'left');
    rot(pm.armL.userData.fore,'elbow');rot(pm.armR.userData.fore,'free');
    rot(right(),'wrist');rot(pm.armR.userData.hand,'palm');
    const moved=V(x,0,z).sub(V(e.start.x,0,e.start.z));
    const forward=V(0,0,1).applyQuaternion(turn(facing));
    const planned=forward.clone().multiplyScalar(.60);
    // 右→左へ荷重を移す。踏み込み側の接地位置は入口で固定し、後ろ足を実移動まで運ぶ。
    const plan=[{begin:.19,end:.35,delta:moved,height:.075},{begin:.018,end:.155,delta:planned,height:.085}];
    const before=pm.legs.map((leg,i)=>[leg,leg.userData.shin,foot(i)].map(o=>o.quaternion.clone()));
    const target=plan.map(({begin,end,delta,height},i)=>{
      const k=sm(t,begin,end), p=e.feet[i].p.clone().addScaledVector(delta,k);
      p.y=ground(p.x,p.z)+THREE.MathUtils.lerp(e.feet[i].clearance,.016,fade)+height*Math.sin(Math.PI*k);
      return {p,k};
    });
    pm.body.updateWorldMatrix(true,true);
    for(let i=0;i<2;i++){
      const leg=pm.legs[i], {p,k}=target[i];
      const yaw=e.feet[i].yaw+Math.atan2(Math.sin(facing-e.feet[i].yaw),Math.cos(facing-e.feet[i].yaw))*k;
      nataLegIK(leg,p,yaw,0,i?1:-1,true);
      [leg,leg.userData.shin,foot(i)].forEach((o,j)=>o.quaternion.slerp(before[i][j],1-fade));
    }
    pm.g.updateMatrixWorld(true);
    return target.map(({p,k},i)=>({p:p.toArray(),phase:k,residualM:toe(i).distanceTo(p)}));
  }
  const state = () => ({x:P.x,y:ground(P.x,P.z),z:P.z,facing:P.facing});
  const visible = points => { weaponMesh.updateWorldMatrix(true,false);return points.map(p=>weaponMesh.localToWorld(p.clone())); };
  function predict(e,t,s,verify=false){
    const save=snapshot();
    try{
      apply(e,t,s);
      return {grip:world(weaponMesh),blade:visible(e.endpoints),display:verify?measure():null};
    }finally{restore(save);}
  }
  // 描画側の実メッシュの頂点は別走査で採取する。
  const measure = () => visible(endpoints()).map(v=>v.toArray());
  return {snapshot,restore,entry,apply,state,visible,measure,predict,endpoints,world,worldQ,foot,toe};
})();
