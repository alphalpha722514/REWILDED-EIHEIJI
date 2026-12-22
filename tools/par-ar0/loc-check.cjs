// AR-0 診断：位置のキーを含む往復。旧方式（回転だけ）と新方式（回転＋親から見た位置）を21コマで比べる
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
  const restPos={}; for(const k of N){ a[k].quaternion.identity(); restPos[k]=a[k].position.clone(); } A.scene.updateMatrixWorld(true);
  const gRest={}; for(const k of N) gRest[k]=a[k].getWorldQuaternion(new THREE.Quaternion());
  const m=new THREE.AnimationMixer(B.scene); const act=m.clipAction(B.animations[0]); act.play();
  const H=JSON.parse(fs.readFileSync(SP+'/ar0/lockey-heads.json','utf8')); const v=new THREE.Vector3();
  const res={rotOnly:0,withPos:0,blender:0}; const per={};
  for(const mode of ['rotOnly','withPos']) for(let f=0;f<=20;f++){
    act.time=f/60; m.update(0); B.scene.updateMatrixWorld(true);
    if(mode==='rotOnly') for(const k of N){ b[k].getWorldPosition(v); res.blender=Math.max(res.blender,v.distanceTo(new THREE.Vector3(...H[f][k]))); }
    for(const k of N){ // 親から順に（N は親が先の並び）
      const D=b[k].getWorldQuaternion(new THREE.Quaternion()).multiply(qRest[k].clone().invert()); const target=D.multiply(gRest[k]);
      const pw=a[k].parent.getWorldQuaternion(new THREE.Quaternion()); a[k].quaternion.copy(pw.invert().multiply(target));
      if(mode==='withPos'){ a[k].parent.updateMatrixWorld(true); const wp=b[k].getWorldPosition(new THREE.Vector3()); a[k].position.copy(a[k].parent.worldToLocal(wp)); }
      else a[k].position.copy(restPos[k]);
      a[k].updateMatrixWorld(true);
    }
    A.scene.updateMatrixWorld(true);
    for(const k of N){ a[k].getWorldPosition(v); const d=v.distanceTo(new THREE.Vector3(...H[f][k])); if(d>res[mode]){res[mode]=d; per[mode]=[f,k];} }
  }
  console.log('Blender の動き（読み込んだまま） vs Blender の頭の位置 最大',(res.blender*100).toFixed(3),'cm');
  console.log('旧方式（回転だけ）でゲームの骨へ 最大',(res.rotOnly*100).toFixed(3),'cm',per.rotOnly);
  console.log('新方式（回転＋位置）でゲームの骨へ 最大',(res.withPos*100).toFixed(4),'cm',per.withPos);
})();
