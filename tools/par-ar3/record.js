// AR-3：本編の更新（f11Sim）をそのまま流して、攻撃の前後の姿勢・足・時計を1コマずつ採る。姿勢や時計は書き換えない。
window.__ar3Record=(()=>{
  const api=window.__ar1, clock=a=>a&&({id:a.id,t:a.t,sp:a.sp,dur:a.dur,a0:a.a0,a1:a.a1,chain:a.chainT});
  let hz=60; const step=()=>{ f11Sim(1/hz); updateCamera(1/hz); };
  // 候補の終わりの足と姿勢を、本編の右手の姿勢の仕組み（parRig）に渡す。第三段が右手の仕組みに入った時の引き継ぎの代わり。at:'N1'＝次の攻撃が始まる瞬間、at:'end'＝攻撃が終わる瞬間（本編の p97Blend で移動へ混ぜる）
  function hand(rig){ const s=pm.par93=withFxRandom(()=>parRig(pm)); s.guard=1; s.pace=0; s.px=P.x; s.pz=P.z; s.feet=rig.feet.map(f=>{ const toe=new THREE.Vector3(...f.toe); return {toe,from:toe.clone(),goal:toe.clone(),yaw:f.yaw,fromYaw:f.yaw}; });
    if(rig.bones){ const names=pm.skin.skeleton.bones; s.b97blend={t:0,bones:s.bones.map(({bone})=>{ const b=rig.bones[names.indexOf(bone)]; return {p:new THREE.Vector3(...b.p),q:new THREE.Quaternion(...b.q)}; })}; } }
  function row(){ const s=pm.par93, b=s?.b97; return {time:S.time,clock:clock(P.atk),stop:S.hitstop,p:[P.x,P.z,P.facing],pose:api.snap(),feet:api.feetInfo(0).map(f=>({target:f.target,h:f.h,yaw:f.yaw})),
    par:s?{guard:s.guard,tail:b?.tail??null,b97t:b?.t??null,b97id:b?.a.id??null,blend:s.b97blend?s.b97blend.t:null,plan:s.feet.map(f=>({toe:f.toe.toArray(),yaw:f.yaw,roll:f.roll||0}))}:null}; }
  // AR-1 の acquire と同じ始め方（60コマ落ち着かせてから第一段）。presses：[{after:'N1',t:.10}, …]。move：{after:秒（最後の攻撃が終わってから）,x,z} で移動の入力。foe：[x,z]
  function run({presses=[],frames=120,foe=null,move=null,rig=null,rate=60}){
    if(foe){ enemies[0].x=foe[0]; enemies[0].z=foe[1]; }
    for(let i=0;i<60;i++) step();
    hz=rate; const start=row(), rows=[], q=presses.slice(), starts=[], original=startAttack, finish=endAttack; let ended=0;
    if(rig?.at==='end') endAttack=a=>{ finish(a); if(a.id==='N3') hand(rig); }; // 攻撃が終わる更新の中で渡す（同じコマの描画から使われる）
    startAttack=(...a)=>{ const prev=clock(P.atk), ok=original(...a); if(ok&&rig?.at==='N1'&&prev?.id==='N3') hand(rig); if(ok) starts.push({id:P.atk.id,from:prev,frame:rows.length}); return ok; };
    try{ tryAttack('light',0); for(let i=0;i<frames;i++){ const a=P.atk; if(q.length&&a&&a.id===q[0].after&&a.t>=q[0].t-1e-8){ tryAttack('light',0); q.shift(); }
      if(!a) ended++; if(move&&!a&&ended>move.after*hz) inputWorld=()=>({x:move.x,z:move.z,mag:move.mag??1}); step(); rows.push(row()); } }finally{ startAttack=original; endAttack=finish; }
    return {start,rows,starts,left:q.length};
  }
  return {run,row};
})();
