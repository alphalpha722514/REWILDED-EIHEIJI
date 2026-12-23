// AR-QA-F：Node の治具で D 早押し・通常の2ケースだけを測る。正式な tools/qa/mesh-check.js をそのまま使う。
// 使い方：node tools/par-arqa-f/run-node.cjs --read DATA <before|after> 出力.json.gz（before＝輪郭線なし、after＝輪郭線あり）
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const {open,argsFor,read,sha,root}=require('../par-ar1/runtime.cjs');
const {data}=argsFor('run-node.cjs'), [which,outFile]=process.argv.slice(4);
if(!['before','after'].includes(which)||!outFile) throw Error('before か after と、出力先を指定してください');
const cases=require('../par-arqa/cases.cjs')().filter(c=>c.name==='D-early'||c.name==='D-normal');
const {evaluate,run}=open(data,{nataOutline:which==='after'}).scenario(.05);
evaluate(`window.renderer={render(){},domElement:{width:1280,height:720,toDataURL(){return 'data:image/jpeg;base64,fixture';}}};F11.hold=true;P.x=6385;P.z=748;groundH=()=>6.5;
  camera.position.fromArray(${JSON.stringify(run.guardCam.p)}).add(new THREE.Vector3(P.x,6.5,P.z));camera.quaternion.fromArray(${JSON.stringify(run.guardCam.q)});
  camera.fov=${run.guardCam.fov};camera.aspect=1280/720;camera.updateProjectionMatrix();HOL.sheath.userData.wglb='sheath';weaponMesh.userData.wglb='nata2';`);
evaluate(read('tools/par-ar1/browser.js'));
evaluate(read('tools/par-arqa-f/load-diag.js').replace('/*DIAG*/',()=>read('tools/par-arqa-d/mesh-check-diag.js')));
evaluate(read('tools/par-arqa-f/stages.js'));
const out={environment:'node',which,indexSHA256:sha(fs.readFileSync(path.join(root,'index.html'))),meshCheckSHA256:sha(fs.readFileSync(path.join(root,'tools/qa/mesh-check.js'))),
  replaySHA256:sha(fs.readFileSync(path.join(root,'docs/par/ar1/replay.json.gz'))),
  tools:Object.fromEntries(['tools/par-ar1/runtime.cjs','tools/par-ar1/nata-outline.cjs','tools/par-ar1/probe.js','tools/par-ar1/browser.js','tools/par-n3/analyze.cjs','tools/par-arqa-d/mesh-check-diag.js','tools/par-arqa-f/load-diag.js','tools/par-arqa-f/stages.js','tools/par-arqa-f/run-node.cjs'].map(p=>[p,sha(fs.readFileSync(path.join(root,p)))])),cases:{}};
cases.forEach((c,i)=>{ const m=evaluate('__ar1Browser.frame('+[c.name,c.pose,false,false,false].map(v=>JSON.stringify(v)).join(',')+')');
  out.cases[c.name]={src:c.src,t:c.t,pose:c.pose,frameMesh:m.mesh,stage:evaluate('__arqaF('+(i===0)+')')}; });
fs.writeFileSync(outFile,zlib.gzipSync(JSON.stringify(out)));
for(const [k,v] of Object.entries(out.cases)) console.log(which,k,JSON.stringify(v.stage.official.weapon_torso),'メッシュ',v.stage.meshes.length,'輪郭線',v.stage.meshes.filter(m=>m.isOutline).length);
