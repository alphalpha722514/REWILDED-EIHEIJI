// Chromium を起動せず、再生 JS の入出力と大きな世界座標での丸めを照合する。
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const zlib=require('node:zlib');
const {open,argsFor,read,out,save}=require('./runtime.cjs');
const {data}=argsFor('check-replay.cjs');
const pack=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(out,'replay.json.gz'))));
const {evaluate,run}=open(data).scenario(.05);
evaluate(`
  window.renderer={render(){},domElement:{width:1280,height:720,toDataURL(){return 'data:image/jpeg;base64,fixture';}}};
  F11.hold=true;
  P.x=6385;P.z=748;groundH=()=>6.5;
  camera.position.fromArray(${JSON.stringify(run.guardCam.p)}).add(new THREE.Vector3(P.x,6.5,P.z));
  camera.quaternion.fromArray(${JSON.stringify(run.guardCam.q)});
  camera.fov=${run.guardCam.fov};camera.aspect=1280/720;camera.updateProjectionMatrix();
  HOL.sheath.userData.wglb='sheath';weaponMesh.userData.wglb='nata2';
`);
evaluate(read('tools/par-ar1/browser.js'));
const report={environment:'node-vm-shifted-origin',rows:0,projectedFrames:0,maxBladeM:0,maxSkinM:0,
  depthDifferences:0,pointCountDifferences:0,thresholdDifferences:0, maxSiteSkinM:0,maxSiteAfterWeightsM:0};
function check(name,row,calibrate,shot) {
  const m=evaluate('__ar1Browser.frame('+[name,row.pose,calibrate,calibrate,shot].map(v=>JSON.stringify(v)).join(',')+')');
  for(const [k,v] of Object.entries(row.node.mesh)){
    if(v.d===undefined)continue;
    assert(m.mesh[k]);
    report.depthDifferences+=Number(m.mesh[k].d!==v.d);
    report.pointCountDifferences+=Number(m.mesh[k].n!==v.n);
    report.thresholdDifferences+=Number((m.mesh[k].d>.012)!==(v.d>.012));
  }
  const delta=(p,q)=>Math.hypot(...p.map((x,i)=>x-q[i]));
  report.maxBladeM=Math.max(report.maxBladeM,...row.node.blade.map((v,i)=>delta(v,m.blade[i])));
  if(calibrate){
    report.maxSiteSkinM=Math.max(report.maxSiteSkinM,m.site.maxVertexTranslationResidualM);
    report.maxSiteAfterWeightsM=Math.max(report.maxSiteAfterWeightsM,m.site.maxAfterWeightResidualM);
    const skin=row.signature.samples.map((v,i)=>delta(v,m.signature.samples[i]));
    const max=Math.max(...skin);
    if(max>report.maxSkinM){
      const i=skin.indexOf(max);
      report.maxSkinM=max;
      report.skinPeak={name,i,node:row.signature.samples[i],shifted:m.signature.samples[i]};
    }
    assert(delta(m.offsetProbe.clean,[1,3,6].map(i=>row.pose.bones[i].p[1]))===0);
  }
  if(shot){
    assert(m.shot?.rect?.length===4);
    assert.equal(evaluate('__ar1Browser.bytes('+JSON.stringify(name)+')'),'fixture');
    report.projectedFrames++;
  }
  report.rows++;
}
for(const r of pack.calibration)check(r.name,r,true,true);
for(const r of pack.transfers)check(r.name,r,true,false);
for(const [name,p] of Object.entries(pack.paths))p.frames.forEach((r,i)=>check(name+'-'+i,r,false,r.shot));
assert(report.maxBladeM<5e-7);
save('node-replay-check.json',report);
console.log(JSON.stringify(report));
assert(report.maxSkinM<5e-7&&report.maxSiteAfterWeightsM<5e-7);
assert.equal(report.thresholdDifferences,0);
