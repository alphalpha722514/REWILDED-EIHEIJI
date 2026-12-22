// AR-0 のデータを読み取り、60fps の回転＋局所位置を 21 コマずつ照合する。
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const {argsFor,json,save,sha}=require('./runtime.cjs');
const {data}=argsFor('calibrate.cjs');
global.THREE=require(path.join(data,'three.min.js'));
assert.equal(THREE.REVISION,'128');
global.window=global.self=global;
global.document={createElementNS:()=>{
  const events=new Map();
  return {addEventListener:(k,f)=>events.set(k,f),removeEventListener:k=>events.delete(k),
    set src(_){queueMicrotask(()=>events.get('load')?.());}};
}};
vm.runInThisContext(fs.readFileSync(path.join(data,'GLTFLoader.js'),'utf8'));
const names=['body','chest','head','armL','foreL','handL','armR','foreR','handR','legL','shinL','footL','legR','shinR','footR'];
const V=(...p)=>new THREE.Vector3(...p);
const Q=(...p)=>new THREE.Quaternion(...p);
const load=f=>new Promise((resolve,reject)=>{
  const b=fs.readFileSync(path.join(data,f+'.glb'));
  new THREE.GLTFLoader().parse(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),'',resolve,reject);
});
function bones(g) {
  const map={};
  g.scene.traverse(o=>{if (o.isBone&&names.includes(o.name)){
    assert(!map[o.name]);map[o.name]=o;
  }});
  assert.equal(Object.keys(map).length,15);
  return map;
}
const worldQ=o=>o.getWorldQuaternion(Q()).normalize();
const angle=(a,b)=>a.clone().normalize().angleTo(b.clone().normalize())*180/Math.PI;
function skin(g, stride) {
  const points=[];
  g.scene.traverse(o=>{
    if (!o.isSkinnedMesh) return;
    o.skeleton.update();
    for(let i=0;i<o.geometry.attributes.position.count;i+=stride){
      points.push(o.boneTransform(i,V()).applyMatrix4(o.matrixWorld).toArray());
    }
  });
  return points;
}
// 頂点の並びや重複が Blender の書き出しで変わるため、位置の対応は近傍点で検査。
function nearestMax(a,b) {
  const h=.002;
  const cell=p=>p.map(v=>Math.floor(v/h));
  const map=new Map();
  for(const p of b){
    const key=cell(p).join(',');
    if(!map.has(key))map.set(key,[]);
    map.get(key).push(p);
  }
  let worst=0, missing=0;
  for(const p of a){
    const [x,y,z]=cell(p);
    let d=Infinity;
    for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(let k=-1;k<=1;k++){
      for(const q of map.get([x+i,y+j,z+k].join(','))||[]){
        d=Math.min(d,(p[0]-q[0])**2+(p[1]-q[1])**2+(p[2]-q[2])**2);
      }
    }
    if(!Number.isFinite(d))missing++;
    else worst=Math.max(worst,Math.sqrt(d)*1000);
  }
  return {maxMm:worst,missing};
}
function convert(source,target,id) {
  const a=bones(target), b=bones(source);
  const heads=json(data,id+'-heads.json');
  const old=id==='multikey'?json(data,'multikey-game.json'):json(data,'game-frames.json');
  source.scene.updateMatrixWorld(true);
  const aRest={}, bRest={}, pRest={}, sRest={};
  const hierarchy={};
  for(const k of names){
    a[k].quaternion.identity();pRest[k]=a[k].position.clone();sRest[k]=a[k].scale.clone();
    bRest[k]=worldQ(b[k]);hierarchy[k]=a[k].parent.name;
    assert.equal(a[k].parent.isBone?a[k].parent.name:null, b[k].parent.isBone?b[k].parent.name:null);
  }
  assert(a.armL.position.x<0&&a.armR.position.x>0&&a.legL.position.x<0&&a.legR.position.x>0);
  target.scene.updateMatrixWorld(true);
  for(const k of names)aRest[k]=worldQ(a[k]);
  const mix=new THREE.AnimationMixer(source.scene), act=mix.clipAction(source.animations[0]).play();
  const sourceAt=t=>{act.time=t;mix.update(0);source.scene.updateMatrixWorld(true);};
  const accumulate={sourceMm:0,convertedMm:0,rotationOnlyMm:0,at24FpsMm:0,
    scaleDifference:0,convertedAngleDeg:0,oldLocalAngleDeg:0,oldLocalMm:0,oldBodyRelativeMm:0,
    skinForwardMm:0,skinReverseMm:0,skinMissing:0,skinTargetVertexCount:0,skinSourceVertexCount:0,
    sameSkinVertexMm:0,sourceScaleDelta:0,frame10At24FpsMm:0};
  const bScale=Object.fromEntries(names.map(k=>[k,b[k].scale.clone()]));
  const max=(k,v)=>{accumulate[k]=Math.max(accumulate[k],v);};
  const frames={}, blenderPoints={};
  for(let f=0;f<=20;f++){
    sourceAt(Math.min(f/24,source.animations[0].duration));
    for(const k of names){
      const error=b[k].getWorldPosition(V()).distanceTo(V(...heads[f][k]))*1000;
      max('at24FpsMm',error);
      if(f===10)max('frame10At24FpsMm',error);
    }
    sourceAt(f/60);
    for(const k of names)max('sourceScaleDelta',b[k].scale.distanceTo(bScale[k]));
    frames[f]={q:{},p:{},rel:{},s:{}};
    for(const usePosition of [false,true]){
      for(const k of names){
        const wanted=worldQ(b[k]).multiply(bRest[k].clone().invert()).multiply(aRest[k]);
        a[k].quaternion.copy(worldQ(a[k].parent).invert().multiply(wanted).normalize());
        a[k].position.copy(usePosition?a[k].parent.worldToLocal(b[k].getWorldPosition(V())):pRest[k]);
        a[k].updateWorldMatrix(false,false);
        max(usePosition?'convertedMm':'rotationOnlyMm',a[k].getWorldPosition(V()).distanceTo(V(...heads[f][k]))*1000);
        if(!usePosition) continue;
        max('sourceMm',b[k].getWorldPosition(V()).distanceTo(V(...heads[f][k]))*1000);
        max('convertedAngleDeg',angle(worldQ(a[k]),wanted));
        max('scaleDifference',a[k].scale.distanceTo(sRest[k]));
        frames[f].q[k]=a[k].quaternion.toArray();frames[f].p[k]=a[k].position.toArray();
        frames[f].s[k]=a[k].scale.toArray();
        frames[f].rel[k]=a.body.worldToLocal(a[k].getWorldPosition(V())).toArray();
        const row=old[f], q=row&&(id==='multikey'?row[k]:row.q[k]);
        if(q)max('oldLocalAngleDeg',angle(a[k].quaternion,Q(...q)));
        if(row?.p)max('oldLocalMm',a[k].position.distanceTo(V(...row.p[k]))*1000);
        if(row?.rel)max('oldBodyRelativeMm',V(...frames[f].rel[k]).distanceTo(V(...row.rel[k]))*1000);
      }
    }
    target.scene.updateMatrixWorld(true);
    if(id==='lockey'){
      const src=skin(source,1), dst=skin(target,1);
      const forward=nearestMax(src,dst), reverse=nearestMax(dst,src);
      max('skinForwardMm',forward.maxMm);max('skinReverseMm',reverse.maxMm);
      max('skinMissing',forward.missing+reverse.missing);
      accumulate.skinTargetVertexCount=dst.length;accumulate.skinSourceVertexCount=src.length;
      if(f===0||f===10)blenderPoints[f]=skin(source,7);
      // ゲーム姿勢から元のボーン軸に戻し、同一のメッシュ・逆バインド行列で
      // スキンの計算へ入れたときの差を検査する。
      const before=names.map(k=>[b[k].position.clone(),b[k].quaternion.clone()]);
      for(const k of names){
        const bWorld=worldQ(a[k]).multiply(aRest[k].clone().invert()).multiply(bRest[k]);
        b[k].quaternion.copy(worldQ(b[k].parent).invert().multiply(bWorld).normalize());
        b[k].position.copy(b[k].parent.worldToLocal(a[k].getWorldPosition(V())));
        b[k].updateWorldMatrix(false,false);
      }
      source.scene.updateMatrixWorld(true);
      const returned=skin(source,1);
      assert.equal(returned.length,src.length);
      for(let i=0;i<src.length;i++)max('sameSkinVertexMm',V(...src[i]).distanceTo(V(...returned[i]))*1000);
      names.forEach((k,i)=>{b[k].position.copy(before[i][0]);b[k].quaternion.copy(before[i][1]);});
      source.scene.updateMatrixWorld(true);

    }
  }
  return {metrics:accumulate,frames,blenderPoints,hierarchy};
}
function rigid(guard) {
  guard.scene.updateMatrixWorld(true);
  const ref=json(data,'guard1-ref.json');
  const r=bones(guard);
  const root=r.body.parent;
  const matrix=o=>root.matrixWorld.clone().invert().multiply(o.matrixWorld);
  const res=ref.rigid.filter(row=>row.name!=='rig2_').map(row=>{
    const mesh=guard.scene.getObjectByName(row.name);
    assert(mesh?.isMesh,row.name);
    const expected=new THREE.Matrix4().fromArray(row.mwRoot), now=matrix(mesh);
    const n=[V(),Q(),V()], e=[V(),Q(),V()];
    now.decompose(...n);expected.decompose(...e);
    let p=mesh.parent;while(p&&!p.isBone)p=p.parent;
    return {name:row.name,bone:p?.name,vertices:mesh.geometry.attributes.position.count,
      positionMm:n[0].distanceTo(e[0])*1000,angleDeg:angle(n[1],e[1]),scaleDifference:n[2].distanceTo(e[2])};
  });
  const nata=guard.scene.getObjectByName('rig0_');
  const rel=()=>r.handL.matrixWorld.clone().invert().multiply(nata.matrixWorld);
  const before=rel();
  r.armL.rotateX(-.7);r.foreL.rotateX(-.6);r.chest.rotateY(.4);guard.scene.updateMatrixWorld(true);
  const after=rel();
  return {meshes:res,handFollowMatrixMax:Math.max(...before.elements.map((x,i)=>Math.abs(x-after.elements[i])))};
}
(async()=>{
  const multi=convert(await load('multikey'),await load('player'),'multikey');
  const loc=convert(await load('lockey'),await load('player'),'lockey');
  const guard=rigid(await load('guard1'));
  const p=json(data,'probe.json');
  const multiplier=loc.frames[0];
  const halfRound=(x,k)=>Math.abs(p[k][1]-x.p[k][1]);
  const correctionExampleM=Object.fromEntries(['chest','armL','armR'].map(k=>[k,halfRound(loc.frames[10],k)]));
  const metrics={fps:60, hierarchy:loc.hierarchy, multikey:multi.metrics, lockey:loc.metrics,guard,
    probeRestYComparison:correctionExampleM,frameZeroScale:multiplier.s,
    fixtures:Object.fromEntries(fs.readdirSync(data).filter(f=>/\.(json|glb|js)$/.test(f))
      .map(f=>[f,sha(fs.readFileSync(path.join(data,f)))]))};
  save('calibration.json',metrics);
  save('roundtrip.json',{names,multikey:multi.frames,lockey:loc.frames});
  save('skin-for-blender.json',loc.blenderPoints);
  console.log(JSON.stringify(metrics,null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
