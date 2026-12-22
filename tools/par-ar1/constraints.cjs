const domain=require('./domain.json');
const rad=Math.PI/180;
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const lerp=(a,b,u)=>a+(b-a)*u;
const mix=(a,b,u)=>a.map((x,i)=>lerp(x,b[i],u));
const smooth=u=>{u=clamp(u,0,1);return u*u*(3-2*u);};
const deg=(x)=>x/rad;
const flatDistance=(a,b)=>Math.hypot(a[0]-b[0],a[2]-b[2]);
const round=x=>Math.round(x*1e8)/1e8;
function tools(THREE,api,runs) {
  const V=p=>new THREE.Vector3(...p), Q=q=>new THREE.Quaternion(...q);
  const angle=(a,b)=>deg(Q(a).normalize().angleTo(Q(b).normalize()));
  const slerp=(a,b,u)=>Q(a).slerp(Q(b),u).normalize().toArray();
  const euler=q=>new THREE.Euler().setFromQuaternion(Q(q),'YXZ').toArray().slice(0,3).map(deg);
  const quat=d=>new THREE.Quaternion().setFromEuler(new THREE.Euler(...d.map(v=>v*rad),'YXZ')).toArray();
  const bind=api.bind, names=api.names;
  const guard=runs.early.guard;
  const bones=runs.early.moving.concat(runs.normal.moving,runs.late.moving).map(x=>x.pose.bones);
  bones.push(guard.bones);
  const pelvis=bones[0][0].p.map((_,axis)=>[Math.min(...bones.map(x=>x[0].p[axis])),Math.max(...bones.map(x=>x[0].p[axis]))]);
  const positionLimits=bind.map(({p},i)=>p.map((x,axis)=>{
    if(i===0)return pelvis[axis];
    if(axis===1&&i===1)return [x-.010,x+.010];
    if(axis===1&&i===3)return [x-.022,x];
    if(axis===1&&i===6)return [x-.035,x];
    return [x,x];
  }));
  const support=o=>o.feet.map((f,i)=>f.h>=domain.soleFloor&&f.h<=domain.soleContact?i:null).filter(i=>i!==null);
  const targets=o=>o.feet.map((f,i)=>({p:f.target.slice(),yaw:f.yaw,
    roll:Math.atan2(f.heel[1]-f.toe[1],flatDistance(f.heel,f.toe)), index:i}));
  function constraint(p,o,residual=0) {
    const failures=[], joints=[];
    for(const [i,b] of p.bones.entries()){
      const name=names[i], a=euler(b.q);
      if(a.some((v,k)=>v<domain.degreesYXZ[name][k][0]-1e-5||v>domain.degreesYXZ[name][k][1]+1e-5))joints.push(name);
      if(b.p.some((v,k)=>v<positionLimits[i][k][0]-1e-6||v>positionLimits[i][k][1]+1e-6))failures.push('position:'+name);
      if(b.s.some((v,k)=>Math.abs(v-bind[i].s[k])>1e-7))failures.push('scale:'+name);
    }
    if(joints.length)failures.push('joints');
    const supports=support(o);
    if(!supports.length||o.feet.some(f=>f.h<domain.soleFloor||f.h>domain.soleAirMax))failures.push('sole');
    const pelvis=V(bind[9].p).lerp(V(bind[12].p),.5).applyQuaternion(Q(o.world[0].q))
      .multiplyScalar(p.root.s[1]).add(V(o.world[0].p)).toArray();
    const base=supports.flatMap(i=>[o.feet[i].heel,o.feet[i].toe]);
    const bounds=[0,2].map(k=>[Math.min(...base.map(x=>x[k])),Math.max(...base.map(x=>x[k]))]);
    if(supports.length&&[0,2].some((k,i)=>pelvis[k]<bounds[i][0]-domain.supportSideM||pelvis[k]>bounds[i][1]+domain.supportSideM))failures.push('pelvisSupport');
    if(residual>domain.ikError)failures.push('ik');
    if(o.max>domain.poseLimit)failures.push('mesh');
    if(o.gaze[2]<Math.cos(domain.gazeDeg*rad))failures.push('gaze');
    const {parents,handDistance}=o.gear;
    if(parents.pivot!=='right'||parents.mesh!=='pivot'||!parents.sheath||handDistance>.16)failures.push('gear');
    return {failures,joints,support:supports,pelvis,residual};
  }
  function role(o,p) {
    const g=domain.guide, [base,tip]=o.blade.map(a=>a.map((v,i)=>v-p.hero.p[i]));
    return {
      load:tip[0]<=g.bladeLoadTipMaxX&&tip[2]<g.bladeLoadForwardMaxZ,
      front:base[2]>=g.bladeWindowBaseMinZ&&tip[2]>=g.bladeWindowTipMinZ,
      finish:tip[0]>=g.bladeFinishTipMinX&&tip[1]>=g.bladeFinishTipMinY
    };
  }
  function interpolate(a,b,u) {
    const tx=(x,y)=>({p:mix(x.p,y.p,u),q:slerp(x.q,y.q,u),s:mix(x.s,y.s,u)});
    return {hero:tx(a.hero,b.hero),root:tx(a.root,b.root),bones:a.bones.map((v,i)=>tx(v,b.bones[i])),
      hip:tx(a.hip,b.hip),pivot:tx(a.pivot,b.pivot),mesh:tx(a.mesh,b.mesh),rig:tx(a.rig,b.rig),parents:a.parents};
  }
  function distance(a,b) {
    const joints=a.p.bones.reduce((s,x,i)=>s+angle(x.q,b.p.bones[i].q)**2,0);
    const feet=a.o.feet.reduce((s,x,i)=>s+flatDistance(x.target,b.o.feet[i].target)**2,0);
    return Math.sqrt(joints/15+feet*64**2);
  }
  function measure(p,residual=0,precise=false) {
    api.apply(p);
    const o=api.observation([0,0,0],precise), check=constraint(p,o,residual);
    return {p,o,check,role:role(o,p)};
  }
  return {angle,euler,quat,bind,names,guard,positionLimits,constraint,targets,interpolate,distance,measure};
}
module.exports={domain,clamp,lerp,mix,smooth,flatDistance,round,tools};
