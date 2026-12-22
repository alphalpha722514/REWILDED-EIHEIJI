// AR-0：同じ動き（lockey.glb）の 0・10 コマで、three r128 の肌の変形後の頂点（一部）を書く
const SP=process.argv[2];
global.THREE=require(SP+'/wt-81/.qa-cache/node_modules/three/build/three.js'); global.self=global; global.window=global;
global.document={createElementNS:()=>{ const L={}; return {addEventListener:(e,f)=>{L[e]=f;},removeEventListener(){},set src(v){ setTimeout(()=>L.load&&L.load({}),0); }}; }};
const vm=require('vm'),fs=require('fs'); vm.runInThisContext(fs.readFileSync(SP+'/wt-81/.qa-cache/node_modules/three/examples/js/loaders/GLTFLoader.js','utf8'));
const load=f=>new Promise((res,rej)=>{ const b=fs.readFileSync(f); new THREE.GLTFLoader().parse(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),'',res,rej); });
(async()=>{
  const B=await load(SP+'/ar0/lockey.glb'); const m=new THREE.AnimationMixer(B.scene); const act=m.clipAction(B.animations[0]); act.play();
  const skins=[]; B.scene.traverse(o=>{ if(o.isSkinnedMesh) skins.push(o); });
  const out={};
  for(const f of [0,10]){ act.time=f/60; m.update(0); B.scene.updateMatrixWorld(true); out[f]=[];
    for(const s of skins){ s.skeleton.update(); const pos=s.geometry.attributes.position; const v=new THREE.Vector3();
      for(let i=0;i<pos.count;i+=7){ v.fromBufferAttribute(pos,i); s.boneTransform(i,v); v.applyMatrix4(s.matrixWorld); out[f].push([v.x,v.y,v.z]); } } }
  fs.writeFileSync(SP+'/ar0/skin-three.json',JSON.stringify(out)); console.log('meshes',skins.length,'points/frame',out[0].length);
})();
