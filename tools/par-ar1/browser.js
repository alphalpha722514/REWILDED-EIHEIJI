// 凍結中に AR-0 と同じ順序でゲームの骨に局所値を入れる。画面だけ別に撮る。
window.__ar1Browser=(()=>{
  const api=window.__ar1;
  const base=[P.x,groundH(P.x,P.z),P.z];
  const game=camera.clone();
  const shift=p=>p.map((x,i)=>x-base[i]);
  const cache=new Map();
  function takeFrame(p) {
    const cam=game.clone();
    cam.position.add(new THREE.Vector3(...p.hero.p));
    cam.updateMatrixWorld(true);
    const draw=c=>{
      renderer.render(scene,c);
      return renderer.domElement.toDataURL('image/jpeg',.84).split(',')[1];
    };
    const full=draw(cam);
    const group=new THREE.Box3();
    for(const o of [pm.skin,weaponMesh,HOL.sheath]){
      // 実スキンの投影枠。ジオメトリのバインド時の箱は使わない。
      o.traverse(m=>{
        if(!m.isMesh||!m.visible||m.userData.isOutline)return;
        const p=m.geometry.attributes.position, v=new THREE.Vector3();
        const ind=m.geometry.index, end=ind?Math.min(ind.count,m.geometry.drawRange.start+m.geometry.drawRange.count):p.count;
        const start=ind?m.geometry.drawRange.start:0;
        for(let j=start;j<end;j+=9){
          const i=ind?ind.getX(j):j;
          if(m.isSkinnedMesh)m.boneTransform(i,v);else v.fromBufferAttribute(p,i);
          group.expandByPoint(v.applyMatrix4(m.matrixWorld).project(cam));
        }
      });
    }
    const W=renderer.domElement.width,H=renderer.domElement.height;
    const center=group.getCenter(new THREE.Vector3());
    // カメラの同じ視線・透視での切り出しに利用する。
    const rect=[(group.min.x+1)*W/2,(1-group.max.y)*H/2,(group.max.x+1)*W/2,(1-group.min.y)*H/2];
    if(!Number.isFinite(center.x)||rect[0]<0||rect[1]<0||rect[2]>W||rect[3]>H)throw Error('主人公または装備が画面外です '+rect);
    return {full,rect,W,H,camera:{p:cam.position.toArray(),q:cam.quaternion.toArray(),fov:cam.fov}};
  }
  function frame(id,pose,precise,signature,shot) {
    if(!F11.hold)throw Error('本編の更新が停止していません');
    api.apply(pose);
    const dirty=signature?api.addDiagnosticOffsets():null;
    if(signature)api.apply(pose);
    const o=api.observation([0,0,0],precise);
    const a={mesh:o.mesh,max:o.max,fine:o.fine,feet:o.feet,blade:o.blade,dir:o.dir,gear:o.gear};
    if(signature){
      a.signature=api.calibrationSignature();
      a.offsetProbe={dirty,clean:[1,3,6].map(i=>a.signature.bones[i].p[1])};
    }
    if(signature||shot)api.apply(pose,base);
    if(signature){
      const shifted=api.calibrationSignature(), site=api.observation(base);
      const difference=shifted.samples.map((v,i)=>shift(v).map((w,j)=>w-a.signature.samples[i][j]));
      a.site={maxVertexTranslationResidualM:Math.max(...difference.map(v=>Math.hypot(...v))),
        maxAfterWeightResidualM:Math.max(...difference.map((v,i)=>Math.hypot(
          ...v.map((x,j)=>x-base[j]*a.signature.weightResiduals[i])))),mesh:site.mesh};
    }
    if(shot){const {full,...info}=takeFrame(pose);cache.set(id,full);a.shot=info;}
    return a;
  }
  return {frame,bytes(id){const x=cache.get(id);cache.delete(id);return x;},
    setup:{base,revision:THREE.REVISION,yaw:CAM_CMP.yawOff,guard:JSON.parse(JSON.stringify(PAR_N2)),
      weapon:weaponMesh.userData.wglb,sheath:HOL.sheath.userData.wglb,skin:api.gridInfo()}};
})();
