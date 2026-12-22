// AR-QA-D：Node（AR-1 の治具）で D 早押し・通常の2ケースを診断。使い方：node tools/par-arqa-d/run-node.cjs --read DATA 出力.json
const fs=require('node:fs'), path=require('node:path');
const outFile=process.argv[4], root=path.resolve(__dirname,'../..');
const diagCopy=path.join(__dirname,'mesh-check-diag.js'), orig=fs.readFileSync;
fs.readFileSync=function(p,...a){ if(String(p).endsWith(path.join('tools','qa','mesh-check.js'))) return orig.call(fs,diagCopy,...a); return orig.call(fs,p,...a); };
const {open,argsFor,read}=require('../par-ar1/runtime.cjs');
const {data}=argsFor('check-replay.cjs');
const cases=require('../par-arqa/cases.cjs')().filter(c=>c.name==='D-early'||c.name==='D-normal');
const {evaluate,run}=open(data).scenario(.05);
evaluate(`window.renderer={render(){},domElement:{width:1280,height:720,toDataURL(){return 'data:image/jpeg;base64,fixture';}}};F11.hold=true;P.x=6385;P.z=748;groundH=()=>6.5;
  camera.position.fromArray(${JSON.stringify(run.guardCam.p)}).add(new THREE.Vector3(P.x,6.5,P.z));camera.quaternion.fromArray(${JSON.stringify(run.guardCam.q)});
  camera.fov=${run.guardCam.fov};camera.aspect=1280/720;camera.updateProjectionMatrix();HOL.sheath.userData.wglb='sheath';weaponMesh.userData.wglb='nata2';`);
evaluate(read('tools/par-ar1/browser.js')); evaluate(read('tools/par-arqa-d/diag.js'));
const out={environment:'node',three:evaluate('THREE.REVISION'),cases:{}};
for(const c of cases){ const m=evaluate('__ar1Browser.frame('+[c.name,c.pose,false,false,false].map(v=>JSON.stringify(v)).join(',')+')');
  out.cases[c.name]={t:c.t,src:c.src,frameMesh:m.mesh.weapon_torso,diag:evaluate('__arqaD('+JSON.stringify(c.name)+')'),
    bones:evaluate('pm.skin.skeleton.bones.map(b=>({n:b.name,p:b.position.toArray(),q:b.quaternion.toArray(),s:b.scale.toArray()}))'),
    hero:evaluate('({g:pm.g.matrixWorld.toArray(),root:pm.root.matrixWorld.toArray()})'),
    gear:evaluate("({weaponParent:weaponMesh.parent&&weaponMesh.parent.name, sheathParent:HOL.sheath&&HOL.sheath.parent&&HOL.sheath.parent.name, wglb:weaponMesh.userData.wglb, skinVerts:pm.skin.geometry.attributes.position.count})")}; }
fs.writeFileSync(outFile,JSON.stringify(out)); 
for(const [k,v] of Object.entries(out.cases)) console.log(k,'公式',JSON.stringify(v.frameMesh),'メッシュ',v.diag.meshes.map(m=>[m.path,m.vertices,m.used,m.sampled,m.inHand,m.torsoMax,m.torsoN]),'chestRestY',v.diag.chestRestY);
