// Node と Chromium で共通の計測。座標は m。体の右腕はコードの L。
window.__n3Measure = (() => {
  const V = (...xyz) => new THREE.Vector3(...xyz);
  const Q = () => new THREE.Quaternion();
  const pos = object => object.getWorldPosition(V());
  const quat = object => object.getWorldQuaternion(Q());
  const arr = v => v.toArray();
  const left = () => [pm.armR, pm.armR.userData.fore, pm.armR.userData.hand];
  const right = () => [pm.armL, pm.armL.userData.fore, pm.armL.userData.hand];
  const bones = () => pm.skin.skeleton.bones;
  const axes = () => ({forward: V(Math.sin(P.facing),0,Math.cos(P.facing)), left: V(Math.cos(P.facing),0,-Math.sin(P.facing))});
  const base = () => V(P.x,groundH(P.x,P.z),P.z);
  function relative(p) {
    const a=axes(), d=p.clone().sub(base());
    return [d.dot(a.left),d.y,d.dot(a.forward)];
  }
  function matrices(){
    pm.g.updateMatrixWorld(true);
    weaponRig.updateMatrixWorld(true);
    weaponMesh.updateWorldMatrix(true,true);
  }
  function local(object) {
    return {p:arr(object.position), q:arr(object.quaternion), s:arr(object.scale)};
  }
  function snapshot(){
    matrices();
    return {hero:arr(pos(pm.g)), root:local(pm.root), bones:Object.fromEntries(bones().map(b=>[b.name,local(b)])),
      weaponPivot:local(weaponPivot), grip:arr(pos(weaponMesh)), bladeQ:arr(quat(weaponMesh)),
      hip:local(HOL.hip), hipOffset:HOL.hip.userData.p2HolZ||0};
  }
  function gearVertices(root) {
    const points=[], inv=root.matrixWorld.clone().invert();
    root.traverse(o=>{
      if(!o.isMesh||!o.visible||o.userData.isOutline||!o.geometry?.attributes.position) return;
      for(let n=o.parent;n&&n!==root;n=n.parent) if(!n.visible) return;
      const a=o.geometry.attributes.position;
      for(let i=0;i<a.count;i++){
        const world=V().fromBufferAttribute(a,i).applyMatrix4(o.matrixWorld);
        points.push({world,y:world.clone().applyMatrix4(inv).y});
      }
    });
    return points;
  }
  function ends() {
    const b=gearVertices(weaponMesh).filter(p=>p.y<-.25);
    let root=b[0],tip=b[0];
    if(!tip) throw Error('GLB の刃を取得できません');
    for(const p of b){if(p.y<tip.y)tip=p;if(p.y>root.y)root=p;}
    return [root.world,tip.world];
  }
  // 面の距離の補助指標は頂点同士の最短距離。PA-05 の深さには標準の格子計測を使う。
  function near(a,b) {
    let d=Infinity;
    for(const p of a) for(const q of b) d=Math.min(d,p.distanceToSquared(q));
    return Math.sqrt(d);
  }
  let headVertexIds, skinIds;
  function skinVertices(headOnly) {
    const sk=pm.skin, g=sk.geometry, start=g.drawRange.start;
    if(!skinIds){
      skinIds=[...new Set(g.index.array.slice(start,Math.min(g.index.count,start+g.drawRange.count)))];
      const ids=g.attributes.skinIndex, weights=g.attributes.skinWeight;
      headVertexIds=skinIds.filter(i=>{
        const w=[weights.getX(i),weights.getY(i),weights.getZ(i),weights.getW(i)];
        return ids.array[i*4+w.indexOf(Math.max(...w))]===2;
      });
    }
    return (headOnly?headVertexIds:skinIds).map(i=>sk.boneTransform(i,V()).applyMatrix4(sk.matrixWorld));
  }
  function arm(points) {
    const [s,e,w]=points.map(pos), u=e.clone().sub(s), v=w.clone().sub(e);
    return {joints:[s,e,w].map(relative), bendDeg:u.angleTo(v)*180/Math.PI,
      shoulderWristM:s.distanceTo(w), plane:arr(u.cross(v).normalize()),
      rollQ:arr(quat(points[2]))};
  }
  function bladeGap(display,hit){
    const gap=display.map((p,i)=>p.clone().sub(hit[i]));
    const a=axes();
    return gap.map(d=>({m:d.length(), leftUpForward:[d.dot(a.left),d.y,d.dot(a.forward)]}));
  }
  function scan(mesh=false, cameras=null) {
    matrices();
    const a=P.atk, display=ends(), wtip=weaponWorld().map(p=>p.clone());
    const hit=a?swingPts(a,a.t).slice(1,3).map(v=>v.clone()):null;
    const g=pos(weaponMesh), dR=g.distanceTo(pos(right()[2])), dL=g.distanceTo(pos(left()[2]));
    const gripInRight=right()[2].worldToLocal(g.clone()), gripInLeft=left()[2].worldToLocal(g.clone());
    const feet=['footL','footR'].map(name=>{
      const foot=bones().find(b=>b.name===name);
      return [[0,-.087,-.07],[0,-.087,.17]].map(xyz=>{
        const p=foot.localToWorld(V(...xyz));
        return {world:arr(p), clearance:p.y-groundH(p.x,p.z)};
      });
    });
    const out={id:a?.id??null, t:a?.t??null, simSeconds:S.time, hitstop:Math.max(0,S.hitstop), landed:!!a?.landed,
      hitCount:a?.hit.size??0, lastId:P.lastMv, buffer:P.buffer??null, player:arr(base()),
      rootY:a?.rootY??null, fwdOff:a?.fwdOff??null, ready:P.readyK, hitWindow:a?[a.a0,a.a1,a.a1+.02]:null,
      p2PoseSeconds:pm.par93?.b97?.a.id==='N2'?pm.par93.b97.t:null,
      p2Version:pm.par93?.b97?.n2===P2_SET[12]?12:null,
      rigParent:weaponMesh.parent===weaponRig?'rig':'pivot',
      pivotHand:weaponPivot.parent===right()[2]?'right':'left',
      grip:{nearest:dR<dL?'right':'left', dR,dL, rightLocal:arr(gripInRight),leftLocal:arr(gripInLeft),
        rightMountErrorM:right()[2].localToWorld(V(...PAR_GRIP.position)).distanceTo(g), world:arr(g), q:arr(quat(weaponMesh))},
      sheath:{hipLocal:local(HOL.hip),world:arr(pos(HOL.sheath)),q:arr(quat(HOL.sheath)),offset:HOL.hip.userData.p2HolZ||0},
      visibleBlade:display.map(relative), visibleBladeWorld:display.map(arr), wtip:wtip.map(relative),
      hitBlade:hit?.map(relative)??null,
      gap:hit?bladeGap(display,hit):null, wtipGap:hit?bladeGap(wtip,hit):null,
      joints:Object.fromEntries(bones().map(b=>[b.name,{relative:relative(pos(b)),...local(b)}])),
      arms:{left:arm(left()),right:arm(right())}, feet,
      gaze:arr(V(0,0,1).applyQuaternion(quat(pm.head))), camera:arr(camera.position)};
    if(mesh) out.mesh=window.__meshCheck();
    if(mesh===true){
      const weapon=gearVertices(weaponMesh), steel=weapon.filter(p=>p.y<-.25).map(p=>p.world);
      const sh=gearVertices(HOL.sheath).map(p=>p.world), whole=weapon.map(p=>p.world);
      const head=skinVertices(true);
      out.distanceM={bladeHead:near(steel,head),bladeSheath:near(steel,sh),
        weaponHead:near(whole,head),weaponSheath:near(whole,sh),
        leftWristGrip:dL,leftWristWeapon:near([pos(left()[2])],whole)};
    }
    if(cameras){
      const skin=skinVertices(false);
      const gear=[...gearVertices(weaponMesh),...gearVertices(HOL.sheath)].map(p=>p.world);
      out.views=Object.fromEntries(Object.entries(cameras).map(([name,c])=>{
        const pixel=p=>{const v=p.clone().project(c);return new THREE.Vector2((v.x+1)*innerWidth/2,(1-v.y)*innerHeight/2);};
        const skinBox=new THREE.Box2().setFromPoints(skin.map(pixel));
        const b=skinBox.clone().expandByPoint(pixel(pos(pm.head)));
        for(const p of gear)b.expandByPoint(pixel(p));
        const elbow=nodes=>{
          const [s,e,w]=nodes.map(o=>pixel(pos(o))),u=e.clone().sub(s),v=w.clone().sub(e);
          return {jointsPx:[s,e,w].map(arr),bendDeg:u.length()*v.length()===0?null:
            Math.acos(THREE.MathUtils.clamp(u.dot(v)/(u.length()*v.length()),-1,1))*180/Math.PI};
        };
        return [name,{boundsPx:[...arr(b.min),...arr(b.max)],bodyHeightPx:skinBox.max.y-skinBox.min.y,
          left:elbow(left()),right:elbow(right())}];
      }));
    }
    return out;
  }
  // ソフトウェアで描く補助画像用。WebGL や本番の照明・材質を再現しない。
  function polygons() {
    matrices();
    const meshData=(m, color)=>{
      const g=m.geometry, a=g.attributes.position;
      const start=g.drawRange.start, end=Math.min(g.index.count,start+g.drawRange.count);
      const points=Array.from({length:a.count},(_,i)=>arr((m.isSkinnedMesh?m.boneTransform(i,V()):V().fromBufferAttribute(a,i)).applyMatrix4(m.matrixWorld)));
      return {points,indices:Array.from(g.index.array.slice(start,end)),color};
    };
    const equipment=(root,color)=>root.children.filter(m=>m.isMesh&&m.visible).map(m=>meshData(m,color));
    return {meshes:[meshData(pm.skin,'body'),...equipment(weaponMesh,'weapon'),...equipment(HOL.sheath,'sheath')],
      camera:{p:arr(camera.position),q:arr(camera.quaternion),fov:camera.fov},
      origin:arr(base()), facing:P.facing};
  }
  function motion(){
    const m=scan(false);
    return {mesh:window.__meshCheck(),feet:m.feet,grip:m.grip,sheath:m.sheath,
      arms:m.arms,visibleBladeWorld:m.visibleBladeWorld};
  }
  return {scan,snapshot,polygons,motion};
})();
