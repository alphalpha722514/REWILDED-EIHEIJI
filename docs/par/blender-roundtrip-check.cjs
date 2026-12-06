global.THREE=require('../wt-81/.qa-cache/node_modules/three/build/three.js'); global.self=global;
global.document={createElementNS:()=>{ const L={}; const img={addEventListener:(e,f)=>{L[e]=f;},removeEventListener(){},set src(v){ setTimeout(()=>L.load&&L.load({}),0); }}; return img; }}; global.window=global;
const vm=require('vm'),fs=require('fs'); vm.runInThisContext(fs.readFileSync('../wt-81/.qa-cache/node_modules/three/examples/js/loaders/GLTFLoader.js','utf8'));
const load=f=>new Promise((res,rej)=>{ const b=fs.readFileSync(f); new THREE.GLTFLoader().parse(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),'',res,rej); });
(async()=>{
  const A=await load('player.glb'), B=await load('posed.glb');
  const bones=g=>{ const o={}; g.scene.traverse(n=>{ if(n.isBone||/^(body|chest|head|arm|fore|hand|leg|shin|foot)[LR]?$/.test(n.name)) o[n.name]=n; }); return o; };
  const a=bones(A), b=bones(B);
  // 書き出した物の「休み」の骨の局所の位置・回転（動きを当てる前）
  let maxT=0,maxR=0; for(const k in a){ if(!b[k]) continue; maxT=Math.max(maxT,a[k].position.distanceTo(b[k].position)); }
  for(const k in b){ maxR=Math.max(maxR,2*Math.acos(Math.min(1,Math.abs(b[k].quaternion.w)))*180/Math.PI); }
  console.log('bones',Object.keys(b).length,'rest: max local pos diff vs original',maxT.toFixed(4),'max rest rotation(deg)',maxR.toFixed(2));
  const clip=B.animations[0]; console.log('clip tracks',clip.tracks.length, clip.tracks.slice(0,3).map(t=>t.name).join(','));
  const m=new THREE.AnimationMixer(B.scene); m.clipAction(clip).play(); m.update(0); B.scene.updateMatrixWorld(true);
  const H=JSON.parse(fs.readFileSync('blender-heads.json','utf8')); let maxD=0; const v=new THREE.Vector3();
  for(const k in H){ b[k].getWorldPosition(v); maxD=Math.max(maxD,v.distanceTo(new THREE.Vector3(...H[k]))); }
  console.log('Blender vs three (posed.glb + clip) bone head max diff m',maxD.toFixed(4));
  // ゲームの骨（休みは回転0）へ当てる：書き出した動きの局所の回転と位置を、元の骨（player.glb の骨。回転を0に戻して休みにする）へそのまま入れる
  for(const k in a){ a[k].quaternion.identity(); }
  const vals={}; for(const t of clip.tracks){ const [n,p]=t.name.split('.'); vals[n]=vals[n]||{}; vals[n][p]=t.values.slice(0,p==='quaternion'?4:3); }
  for(const k in a){ const q=vals[k]&&vals[k].quaternion; if(q) a[k].quaternion.fromArray(q); }
  A.scene.updateMatrixWorld(true); let maxG=0; for(const k in H){ if(!a[k]) continue; a[k].getWorldPosition(v); maxG=Math.max(maxG,v.distanceTo(new THREE.Vector3(...H[k]))); }
  console.log('apply clip rotations to original rig (rest=identity): max diff m',maxG.toFixed(4));
})();
// 変換：Blender の骨の「休み→ポーズ」の世界の回転の差を、ゲームの骨（休み＝回転0）の世界の回転に掛け、局所へ直す
(async()=>{
  await new Promise(r=>setTimeout(r,500));
  const A=await load('player.glb'), B=await load('posed.glb');
  const bones=g=>{ const o={}; g.scene.traverse(n=>{ if(/^(body|chest|head|arm[LR]|fore[LR]|hand[LR]|leg[LR]|shin[LR]|foot[LR])$/.test(n.name)) o[n.name]=n; }); return o; };
  const a=bones(A), b=bones(B); const names=['body','chest','head','armL','foreL','handL','armR','foreR','handR','legL','shinL','footL','legR','shinR','footR'];
  B.scene.updateMatrixWorld(true); const qRest={}; for(const k of names){ qRest[k]=b[k].getWorldQuaternion(new THREE.Quaternion()); }
  const m=new THREE.AnimationMixer(B.scene); m.clipAction(B.animations[0]).play(); m.update(0); B.scene.updateMatrixWorld(true);
  const D={}; for(const k of names){ D[k]=b[k].getWorldQuaternion(new THREE.Quaternion()).multiply(qRest[k].clone().invert()); }
  for(const k of names) a[k].quaternion.identity(); A.scene.updateMatrixWorld(true);
  const gRest={}; for(const k of names) gRest[k]=a[k].getWorldQuaternion(new THREE.Quaternion());
  for(const k of names){ // 親から順（names は親が先）
    const target=D[k].clone().multiply(gRest[k]); const pw=a[k].parent.getWorldQuaternion(new THREE.Quaternion());
    a[k].quaternion.copy(pw.invert().multiply(target)); a[k].updateMatrixWorld(true); }
  A.scene.updateMatrixWorld(true);
  const H=JSON.parse(fs.readFileSync('blender-heads.json','utf8')); let maxG=0, worst=''; const v=new THREE.Vector3();
  for(const k of names){ a[k].getWorldPosition(v); const d=v.distanceTo(new THREE.Vector3(...H[k])); if(d>maxG){maxG=d;worst=k;} }
  console.log('converted (world delta) onto original rig: max diff m',maxG.toFixed(4),worst);
  const out={}; for(const k of names) out[k]=a[k].quaternion.toArray().map(x=>+x.toFixed(6)); fs.writeFileSync('pose-for-game.json',JSON.stringify(out));
})();
