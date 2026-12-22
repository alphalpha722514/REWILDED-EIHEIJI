// AR-0 診断：Blender の21コマ（回転だけを運ぶ）に、ゲームが足す骨の位置のずれ（胸・両肩）を加えると、体の骨から見た位置の差がどうなるか
const SP=process.argv[2];
global.THREE=require(SP+'/wt-81/.qa-cache/node_modules/three/build/three.js'); global.self=global; global.window=global;
global.document={createElementNS:()=>{ const L={}; return {addEventListener:(e,f)=>{L[e]=f;},removeEventListener(){},set src(v){ setTimeout(()=>L.load&&L.load({}),0); }}; }};
const vm=require('vm'),fs=require('fs'); vm.runInThisContext(fs.readFileSync(SP+'/wt-81/.qa-cache/node_modules/three/examples/js/loaders/GLTFLoader.js','utf8'));
const load=f=>new Promise((res,rej)=>{ const b=fs.readFileSync(f); new THREE.GLTFLoader().parse(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),'',res,rej); });
const N=['body','chest','head','armL','foreL','handL','armR','foreR','handR','legL','shinL','footL','legR','shinR','footR'];
(async()=>{
  const A=await load(SP+'/blendtest/player.glb'); const a={}; A.scene.traverse(n=>{ if(N.includes(n.name)) a[n.name]=n; });
  const Q=JSON.parse(fs.readFileSync(SP+'/blendtest/multikey-game.json','utf8'));
  const P=JSON.parse(fs.readFileSync(SP+'/ar0/probe.json','utf8'));
  const rest={}; for(const k of N) rest[k]=a[k].position.clone();
  const rel=()=>{ A.scene.updateMatrixWorld(true); const inv=a.body.matrixWorld.clone().invert(); const o={}; for(const k of N) o[k]=a[k].getWorldPosition(new THREE.Vector3()).applyMatrix4(inv); return o; };
  const out={};
  for(const f of Object.keys(Q)){
    for(const k of N) a[k].quaternion.fromArray(Q[f][k]);
    for(const k of N) a[k].position.copy(rest[k]); const r0=rel();
    for(const k of ['chest','armL','armR']) a[k].position.fromArray(P[k]); const r1=rel();
    let m=0,mk=''; for(const k of N){ const d=r0[k].distanceTo(r1[k]); if(d>m){m=d;mk=k;} }
    out[f]={maxCm:+(m*100).toFixed(2),bone:mk};
  }
  const vals=Object.values(out); const mx=vals.reduce((x,y)=>y.maxCm>x.maxCm?y:x);
  console.log('frames',vals.length,'max',mx.maxCm,'cm at',mx.bone);
  console.log('frames 0/5/10/15/20:',[0,5,10,15,20].map(f=>out[f].maxCm+'cm '+out[f].bone).join(' | '));
  // 腕の付け根から先だけ（肩のずれを除く）を比べる：肩から見た手首の差
  console.log('per-bone shift (cm):',['chest','armL','armR'].map(k=>k+' '+(new THREE.Vector3().fromArray(P[k]).distanceTo(rest[k])*100).toFixed(2)).join(', '));
})();
