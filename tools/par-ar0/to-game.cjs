// AR-0：Blender の動き（lockey.glb）を、回転＋位置でゲームの骨の局所値へ直し、確かめる用の目標（体の骨から見た位置）と一緒に書く
const SP=process.argv[2];
global.THREE=require(SP+'/wt-81/.qa-cache/node_modules/three/build/three.js'); global.self=global; global.window=global;
global.document={createElementNS:()=>{ const L={}; return {addEventListener:(e,f)=>{L[e]=f;},removeEventListener(){},set src(v){ setTimeout(()=>L.load&&L.load({}),0); }}; }};
const vm=require('vm'),fs=require('fs'); vm.runInThisContext(fs.readFileSync(SP+'/wt-81/.qa-cache/node_modules/three/examples/js/loaders/GLTFLoader.js','utf8'));
const load=f=>new Promise((res,rej)=>{ const b=fs.readFileSync(f); new THREE.GLTFLoader().parse(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),'',res,rej); });
const N=['body','chest','head','armL','foreL','handL','armR','foreR','handR','legL','shinL','footL','legR','shinR','footR'];
(async()=>{
  const A=await load(SP+'/blendtest/player.glb'), B=await load(SP+'/ar0/lockey.glb');
  const bones=g=>{ const o={}; g.scene.traverse(n=>{ if(N.includes(n.name)) o[n.name]=n; }); return o; };
  const a=bones(A), b=bones(B); B.scene.updateMatrixWorld(true);
  const qRest={}; for(const k of N) qRest[k]=b[k].getWorldQuaternion(new THREE.Quaternion());
  for(const k of N) a[k].quaternion.identity(); A.scene.updateMatrixWorld(true);
  const gRest={}; for(const k of N) gRest[k]=a[k].getWorldQuaternion(new THREE.Quaternion());
  const m=new THREE.AnimationMixer(B.scene); const act=m.clipAction(B.animations[0]); act.play();
  const out={};
  for(const f of [0,5,10,15,20]){
    act.time=f/60; m.update(0); B.scene.updateMatrixWorld(true);
    for(const k of N){ const D=b[k].getWorldQuaternion(new THREE.Quaternion()).multiply(qRest[k].clone().invert()); const target=D.multiply(gRest[k]);
      const pw=a[k].parent.getWorldQuaternion(new THREE.Quaternion()); a[k].quaternion.copy(pw.invert().multiply(target));
      a[k].parent.updateMatrixWorld(true); a[k].position.copy(a[k].parent.worldToLocal(b[k].getWorldPosition(new THREE.Vector3()))); a[k].updateMatrixWorld(true); }
    A.scene.updateMatrixWorld(true); const inv=a.body.matrixWorld.clone().invert();
    out[f]={q:{},p:{},rel:{}};
    for(const k of N){ out[f].q[k]=a[k].quaternion.toArray(); out[f].p[k]=a[k].position.toArray(); out[f].rel[k]=a[k].getWorldPosition(new THREE.Vector3()).applyMatrix4(inv).toArray(); }
  }
  fs.writeFileSync(SP+'/ar0/game-frames.json',JSON.stringify(out)); console.log('ok');
})();
