// AR-4：本編の更新の順のまま、第三段（候補）の前後を1コマずつ進めて、表示された姿勢で正式な検査・足・速さを採る。Node の治具と Chromium の本編で同じ物を使う。構えの差し込みはしない。
window.__ar4Flow=(()=>{
  const api=window.__ar1, names=pm.skin.skeleton.bones.map(b=>b.name); let prev=null, foot0=null;
  const ang=(a,b)=>2*Math.acos(Math.min(1,Math.abs(a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3])))*180/Math.PI;
  function look(r,o){ const s=api.snap([P.x,groundH(P.x,P.z),P.z]), f=api.feetInfo(groundH(P.x,P.z)), stop=S.hitstop>0||r.t!=null&&prev?.t===r.t&&prev?.id===r.id; r.parent=s.parents; r.sole=f.map(x=>+x.h.toFixed(4)); r.toe=f.map(x=>x.target.map(v=>+v.toFixed(4)));
    const sh=weaponMesh.getWorldPosition(new THREE.Vector3()).distanceTo(pm.armL.userData.hand.getWorldPosition(new THREE.Vector3())); r.grip=+sh.toFixed(4); r.yaw=[0,1,2].map(i=>{ const v=new THREE.Vector3(0,0,1).applyQuaternion(pm.skin.skeleton.bones[i].getWorldQuaternion(new THREE.Quaternion())); return Math.round((Math.atan2(v.x,v.z)-P.facing)*180/Math.PI); });
    if(prev){ r.dps=Object.fromEntries(names.map((n,i)=>[n,Math.round(ang(prev.s.bones[i].q,s.bones[i].q)/o.dt)]).filter(([,v])=>v>400)); r.step=f.map((x,i)=>+Math.hypot(x.target[0]-prev.f[i][0],x.target[2]-prev.f[i][2]).toFixed(4)); }
    if(o.check){ const m=window.__meshCheck(); r.depth=Object.fromEntries(Object.entries(m).filter(([,v])=>v&&typeof v==='object'&&v.d>0).map(([k,v])=>[k,+v.d.toFixed(5)])); r.max=Math.max(0,...Object.values(r.depth)); r.over=Object.keys(r.depth).filter(k=>r.depth[k]>.012); }
    if(o.pose) r.pose=api.snap(o.base||[0,0,0]); prev={s,f:f.map(x=>x.target),t:r.t,id:r.id}; return r; }
  return {look,reset(){ prev=null; }};
})();
