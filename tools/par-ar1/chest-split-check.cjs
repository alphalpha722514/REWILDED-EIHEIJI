// AR-1（Claude）：mesh-check の胴の分け目 chestRestY だけをゲームの値に合わせ、Node の再生が Chromium と一致するかを見る。
// 使い方：node tools/par-ar1/chest-split-check.cjs --read DATA <chestRestY> <Chromium の metrics.json>
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const force=+process.argv[4], metricsPath=process.argv[5];
const orig=fs.readFileSync;
fs.readFileSync=function(p,...a){ const s=orig.call(fs,p,...a); if(String(p).endsWith(path.join('tools','qa','mesh-check.js'))){ const t=String(s); const before='S={sk,geo,vols,qv,chestRestY};'; if(!t.includes(before)) throw new Error('mesh-check が想定と違う'); return t.replace(before,`S={sk,geo,vols,qv,chestRestY:${force}};`); } return s; };
const {open,argsFor,read,out}=require('./runtime.cjs');
const {data}=argsFor('check-replay.cjs');
const pack=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(out,'replay.json.gz'))));
const M=JSON.parse(orig.call(fs,metricsPath,'utf8'));
const {evaluate,run}=open(data).scenario(.05);
evaluate(`window.renderer={render(){},domElement:{width:1280,height:720,toDataURL(){return 'data:image/jpeg;base64,fixture';}}};F11.hold=true;P.x=6385;P.z=748;groundH=()=>6.5;
  camera.position.fromArray(${JSON.stringify(run.guardCam.p)}).add(new THREE.Vector3(P.x,6.5,P.z));camera.quaternion.fromArray(${JSON.stringify(run.guardCam.q)});
  camera.fov=${run.guardCam.fov};camera.aspect=1280/720;camera.updateProjectionMatrix();HOL.sheath.userData.wglb='sheath';weaponMesh.userData.wglb='nata2';`);
evaluate(read('tools/par-ar1/browser.js'));
const res={chestRestY:force,paths:{}}; let total=0,depthDiff=0,thrDiff=0;
for(const [name,p] of Object.entries(pack.paths)){
  const B=M.paths[name]; let over=0,maxD=0,dd=0,td=0;
  p.frames.forEach((r,i)=>{ const m=evaluate('__ar1Browser.frame('+[name+'-'+i,r.pose,false,false,false].map(v=>JSON.stringify(v)).join(',')+')');
    let mx=0; for(const [k,v] of Object.entries(m.mesh)){ if(v.d===undefined) continue; mx=Math.max(mx,v.d); const b=B[i].mesh[k]; if(b.d!==v.d) dd++; if((b.d>.012)!==(v.d>.012)) td++; }
    if(mx>.012) over++; maxD=Math.max(maxD,mx); total++; });
  depthDiff+=dd; thrDiff+=td; res.paths[name]={frames:p.frames.length,over,maxCm:+(maxD*100).toFixed(1),depthDiffVsChromium:dd,thresholdDiffVsChromium:td};
}
res.total=total; res.depthDiff=depthDiff; res.thresholdDiff=thrDiff;
console.log(JSON.stringify(res,null,1));
