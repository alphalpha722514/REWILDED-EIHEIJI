// Node と Chromium で同じ姿勢の取得、絶対値の適用、測定を使う。
window.__ar1 = (() => {
  const names = ['body','chest','head','armL','foreL','handL','armR','foreR','handR',
    'legL','shinL','footL','legR','shinR','footR'];
  const bones = pm.skin.skeleton.bones;
  if (bones.map(b=>b.name).join() !== names.join()) throw Error('15骨の順序が変わりました');
  const V = (...x) => new THREE.Vector3(...x);
  const Q = () => new THREE.Quaternion();
  const trs = o => ({p:o.position.toArray(), q:o.quaternion.toArray(), s:o.scale.toArray()});
  const put = (o,v) => {o.position.fromArray(v.p);o.quaternion.fromArray(v.q);o.scale.fromArray(v.s);};
  const wpos = o => o.getWorldPosition(V()).toArray();
  const right = pm.armL.userData.hand;
  const feet = [bones[11],bones[14]];
  const gearMesh = root => {
    let first;
    root.traverse(o=>{if (!first && o.isMesh && o.visible && !o.userData.isOutline) first=o;});
    if (!first) throw Error('表示装備の GLB がありません');
    return first;
  };
  const shoeIndices = pm.parts.filter(p=>p.name==='shoes').map(p=>[...new Set(p.tl)]);
  if (shoeIndices.length!==2) throw Error('靴の左右を識別できません');
  const coarse = window.__meshCheck, gridInfo = window.__meshCheckInfo;
  const endPoints = __n3rMotion.endpoints();
  const bind = bones.map(trs);
  function parents() {
    return {pivot:weaponPivot.parent===right?'right':weaponPivot.parent===pm.armR.userData.hand?'left':'other',
      mesh:weaponMesh.parent===weaponPivot?'pivot':weaponMesh.parent===weaponRig?'rig':'other',
      sheath:HOL.hip.parent===pm.body&&HOL.sheath.parent===HOL.hip};
  }
  function snap(origin=[0,0,0]) {
    const hero = trs(pm.g);
    hero.p=hero.p.map((x,i)=>x-origin[i]);
    return {hero,root:trs(pm.root),bones:bones.map(trs),hip:trs(HOL.hip),pivot:trs(weaponPivot),
      mesh:trs(weaponMesh),rig:trs(weaponRig),parents:parents()};
  }
  function apply(s, origin=[0,0,0]) {
    const pivotParent = s.parents.pivot==='right'?right:pm.armR.userData.hand;
    const meshParent = s.parents.mesh==='pivot'?weaponPivot:weaponRig;
    if (!s.parents.sheath||s.parents.pivot==='other'||s.parents.mesh==='other') throw Error('装備の親が不明です');
    if (weaponPivot.parent!==pivotParent) pivotParent.add(weaponPivot);
    if (weaponMesh.parent!==meshParent) meshParent.add(weaponMesh);
    put(pm.g,{...s.hero,p:s.hero.p.map((x,i)=>x+origin[i])});
    put(pm.root,s.root);
    bones.forEach((o,i)=>put(o,s.bones[i]));
    put(HOL.hip,s.hip);put(weaponPivot,s.pivot);put(weaponMesh,s.mesh);put(weaponRig,s.rig);
    pm.g.updateMatrixWorld(true);weaponRig.updateMatrixWorld(true);
  }
  function addDiagnosticOffsets() {
    const g=1, breath=1;
    pm.chest.position.y+=(.004+.006*g)*breath;
    pm.armL.position.y-=.022*g;
    pm.armR.position.y-=.035*g;
    return [pm.chest,pm.armL,pm.armR].map(o=>o.position.y);
  }
  function skinPoint(i) {
    return pm.skin.boneTransform(i,V()).applyMatrix4(pm.skin.matrixWorld);
  }
  function footYaw(f) {
    const d=V(0,0,1).applyQuaternion(f.getWorldQuaternion(Q()));
    return Math.atan2(d.x,d.z);
  }
  function feetInfo(originY=0) {
    return feet.map((f,i)=>{
      const heel=f.localToWorld(V(0,-.087,-.07)), toe=f.localToWorld(V(0,-.087,.17));
      let sole;
      for (const j of shoeIndices[i]) {
        const p=skinPoint(j);
        if (!sole||p.y<sole.y) sole=p;
      }
      return {heel:heel.toArray(),toe:toe.toArray(),sole:sole.toArray(),h:sole.y-originY,
        target:f.localToWorld(V(0,-.075,.14)).toArray(),yaw:footYaw(f)};
    });
  }
  function observation(origin=[0,0,0], precise=false) {
    const w=gearMesh(weaponMesh), sh=gearMesh(HOL.sheath), p=parents();
    if (!(weaponMesh.visible&&w.visible&&HOL.hip.visible&&HOL.sheath.visible&&sh.visible)) throw Error('装備が非表示です');
    const blade=endPoints.map(v=>weaponMesh.localToWorld(v.clone()).toArray());
    const dir=V(...blade[1]).sub(V(...blade[0])).normalize().toArray();
    const mesh=coarse(), depths=Object.fromEntries(Object.entries(mesh).filter(([,v])=>typeof v==='object'));
    const max=Math.max(...Object.values(depths).map(v=>v.d));
    const view=V(0,0,1).applyQuaternion(pm.head.getWorldQuaternion(Q()));
    return {mesh,max,parts:Object.keys(depths).filter(k=>max>0&&depths[k].d===max),
      feet:feetInfo(origin[1]), blade,dir,gaze:view.toArray(), world:bones.map(o=>({p:wpos(o),q:o.getWorldQuaternion(Q()).toArray()})),
      gear:{parents:p,bladeMount:wpos(weaponMesh),sheathMount:wpos(HOL.sheath),
        bladeMatrix:w.matrixWorld.toArray(),sheathMatrix:sh.matrixWorld.toArray(),
        handDistance:right.getWorldPosition(V()).distanceTo(weaponMesh.getWorldPosition(V()))},
      fine:precise?window.__ar1.fine():undefined};
  }
  function project(s, targets) {
    apply(s);
    let error=0;
    feet.forEach((f,i)=>{
      const {p,yaw,roll=0}=targets[i];
      nataLegIK(pm.legs[i],V(...p),yaw,roll,i?1:-1,true);
      f.updateWorldMatrix(true,false);
      error=Math.max(error,f.localToWorld(V(0,-.075,.14)).distanceTo(V(...p)));
    });
    return {pose:snap(),error};
  }
  function calibrationSignature() {
    pm.g.updateMatrixWorld(true);weaponRig.updateMatrixWorld(true);
    const g=pm.skin.geometry, samples=[],weightResiduals=[];
    const weights=g.attributes.skinWeight;
    for(let i=0;i<g.attributes.position.count;i+=97){
      samples.push(skinPoint(i).toArray());
      weightResiduals.push(weights.getX(i)+weights.getY(i)+weights.getZ(i)+weights.getW(i)-1);
    }
    return {bones:snap().bones,samples,weightResiduals,geometry:[g.attributes.position.count,g.index.count,g.drawRange.count],
      gear:[gearMesh(weaponMesh).geometry.attributes.position.count,gearMesh(HOL.sheath).geometry.attributes.position.count],
      grid:gridInfo()};
  }
  function acquire(pressAt) {
    const step=()=>{f11Sim(1/60);updateCamera(1/60);};
    const clock=a=>a&&({id:a.id,t:a.t,sp:a.sp,dur:a.dur,a0:a.a0,a1:a.a1,chain:a.chainT});
    for(let i=0;i<60;i++)step();
    const guard=snap(), guardInfo=observation(), guardCam=__n3Measure.polygons().camera;
    const guardTargets=feet.map(f=>({p:f.localToWorld(V(0,-.075,.14)).toArray(),
      yaw:footYaw(f)}));
    tryAttack('light',0);
    let entry, entrySource, contact, source, targetPose, pressed, queuedN2=false, recovery;
    const all=[], n3=[];
    const originalStart=startAttack;
    startAttack=(...args)=>{
      const a=P.atk, result=originalStart(...args);
      if(result&&P.atk.id==='N3'&&!source){
        contact=clock(a);source=P.atk;
        // この時刻の親子・装備・関節は直前に描画した D を使う。
        targetPose=__n3rMotion.entry(source);
      }
      return result;
    };
    try{
      for(let tick=0;tick<175;tick++){
        const a=P.atk;
        if(!queuedN2&&a?.id==='N1'&&a.t>=.10-1e-8){tryAttack('light',0);queuedN2=true;}
        if(pressed==null&&a?.id==='N2'&&a.t>=pressAt-1e-8){pressed=clock(a);tryAttack('light',0);}
        step();
        if(P.atk?.id==='N2'){
          if(pm.par93?.b97?.n2!==P2_SET[12]) throw Error('D の描画を確認できません');
          entry=snap();entrySource={clock:clock(P.atk),tick,time:S.time,stop:S.hitstop,
            p:[P.x,groundH(P.x,P.z),P.z]};
        }
        if(P.atk&&(P.atk.id==='N1'||P.atk.id==='N2')) all.push({tick,clock:clock(P.atk),pose:snap()});
        if(source&&P.atk===source){
          const t=source.t, state=__n3rMotion.state(), pose=snap();
          const row={tick,clock:clock(source),pose,state,stop:S.hitstop};
          if(Math.abs(t-4/60)<1e-8&&!n3.some(x=>x.n3r)){
            __n3rMotion.apply(targetPose,t*source.sp,state);
            row.n3r=snap();
            apply(pose);
          }
          n3.push(row);
        }
        if(source&&P.atk!==source){recovery=snap();break;}
      }
    }finally{startAttack=originalStart;}
    if(!entry||!contact||contact.id!=='N2'||!n3.length||!recovery) throw Error('N1→D→旧N3 の記録が不足');
    const moving=all.filter((r,i)=>!i||r.clock.id!==all[i-1].clock.id||r.clock.t!==all[i-1].clock.t);
    return {guard,guardInfo,guardCam,guardTargets,entry,entrySource,contact,pressed,
      moving,n3,recovery};
  }
  return {names,bind,snap,apply,observation,coarse,gridInfo,feetInfo,project,acquire,calibrationSignature,
    addDiagnosticOffsets,polygons:__n3Measure.polygons};
})();
