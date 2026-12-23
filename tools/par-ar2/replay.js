// AR-2：Node が作った姿勢を絶対値で入れ、正式な検査と診断を測る（姿勢は作り直さない）。
window.__ar2Replay=poses=>poses.map(p=>{
  const gap=(a,b)=>typeof a==='number'&&typeof b==='number'?Math.abs(a-b):a&&typeof a==='object'&&b&&Object.keys(a).length===Object.keys(b).length?Math.max(0,...Object.keys(a).map(k=>gap(a[k],b[k]))):a===b?0:1e9;
  const clock=[S.time,F11.hold]; __ar1.apply(p); const o=__ar1.observation([0,0,0],false), s=__ar2.state(), d=__ar2.detail(s,o.mesh);
  return {official:o.mesh,max:o.max,feet:o.feet,gaze:o.gaze,parents:o.gear.parents,handDistance:o.gear.handDistance,detail:d,deep:o.max>.012?__ar2.deep(s,o.mesh):{},poseGap:gap(__ar1.snap(),p),held:F11.hold===true&&S.time===clock[0]};
});
