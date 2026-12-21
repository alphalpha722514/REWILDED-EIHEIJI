// 比較用のページ内だけで使う。f11Sim で実際の N1 → D → 旧 N3 を進める。
window.__n3Capture=(()=>{
  let foe, site, design, fps, entry, frame, mode, events, endpoint, imageCache;
  const liveCamera=updateCamera, V=(...p)=>new THREE.Vector3(...p);
  const views={front:[0,1],side:[1,0],back:[0,-1]};
  const need=(x,message)=>{if(!x) throw Error(message);};
  const ft=()=>[Math.sin(site.facing),Math.cos(site.facing)];
  function placeFoe(){
    const [fx,fz]=ft(), d=design.scenario.distance, x=design.scenario.targetX;
    foe.x=(design.scenario.follow?P.x:site.x)+fx*d+fz*x;
    foe.z=(design.scenario.follow?P.z:site.z)+fz*d-fx*x;
  }
  function step(){
    placeFoe();
    f11Sim(1/fps);
    liveCamera(1/fps);
    frame++;
  }
  async function start(settings,measurementHz){
    need(THREE.REVISION==='128','three.js r128 が必要です');
    need(PAR.on&&PAR.n1&&PAR_BODYE.on&&PAR_BODYE.v>=1&&CAM_CMP.yawOff===25&&CAM_FIX.on,
      '採用済みの初段、右後方25度、またはカメラの安定化が既定と違います');
    need(PAR_N2.v===0&&!ATK_PROTO.move,'本編の既定値を照合できません');
    design=settings;
    fps=measurementHz||settings.fps;
    entry=null;frame=0;endpoint={};imageCache={};events=[];
    F11.hold=true;
    updateCamera=dt=>{if(!F11.hold)liveCamera(dt);};
    startNew();
    dlgQueue.length=0;
    dlgOnEnd=null;
    nextDialog();
    const t=P3F_SITE.tower;
    site={x:t.x+2,z:t.z-24,facing:Math.PI/2};
    need(await regionTravel('kamishihi',site,{force:true}), '上志比を読み込めません');
    need(S.mode==='playing','戦闘の開始状態を作れません');
    prog.arms.nata2=WEAPONS.nata2.maxDur;
    equipArm('nata2');
    await Promise.all([wglbFile('normalNata'),wglbFile('sheath')]);
    need(pm.classic&&pm.skin&&weaponMesh?.userData.wglb==='nata2'&&
      HOL.sheath?.visible&&HOL.sheath.userData.wglb==='sheath','初期服・鉈・鞘のモデルが揃いません');
    Object.assign(PAR_N2,settings.baseline);
    mode={...PAR_N2,cameraYaw:CAM_CMP.yawOff,camFix:{...CAM_FIX},move:ATK_PROTO.move,
      n1:{...PAR_BODYE},slash:PAR_SLASH.v,sound:{...ATK_SND}};
    S.slowmo=S.hitstop=S.shake=0;
    window.__meshC=.012;
    for(const e of enemies.slice()) if(!e.removed&&Math.hypot(e.x-P.x,e.z-P.z)<25) removeEnemy(e);
    foe=spawnEnemy('monkey',site.x+1.9,site.z,'duel',{aggro:true});
    foe.rot=site.facing+Math.PI;
    foe.hp=foe.maxHp=9999;
    setState(foe,'stun');
    foe.stunT=99;
    setCam(site.facing);
    for(let i=0;i<fps;i++) step();
    P.st=100;
    P.lastMv=P.buffer=null;
    P.lastMvEnd=-9;
    const oldDamage=damageEnemy;
    damageEnemy=(...args)=>{
      const hp=foe.hp, result=oldDamage(...args);
      if(args[0]===foe)events.push({type:'hit',frame:frame+1,id:P.atk?.id,t:P.atk?.t,
        rawDamage:args[1],hpLoss:hp-foe.hp,state:foe.state,poise:foe.poise,flash:foe.flash});
      return result;
    };
    const oldSfx=sfx;
    sfx=(name,...args)=>{
      if(P.atk&&/swing|hit|stomp/i.test(name)) events.push({type:'sound',name,frame:frame+1,id:P.atk.id,t:P.atk.t});
      return oldSfx(name,...args);
    };
    frame=0;
    tryAttack('light',site.facing);
    need(P.atk?.id==='N1','第一段の入力が通りません');
  }

  function cameras() {
    const [fx,fz]=ft(), fw=V(fx,0,fz), right=V(-fz,0,fx);
    const center=V(P.x,groundH(P.x,P.z),P.z).addScaledVector(fw,.06);
    const game=camera.clone();
    game.updateMatrixWorld(true);
    const all={game};
    for(const [view,[x,z]] of Object.entries(views)){
      const c=game.clone();
      c.position.copy(center).addScaledVector(right,3.9*x).addScaledVector(fw,3.9*z);
      c.position.y+=1.12;
      c.lookAt(center.clone().add(V(0,.89,0)));
      c.fov=40;
      c.updateProjectionMatrix();
      c.updateMatrixWorld(true);
      all[view]=c;
    }
    return all;
  }
  function png(view,c){
    const hidden=[SLF.mesh,SLF.xray,SLF.gh?.mesh,SLF.gh?.xray,SLF.acc?.g,SLASH.mesh,foe.ind,foe.stars,
      ...parts.map(p=>p.m)];
    if(view!=='game') hidden.push(foe.m.g);
    const saved=new Map(hidden.filter(Boolean).map(o=>[o,o.visible]));
    try{
      for(const o of saved.keys())o.visible=false;
      renderer.render(scene,c);
      return renderer.domElement.toDataURL('image/png').split(',')[1];
    }finally{
      for(const [o,visible] of saved)o.visible=visible;
    }
  }
  function shot(id,labels){
    const c=cameras(), samples={};
    imageCache[id]={};
    for(const variant of ['old','A','B']){
      const key=variant==='old'?null:design[variant][id];
      samples[labels[variant]]=window.__n3Pose.withPose(key,entry,()=>{
        const measurement=window.__n3Measure.scan(true,c);
        const snapshot=window.__n3Measure.snapshot();
        imageCache[id][labels[variant]]=Object.fromEntries(Object.entries(c).map(([v,cam])=>[v,png(v,cam)]));
        return {measurement,snapshot};
      });
    }
    endpoint[id]={samples:Object.fromEntries(Object.entries(samples).map(([label,{snapshot}])=>[label,snapshot]))};
    return {frame, camera:Object.fromEntries(Object.entries(c).map(([v,cam])=>[v,{
      p:cam.position.toArray(),q:cam.quaternion.toArray(),fov:cam.fov
    }])),samples};
  }
  function run(pressAt,labels) {
    let second=false,third=false,end=null;
    const rows=[],samples={};
    const scan=(tag,measured=false)=>rows.push({frame,tag,...window.__n3Measure.scan(measured)});
    scan('N1');
    while(frame<Math.ceil(2*fps)){
      if(!second&&P.atk?.id==='N1'&&P.atk.t>=.10-1e-9){
        tryAttack('light',site.facing);
        second=true;
      }
      if(!third&&P.atk?.id==='N2'&&P.atk.t>=pressAt-1e-9){
        tryAttack('light',site.facing);
        scan('pressN3');
        third=true;
      }
      const prev=P.atk, prevD=prev?.id==='N2'&&third?window.__n3Measure.snapshot():null;
      step();
      const a=P.atk;
      if(a?.id==='N2')need(pm.par93?.b97?.n2===P2_SET[12],'D が描画されていません');
      const checkMesh=!labels&&(prev?.id==='N3'||a?.id==='N3'||end!==null);
      scan('step',checkMesh?'grid':false);
      if(a?.id==='N3'&&prev?.id==='N2'){
        entry={...prevD,start:[P.x,groundH(P.x,P.z),P.z]};
        if(labels)samples.P0=shot('P0',labels);
      }
      if(a?.id==='N3'&&labels){
        for(const pose of design.poses){
          if(pose.id==='P0'||pose.id==='P4'||samples[pose.id])continue;
          const reached=pose.event==='firstHitstop'?S.hitstop>0&&a.landed:
            Math.abs(a.t-pose.seconds)<1e-7;
          if(reached)samples[pose.id]=shot(pose.id,labels);
        }
      }
      if(prev?.id==='N3'&&a!==prev)end=S.time;
      if(end!==null&&S.time-end>=design.poses.at(-1).afterEndSeconds-1e-8){
        if(labels)samples.P4=shot('P4',labels);
        break;
      }
    }
    need(entry&&end!==null,'第三段の接続または終了が取得できません');
    if(labels){
      need(design.poses.every(p=>samples[p.id]),'主要ポーズ不足。第三段が命中する条件と撮影時刻を確認してください');
      need(samples.P1.frame<samples.P2.frame&&samples.P2.frame<samples.P2b.frame,
        '命中停止が P1〜P2b の想定区間から外れました');
    }
    return {rows,events,mode,fps,samples};
  }

  function interpolate(poses,labels) {
    const rows={};
    for(const label of [labels.A,labels.B]){
      rows[label]=[];
      for(let i=1;i<design.poses.length;i++){
        const from=poses[design.poses[i-1].id], to=poses[design.poses[i].id];
        const a=from.samples[label].measurement,b=to.samples[label].measurement;
        const steps=Math.max(1,Math.ceil((b.simSeconds-a.simSeconds)*120-1e-7));
        for(let k=0;k<=steps;k++){
          const u=k/steps;
          rows[label].push(window.__n3Pose.between(
            endpoint[design.poses[i-1].id].samples[label],
            endpoint[design.poses[i].id].samples[label],u,()=>{
            const m=window.__n3Measure.motion();
            return {seconds:a.simSeconds+u*(b.simSeconds-a.simSeconds),...m};
          }));
        }
      }
    }
    return rows;
  }
  function takeImage(pose,label,view){
    const images=imageCache[pose][label], result=images[view];
    need(result,'撮影した画像がありません');
    delete images[view];
    return result;
  }
  return {start,run,interpolate,takeImage};
})();
