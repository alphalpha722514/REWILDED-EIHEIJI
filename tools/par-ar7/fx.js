// AR-7：第三段だけの命中の演出・命中で止まる長さ・集団戦の威力の、研究用の部品。1つずつ入れ切りできる。鍛えた鉈（nata2）の第三段だけに効く。本編のファイルは変えない。
// __ar7Fx.set({fx,stop,bal})
//   fx:true＝命中の演出（①刃先が当たりの窓の中で実際に通る向き（0.125→0.20秒）にそろえた短い命中の印 ②第三段専用の低めの打撃音 ③敵の体の揺れを大きく（見た目だけ。よろけ・行動不能の時間は変えない） ④顔の前に飛ぶ黒い縁の破片を出さない）。false＝今のまま
//   stop:true＝命中で止まる時間を 0.05 → 0.0667秒（60Hz の約1コマ）。1回の振りの、最初に当たったコマだけ。空振りでは止まらない。何体に当たっても延びるのは1回分だけ
//   bal:'B'＝1回の振りで、命中した順の4体目から威力 0.7倍（暫定）。当たり判定・刃・命中の音と印は変えない。'A'＝今のまま
window.__ar7Fx=(()=>{ "use strict"; const V3=THREE.Vector3, O={damageEnemy,sweepHits,spawnParticles,nataHitSound,updateCamera}; let opt={fx:false,stop:false,bal:'A'}, mark=null, log=[], quiet=false, manual=false; // manual＝測定の道具がコマを進める時（本編の描画の時計では進めない）
  const EXTRA=1/60, isN3=()=>{ const a=P.atk; return a&&a.id==='N3'&&P.weapon==='nata2'&&window.__ar7Live?.state().phase==='n3'; };
  // 第三段の打撃音：採用済みの案C と同じ層の作りで、低く・厚みを長く・短い低い芯を1つ足す
  NATA_SND.C3=Object.assign({},NATA_SND.C,{hit(w=1,multi=false){ w*=this.ht; const p=.82+(FX_RNG()-.5)*.06;
    noiseF(.014,.30*w,'bandpass',5200*p,2000*p,.9,.0006); noiseF(.055,.56*w,'bandpass',1050*p,480*p,1.6,.0008,.005,master,nataCorePulses); if(multi) return;
    noiseF(.055,.28*w,'bandpass',460*p,300*p,1.2,.002,.003); noiseF(.075,.72*w,'lowpass',210*p,105*p,.9,.002,.003); toneE(118*p,58*p,.11,'sine',.20*w,.003,.004); noiseF(.09,.12*w,'lowpass',1000*p,380*p,.7,.002,.018); }});
  nataHitSound=(heavy=false)=>{ if(heavy||!opt.fx||!isN3()||!AC) return O.nataHitSound(heavy); const now=AC.currentTime, multi=now-nataHitT<.03||!!P.atk.ar7snd; P.atk.ar7snd=true; nataHitT=now; /* 低い芯は1回の振りで最初の1回だけ。2体目からは短い音 */ NATA_SND.C3.hit(multi?.5:1,multi); };
  // 命中の印：細いひし形の光を1本。刃の動く向き・刃が敵に触れた所（敵の中心と刃の間）。主人公の陰でも見えるように手前に描く。実時間 0.10秒で消える（止まっている間も進む）
  function make(){ const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute([-.5,0,0, .08,.06,0, .5,0,0, .08,-.06,0],3)); g.setAttribute('color',new THREE.Float32BufferAttribute([0,0,0, 1,.97,.88, 0,0,0, 1,.97,.88],3)); g.setIndex([0,1,3,1,2,3]); const m=new THREE.MeshBasicMaterial({vertexColors:true,transparent:true,opacity:0,blending:THREE.AdditiveBlending,depthWrite:false,depthTest:false,side:THREE.DoubleSide}); const pool=[0,1,2].map(()=>{ const x=new THREE.Mesh(g,m.clone()); x.visible=false; x.frustumCulled=false; x.renderOrder=5; x.userData.ar7=true; scene.add(x); return {m:x,t:0,p:new V3(),d:new V3(),k:1}; }); return {pool,i:0}; }
  function put(p,d,k){ mark??=typeof withFxRandom==='function'?withFxRandom(make):make(); /* 模型の番号作りが乱数を使うので、戦闘の乱数と分ける */ const q=mark.pool[mark.i++%3]; q.p.copy(p); q.d.copy(d).normalize(); q.t=.10; q.k=k; q.m.visible=true; draw(q); }
  function draw(q){ const u=1-q.t/.10, m=q.m, cq=camera.quaternion; m.position.copy(q.p).addScaledVector(new V3().copy(camera.position).sub(q.p).normalize(),.08); m.quaternion.copy(cq); const s=q.d.clone().applyQuaternion(cq.clone().invert()); m.rotateZ(Math.atan2(s.y,s.x)); const L=(1.05+.5*Math.sin(Math.min(1,u*1.6)*Math.PI/2))*q.k; m.scale.set(L,L*(1-.6*u),1); m.material.opacity=u<.3?1:1-(u-.3)/.7; }
  const step=dt=>{ if(mark) for(const q of mark.pool) if(q.t>0){ q.t-=dt; if(q.t<=0){ q.t=0; q.m.visible=false; } else draw(q); } }; // 本編は updateCamera に、命中で止まっている間も進む実時間を渡す
  updateCamera=(dt,...x)=>{ const r=O.updateCamera(dt,...x); if(!manual) step(dt); return r; }; if(window.__ar7Camera){ const c=window.__ar7Camera; window.__ar7Camera=(dt,...x)=>{ const r=c(dt,...x); step(dt); return r; }; } // 後ろの行は測定の道具用
  spawnParticles=(...a)=>quiet?undefined:O.spawnParticles(...a);
  damageEnemy=(e,dmg,kind,ang,info)=>{ const a=P.atk; if(!isN3()||!info||info.mv!==a.mv||info.sz) return O.damageEnemy(e,dmg,kind,ang,info); const n=(a.ar7n||0)+1, cut=opt.bal==='B'&&n>3?.7:1, hp=e.hp; quiet=!!opt.fx; let r; try{ r=O.damageEnemy(e,dmg*cut,kind,ang,info); }finally{ quiet=false; } if(hp-e.hp>0) a.ar7n=n; /* ダメージが入った敵だけを数える */ log.push({n,cut,hp:hp-e.hp,t:+(a.t*a.sp).toFixed(4)}); if(log.length>200) log.shift();
    if(opt.fx&&e.h36){ const big=e.type==='bear'||e.type==='boss', k=15*(big?.35:1), f=P.facing; e.h36.vx+=(Math.sin(f)*.6+Math.cos(f)*.8)*k; e.h36.vz+=(Math.cos(f)*.6-Math.sin(f)*.8)*k; } return r; }; // 刃の抜ける向き（奥＋体の左）へ揺れる
  sweepHits=(a,t0,t1,cb)=>{ if(a.id!=='N3'||!isN3()||a!==P.atk) return O.sweepHits(a,t0,t1,cb); let hit=false; O.sweepHits(a,t0,t1,(e,x,y,z)=>{ const s0=S.hitstop; cb(e,x,y,z); hit=true;
      if(opt.fx){ const tip=u=>swingPts(a,u/a.sp,[0,0,0,0].map(()=>new V3()))[2].clone(), dir=tip(.20).sub(tip(.125)); if(dir.lengthSq()<1e-6) dir.set(Math.cos(P.facing),.5,-Math.sin(P.facing)); const p=new V3(e.x,y,e.z).lerp(new V3(x,y,z),.5); put(p,dir,e.type==='weasel'?.8:e.type==='bear'?1.25:1); } });
    if(hit&&opt.stop&&!a.ar7stop){ a.ar7stop=true; S.hitstop=Math.max(S.hitstop,.05+EXTRA); } }; // 最初に当たったコマだけ
  return {set(o={}){ opt={fx:false,stop:false,bal:'A',...o}; log=[]; if(mark) for(const q of mark.pool){ q.t=0; q.m.visible=false; } },opt:()=>opt,log:()=>log,manual:f=>{ manual=f; },marks:()=>mark?mark.pool.filter(q=>q.t>0).length:0};
})();
