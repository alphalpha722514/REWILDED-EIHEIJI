// 現行ゲームの骨で両 GLB の全42コマを検査。構え補正が残った状態も直接作る。
const assert=require('node:assert/strict');
const {open,argsFor,json,out,save}=require('./runtime.cjs');
const {data}=argsFor('roundtrip-game.cjs');
const {THREE,scenario}=open(data);
const {api,run}=scenario(.05);
const frames=json(out,'roundtrip.json');
const report={names:frames.names,frames:{},fps:60, offsetsM:[.010,-.022,-.035]};
for(const clip of ['multikey','lockey']){
  let maxMm=0,localMaxM=0,scaleMax=0,afterDoubleAttemptM=0,largestDirtyMm=0;
  for(const f of Object.values(frames[clip])){
    const pose=structuredClone(run.guard);
    pose.bones.forEach((b,i)=>{
      const k=frames.names[i];b.q=f.q[k];b.p=f.p[k];
    });
    api.apply(pose);
    const before=api.calibrationSignature();
    const dirty=api.addDiagnosticOffsets();
    largestDirtyMm=Math.max(largestDirtyMm,...dirty.map((v,i)=>Math.abs(v-before.bones[[1,3,6][i]].p[1])*1000));
    api.apply(pose);
    const after=api.calibrationSignature(), o=api.observation();
    const vector=p=>new THREE.Vector3(...p);
    const quat=q=>new THREE.Quaternion(...q);
    const inverseBody=quat(o.world[0].q).invert(), body=vector(o.world[0].p);
    for(const [i,b] of o.world.entries()){
      const k=frames.names[i], rel=vector(b.p).sub(body).applyQuaternion(inverseBody).divideScalar(pose.root.s[1]);
      maxMm=Math.max(maxMm,rel.distanceTo(vector(f.rel[k]))*1000);
      localMaxM=Math.max(localMaxM,vector(after.bones[i].p).distanceTo(vector(f.p[k])));
      scaleMax=Math.max(scaleMax,vector(after.bones[i].s).distanceTo(vector(f.s[k])));
    }
    for(const [i,p] of before.samples.entries()){
      afterDoubleAttemptM=Math.max(afterDoubleAttemptM,vector(p).distanceTo(vector(after.samples[i])));
    }
  }
  report.frames[clip]={count:21,maxMm,localMaxM,scaleMax,afterDoubleAttemptM,largestDirtyMm};
  assert(maxMm<.0005&&localMaxM<1e-8&&scaleMax<1e-8&&afterDoubleAttemptM===0);
}
save('game-calibration.json',report);
console.log(JSON.stringify(report));
