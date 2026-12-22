// AR-QA（KI-16）：同じ保存済みの姿勢を、旧・新の mesh-check.js で Node（three r128、AR-1 の治具）で測る。
// 使い方：node tools/par-arqa/compare-node.cjs --read DATA <old|new> <出力.json>
const fs=require('node:fs'), path=require('node:path');
const variant=process.argv[4], outFile=process.argv[5];
const root=path.resolve(__dirname,'../..');
const src={old:path.join(__dirname,'mesh-check-old.js'),new:path.join(root,'tools/qa/mesh-check.js')}[variant];
if(!src) throw new Error('old か new');
const orig=fs.readFileSync;
fs.readFileSync=function(p,...a){ if(String(p).endsWith(path.join('tools','qa','mesh-check.js'))) return orig.call(fs,src,...a); return orig.call(fs,p,...a); };
const {open,argsFor,read}=require('../par-ar1/runtime.cjs');
const {data}=argsFor('check-replay.cjs');
const cases=require('./cases.cjs')();
const {evaluate,run}=open(data).scenario(.05);
evaluate(`window.renderer={render(){},domElement:{width:1280,height:720,toDataURL(){return 'data:image/jpeg;base64,fixture';}}};F11.hold=true;P.x=6385;P.z=748;groundH=()=>6.5;
  camera.position.fromArray(${JSON.stringify(run.guardCam.p)}).add(new THREE.Vector3(P.x,6.5,P.z));camera.quaternion.fromArray(${JSON.stringify(run.guardCam.q)});
  camera.fov=${run.guardCam.fov};camera.aspect=1280/720;camera.updateProjectionMatrix();HOL.sheath.userData.wglb='sheath';weaponMesh.userData.wglb='nata2';`);
evaluate(read('tools/par-ar1/browser.js'));
const out={environment:'node',variant,meshCheckSource:path.relative(root,src),cases:{}};
for(const c of cases){
  const m=evaluate('__ar1Browser.frame('+[c.name,c.pose,false,false,false].map(v=>JSON.stringify(v)).join(',')+')');
  const parts={}; for(const [k,v] of Object.entries(m.mesh)) if(v&&v.d!==undefined) parts[k]={d:v.d,n:v.n};
  out.cases[c.name]={kind:c.kind,src:c.src,t:c.t,parts,max:Math.max(0,...Object.values(parts).map(v=>v.d)),chestRestY:evaluate('window.__meshCheckInfo().chestRestY')};
}
fs.writeFileSync(outFile,JSON.stringify(out,null,1)); console.log(JSON.stringify(Object.fromEntries(Object.entries(out.cases).map(([k,v])=>[k,{max:v.max,chestRestY:v.chestRestY}]))));
