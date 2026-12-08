global.THREE=require('../wt-81/.qa-cache/node_modules/three/build/three.js'); global.self=global; global.window=global;
global.document={createElementNS:()=>{ const L={}; return {addEventListener:(e,f)=>{L[e]=f;},removeEventListener(){},set src(v){ setTimeout(()=>L.load&&L.load({}),0); }}; }};
const vm=require('vm'),fs=require('fs'); vm.runInThisContext(fs.readFileSync('../wt-81/.qa-cache/node_modules/three/examples/js/loaders/GLTFLoader.js','utf8'));
const load=f=>new Promise((res,rej)=>{ const b=fs.readFileSync(f); new THREE.GLTFLoader().parse(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),'',res,rej); });
const names=['body','chest','head','armL','foreL','handL','armR','foreR','handR','legL','shinL','footL','legR','shinR','footR'];
(async()=>{
  const A=await load('player.glb'), B=await load('multikey.glb');
  const bones=g=>{ const o={}; g.scene.traverse(n=>{ if(names.includes(n.name)) o[n.name]=n; }); return o; };
  const a=bones(A), b=bones(B); B.scene.updateMatrixWorld(true);
  const qRest={}; for(const k of names) qRest[k]=b[k].getWorldQuaternion(new THREE.Quaternion());
  for(const k of names) a[k].quaternion.identity(); A.scene.updateMatrixWorld(true);
  const gRest={}; for(const k of names) gRest[k]=a[k].getWorldQuaternion(new THREE.Quaternion());
  const clip=B.animations[0]; const m=new THREE.AnimationMixer(B.scene); const act=m.clipAction(clip); act.play();
  const H=JSON.parse(fs.readFileSync('multikey-heads.json','utf8')); const frames={}; let worst=0, worstBlender=0; const v=new THREE.Vector3();
  for(let f=0;f<=20;f++){
    act.time=f/60; m.update(0); B.scene.updateMatrixWorld(true);
    for(const k of names){ b[k].getWorldPosition(v); worstBlender=Math.max(worstBlender,v.distanceTo(new THREE.Vector3(...H[f][k]))); }
    for(const k of names){ const D=b[k].getWorldQuaternion(new THREE.Quaternion()).multiply(qRest[k].clone().invert()); const target=D.multiply(gRest[k]); const pw=a[k].parent.getWorldQuaternion(new THREE.Quaternion()); a[k].quaternion.copy(pw.invert().multiply(target)); a[k].updateMatrixWorld(true); }
    A.scene.updateMatrixWorld(true); frames[f]={};
    for(const k of names){ a[k].getWorldPosition(v); worst=Math.max(worst,v.distanceTo(new THREE.Vector3(...H[f][k]))); frames[f][k]=a[k].quaternion.toArray().map(x=>+x.toFixed(6)); }
  }
  // 左右：コードの armL（体の右）が、Blender の中でも体の右側にあるか（顔の向き×上＝右）
  const f=10; const hd=new THREE.Vector3(...H[f].head), ch=new THREE.Vector3(...H[f].chest);
  console.log('clip duration',clip.duration.toFixed(3),'tracks',clip.tracks.length);
  console.log('Blender vs three (exported rig, 21 frames) max m',worstBlender.toFixed(4));
  console.log('Blender vs game rig after conversion (21 frames incl. interpolation) max m',worst.toFixed(4));
  fs.writeFileSync('multikey-game.json',JSON.stringify(frames));
})();
