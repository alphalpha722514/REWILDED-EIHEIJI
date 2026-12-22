// 比較用のページ／VM 内だけで使う。攻撃と描画の更新順は本体のまま。
window.__n3f = (() => {
  const V = a => new THREE.Vector3(...a);
  const vec = () => new THREE.Vector3();
  const q = () => new THREE.Quaternion();
  const world = o => o.getWorldPosition(vec());
  const rotation = o => o.getWorldQuaternion(q());
  const transform = o => ({p:world(o).toArray(), q:rotation(o).toArray()});
  const local = o => ({p:o.position.toArray(), q:o.quaternion.toArray(), s:o.scale.toArray()});
  const M = () => window.__n3Measure;
  const clock = a => a ? {id:a.id,t:a.t,rootY:a.rootY??null,fwdOff:a.fwdOff??null} : null;
  const eps = 1e-8;
  const now = () => ({seconds:S.time, attack:clock(P.atk), x:P.x, z:P.z, facing:P.facing,
    hitstop:S.hitstop, slowmo:S.slowmo??0, dur:P.dur, st:P.st, last:P.lastMv??null,
    lastEnd:P.lastMvEnd, buffer:P.buffer??null, hits:P.atk?.hit.size??0, aim:P.atk?.aimAngle??null});

  function gear(){
    const hand=pm.armL.userData.hand;
    return {right:weaponMesh.parent===weaponPivot&&weaponPivot.parent===hand,
      bladeParent:weaponMesh.parent===weaponRig?'rig':'pivot',
      pivotParent:weaponPivot.parent?.name,
      weapon:{...transform(weaponMesh), inRight:hand.worldToLocal(world(weaponMesh)).toArray(),
        rotationInRight:rotation(hand).invert().multiply(rotation(weaponMesh)).toArray()},
      sheath:{...transform(HOL.sheath),local:local(HOL.hip),modelLocal:local(HOL.sheath),
        parent:HOL.hip.parent?.name, onWaist:HOL.hip.parent===pm.body}};
  }
  function lineGap(display, hit){
    const [a,b]=display.map(V), [c,d]=hit.map(V);
    const direction=b.clone().sub(a), reference=d.clone().sub(c);
    // 線分への距離は凸なので、有向の最大は両端点のどちらかにある。
    const distances=(p,r,s)=>[p,r].map(x=>x.distanceTo(s.closestPointToPoint(x,true,vec())));
    const hd=Math.max(...distances(a,b,new THREE.Line3(c,d)),...distances(c,d,new THREE.Line3(a,b)));
    return {rootM:a.distanceTo(c), tipM:b.distanceTo(d),
      angleDeg:THREE.MathUtils.radToDeg(direction.angleTo(reference)), hausdorffM:hd};
  }
  function sample(mesh, detail=false, cams=null){
    const row=M().scan(detail?true:(mesh?'grid':false),cams);
    const left=pm.armR, fore=left.userData.fore, hand=left.userData.hand;
    const torso=pm.chest, shoulder=world(left), elbow=world(fore), wrist=world(hand);
    const up=elbow.clone().sub(shoulder), low=wrist.clone().sub(elbow), plane=up.cross(low);
    const shoulders=[pm.armL,left].map(b=>transform(b));
    const feet=pm.legs.map((leg,i)=>{
      const foot=leg.userData.shin.children[0], points=row.feet[i];
      const support=points.map(({clearance})=>Math.abs(clearance)<=.02);
      return {points,support,q:rotation(foot).toArray()};
    });
    const out={blade:row.visibleBladeWorld, gear:gear(), feet, shoulders, chest:transform(torso),
      body:transform(pm.body), head:transform(pm.head), joints:Object.fromEntries(
        Object.entries(row.joints).map(([k,v])=>[k,{p:v.p,q:v.q,s:v.s}])),
      left:{chestLocal:[shoulder,elbow,wrist].map(p=>torso.worldToLocal(p.clone()).toArray()),
        wristM:shoulder.distanceTo(wrist), bendDeg:row.arms.left.bendDeg,
        plane:plane.lengthSq()>1e-12?plane.normalize().toArray():null,
        wristGearM:world(weaponMesh).distanceTo(wrist)},
      mesh:row.mesh, distanceM:row.distanceM, views:row.views,
      postQuery:row.hitBlade===null?null:{clock:row.t,rootY:row.rootY,fwdOff:row.fwdOff,
        world:swingPts(P.atk,P.atk.t).slice(1,3).map(v=>v.toArray()), gap:row.gap, wtipGap:row.wtipGap}};
    return out;
  }
  function snapshot(){
    return {...M().snapshot(), yaw:pm.g.quaternion.toArray(), equip:gear()};
  }
  function setYaw(s,read){
    const saved=pm.g.quaternion.clone();
    try{ pm.g.quaternion.fromArray(s); return read(); }
    finally{ pm.g.quaternion.copy(saved); pm.g.updateMatrixWorld(true); }
  }
  function reachData(entry){
    const right=pm.armL, hand=right.userData.hand, fore=right.userData.fore;
    const endpoints=entry.blade.map(p=>hand.worldToLocal(V(p)));
    const root=endpoints[0], axis=endpoints[1].clone().sub(root).normalize();
    const offset=root.clone().negate(), dot=offset.dot(axis), scale=hand.getWorldScale(vec()).x;
    const bones=[[right,fore],[fore,hand]].map(([joint,child])=>joint.getWorldScale(vec()).x*child.position.length());
    return {axialM:dot*scale, radialM:offset.addScaledVector(axis,-dot).length()*scale, bonesM:bones};
  }
  function reach(hit, ref, geometry, shoulder){
    const [p,t]=hit.map(V), axis=t.sub(p).normalize();
    const {axialM,radialM,bonesM}=geometry;
    const delta=V(shoulder).sub(p.clone().addScaledVector(axis,axialM));
    const z=delta.dot(axis), r=delta.addScaledVector(axis,-z).length();
    const min=Math.hypot(z,r-radialM), max=Math.hypot(z,r+radialM);
    // 最も都合のよいロールを許した下界。刃元の許容移動と軸角誤差も緩く見積もる。
    const slack=ref.rootM+2*Math.hypot(axialM,radialM)*Math.sin(ref.angleDeg*Math.PI/360);
    return {exactMinM:min,exactMaxM:max,exactAxisNoReachM:Math.max(0,min-bonesM[0]-bonesM[1]),
      bestCaseExcessM:Math.max(0,min-slack-bonesM[0]-bonesM[1])};
  }
  function rules(){
    const speeds=typeof WSPD==='undefined'?null:{...WSPD};
    return {move:{...MOVES.N3}, speeds, poise:typeof WPOISE==='undefined'?null:{...WPOISE},
      bufferSeconds:BUF_T, thickness:SHAPE_T.slash, windowExtra:.02, stopLight:.05,
      travelPrototype:!!ATK_PROTO.move, aim:typeof AIM_AST==='undefined'?null:{...AIM_AST},
      D:{...PAR_N2}, three:THREE.REVISION};
  }
  function cameras(){
    const origin=new THREE.Vector3(P.x,groundH(P.x,P.z),P.z);
    const game=camera.clone();
    game.updateMatrixWorld(true);
    const all={game};
    const angle={front:0,side:-90,back:180,right25:205};
    for(const [name,deg] of Object.entries(angle)){
      const c=game.clone(), a=P.facing+deg*Math.PI/180;
      c.position.copy(origin).add(new THREE.Vector3(3.9*Math.sin(a),1.12,3.9*Math.cos(a)));
      c.lookAt(origin.clone().add(new THREE.Vector3(0,1.03,0)));
      c.fov=44;
      c.updateProjectionMatrix();
      c.updateMatrixWorld(true);
      all[name]=c;
    }
    return all;
  }
  let images={};
  function png(view,c,foe){
    const hidden=view==='game'?[]:[foe.m.g,SLF.mesh,SLF.xray,SLF.gh?.mesh,SLF.gh?.xray,
      SLF.acc?.g,SLASH.mesh,trail2,...parts.map(p=>p.m)].filter(Boolean);
    const visibility=hidden.map(o=>o.visible);
    try{
      for(const o of hidden)o.visible=false;
      renderer.render(scene,c);
      return renderer.domElement.toDataURL('image/png').split(',')[1];
    }finally{ hidden.forEach((o,i)=>{o.visible=visibility[i];}); }
  }
  function run(design, spec, driver){
    const foe=driver.foe, suite=driver.shots, variants=['A','B'];
    const {pressAt, dt}=spec;
    const events=[], frames=[], sweeps=[], substeps=[], keys={}, captured={old:[],A:[],B:[]};
    const original={sweepHits,swingPts,damageEnemy,animatePlayer,parLeave,placeRig,updatePlayer,startAttack,endAttack,sfx};
    let raw=0, wall=0, update=0, order=0, active, sweep, entry, start, end, lastN2, geometry, dEntry;
    let previousPaint, framePaint, activeId, lastDClock, reachedD=false;
    const event=(kind,data={})=>events.push({kind,raw,wall,update,order:++order,...now(),...data});
    const symmetry=[];
    images={};
    function boundary(kind){ event(kind,{gear:gear(), pose:snapshot()}); }
    function reached(){
      return (P.atk?.id==='N3'||(end!==undefined&&S.time-end<.55));
    }
    function press(tag,aim){
      event(tag,{inputAim:aim});
      tryAttack('light',aim);
      event('inputResult',{input:tag});
    }
    function frameKey(name,reason,withVariant){
      const cams=suite ? cameras() : null, m={raw,wall,seconds:S.time,attack:clock(P.atk),reason,samples:{}};
      if(cams)m.cameras=Object.fromEntries(Object.entries(cams).map(([v,c])=>[v,{...transform(c),fov:c.fov}]));
      if(spec.polygons)m.polygons={};
      const save=(variant)=>{
        const visual=sample(!spec.noMesh,!!suite||spec.detail,cams);
        m.samples[variant]=visual;
        if(spec.polygons)m.polygons[variant]=M().polygons();
        captured[variant].push({name,seconds:S.time,wall,state:snapshot()});
        if(cams){
          images[name]??={};
          images[name][variant]=Object.fromEntries(Object.entries(cams).map(([v,c])=>[v,png(v,c,foe)]));
        }
      };
      const before=JSON.stringify({state:now(),pose:snapshot()});
      save('old');
      if(withVariant)for(const v of variants){
        const read=()=>window.__n3Pose.withPose(design[v][name],entry,()=>save(v));
        if(name==='P0')setYaw(entry.yaw,read); else read();
      }
      symmetry.push(before===JSON.stringify({state:now(),pose:snapshot()}));
      keys[name]=m;
    }
    startAttack=(kind,aim)=>{
      const prev=clock(P.atk);
      if(prev?.id==='N2')lastDClock=prev.t;
      const ok=original.startAttack(kind,aim);
      if(ok)event('start',{from:prev, previousDClock:lastDClock, aim});
      return ok;
    };
    endAttack=a=>{ event('end',{ended:clock(a)});return original.endAttack(a); };
    sweepHits=(a,lo,hi,cb)=>{
      const row={raw,update,order:++order,wall,seconds:S.time,attack:clock(a),lo,hi,player:[P.x,P.z],
        facing:P.facing, target:{x:foe.x,z:foe.z,r:foe.r,type:foe.type,state:foe.state},samples:[],contacts:[]};
      if(!active||!['N2','N3'].includes(a.id)) return original.sweepHits(a,lo,hi,cb);
      sweeps.push(row);
      sweep=row;
      try{
        return original.sweepHits(a,lo,hi,(enemy,x,y,z)=>{
          const contact={order:++order,sample:row.samples.length-1,point:[x,y,z],targetId:enemy.id,clock:a.t};
          if(a.id==='N3')active.hitN3=true;
          row.contacts.push(contact);
          row.contact=contact;
          try{return cb(enemy,x,y,z);}finally{delete row.contact;}
        });
      }finally{
        sweep=null;
        if(a.id==='N3'&&!row.samples.length){
          // 命中済み等で near が空。旧式を同じ更新の値で照会し、実際の呼出しと混ぜない。
          const scratch=[vec(),vec(),vec(),vec()];
          const steps=Math.max(2,Math.ceil((hi-lo)/.008));
          row.referenceNoEligibleTarget=Array.from({length:steps+1},(_,i)=>{
            const t=lo+(hi-lo)*i/steps, queryClock=parHitT(a,t);
            const s=original.swingPts(a,queryClock,scratch);
            return {t,queryClock,grip:s[0].toArray(),line:s.slice(1,3).map(v=>v.toArray())};
          });
        }
      }
    };
    swingPts=(a,t,out,lift)=>{
      const s=original.swingPts(a,t,out,lift);
      if(sweep&&out===_h0){
        const i=sweep.samples.length, steps=Math.max(2,Math.ceil((sweep.hi-sweep.lo)/.008));
        sweep.samples.push({order:++order,t:sweep.lo+(sweep.hi-sweep.lo)*i/steps,
          queryClock:t,grip:s[0].toArray(),line:s.slice(1,3).map(v=>v.toArray())});
      }
      return s;
    };
    damageEnemy=(enemy,dmg,...args)=>{
      const hp=enemy.hp, stop=S.hitstop, oldState=enemy.state;
      const result=original.damageEnemy(enemy,dmg,...args);
      if(sweep?.contact)Object.assign(sweep.contact,{damage:dmg,beforeHp:hp,afterHp:enemy.hp,
        beforeState:oldState,afterState:enemy.state,poise:enemy.poise??null,
        flinchT:enemy.flinchT??null,stopBefore:stop, damageOrder:++order});
      return result;
    };
    sfx=(name,...args)=>{
      if(P.atk&&/swing|hit|stomp/i.test(name))event('sound',{name});
      return original.sfx(name,...args);
    };
    parLeave=s=>{
      if(reached()||P.atk?.id==='N3')boundary('preLeave');
      const r=original.parLeave(s);
      if(reached()||P.atk?.id==='N3')boundary('postLeave');
      return r;
    };
    placeRig=(...args)=>{
      const a=args[0];
      if(a.id==='N3'&&a.t===0)boundary('preRig');
      const r=original.placeRig(...args);
      if(a.id==='N3'&&a.t===0)boundary('postRig');
      return r;
    };
    animatePlayer=(...args)=>{
      const id=P.atk?.id;
      if(id==='N3'&&start===undefined){
        start=S.time;
        // A/B の入口には直前の D｡ 終了後入力では実際の直前の構えを使う。
        entry={...previousPaint.state,start:[P.x,groundH(P.x,P.z),P.z]};
        geometry=previousPaint.reach;
        dEntry=sample(!spec.noMesh);
      }
      const before=clock(P.atk), r=original.animatePlayer(...args);
      if(id==='N3'||(id==='N2'&&start===undefined)||activeId==='N3'||reached()){
        const after=sample(false);
        active.paint={order:++order,before,after:clock(P.atk),blade:after.blade,postQuery:after.postQuery};
        if(id==='N2'||start===undefined){
          lastN2=clock(P.atk);
          previousPaint={state:snapshot(),reach:reachData(after)};
          reachedD||=pm.par93?.b97?.n2===P2_SET[12];
        }
      }
      return r;
    };
    updatePlayer=step=>{
      const before=now(); activeId=P.atk?.id;
      active={raw,update:++update,order:++order,wall,step,before};
      const row=active;
      try{
        const result=original.updatePlayer(step);
        row.after=now();
        if(row.paint)row.paint.renderedInRawFrame=false;
        if(row.paint||row.before.attack?.id==='N2')substeps.push(row);
        if(activeId==='N3'&&P.atk?.id!=='N3'&&end===undefined)end=S.time;
        return result;
      }finally{active=null;};
    };

    let second=false,third=false,next=false;
    event('initial');
    const tryVariant=!spec.control&&!spec.after&&spec.next===undefined;
    try{
      while(wall<3.8){
        const a=P.atk;
        if(!second&&a?.id==='N1'&&a.t>=.10-eps){ press('pressN2',driver.facing);second=true; }
        if(!third&&(!spec.after&&a?.id==='N2'&&a.t>=pressAt-eps||
          spec.after&&!a&&P.lastMv==='N2'&&S.time-P.lastMvEnd>=.08-eps)){
          if(spec.after){
            const pose=sample(false);
            previousPaint={state:snapshot(),reach:reachData(pose)};
          }
          press('pressN3',driver.facing+(spec.turn??0));
          third=true;
        }
        if(!next&&spec.next!==undefined&&a?.id==='N3'&&a.t>=spec.next-eps){
          press('pressN1Again',driver.facing);next=true;
        }
        const rawDt=dt[raw%dt.length];
        raw++;wall+=Math.min(rawDt,F11D.rawMax);
        driver.step(rawDt);
        const b=P.atk;
        const painted=substeps.at(-1);
        if(painted?.raw===raw&&painted.paint)painted.paint.renderedInRawFrame=true;
        if(reached()){
          framePaint=sample(spec.meshFrames&&dt.length===1&&dt[0]>=1/120);
          frames.push({raw,wall,rawDt,substeps:F11.sub, ...now(),camera:transform(camera), visual:framePaint,
            target:{x:foe.x,z:foe.z,hp:foe.hp,state:foe.state,poise:foe.poise}});
        }
        if(b?.id==='N3'){
          if(!keys.P0)frameKey('P0',b.t===0?'entry':'entryAfterSubsteps',tryVariant);
          if(!keys.P1&&b.t>=.10-eps)frameKey('P1','time',tryVariant);
          const hitThisRaw=substeps.some(s=>s.raw===raw&&s.hitN3);
          if(!keys.P2&&(b.landed&&S.hitstop>0||hitThisRaw||b.t>=.16-eps))
            frameKey('P2',b.landed&&S.hitstop>0?'hitstop':hitThisRaw?'hitWithinRawFrame':'fallback',tryVariant);
          if(!keys.P2b&&b.t>=1/6-eps)frameKey('P2b','time',tryVariant);
          if(!keys.P3&&b.t>=.25-eps)frameKey('P3','time',tryVariant);
        }
        if(end!==undefined&&S.time-end>=.13333333333333333-eps&&!keys.P4)
          frameKey('P4',b?'nextAttack':'guard',tryVariant&&!b);
        if(end!==undefined&&S.time-end>.53)break;
      }
    }finally{
      ({sweepHits,swingPts,damageEnemy,animatePlayer,parLeave,placeRig,updatePlayer,startAttack,endAttack,sfx}=original);
    }

    const tick=new Map(substeps.map(s=>[s.update,s]));
    const source=sweeps.filter(s=>s.attack.id==='N3');
    const queryTimes=new Set();
    const comparisonLines=row=>row.samples.length?row.samples:row.referenceNoEligibleTarget??[];
    for(const row of source){
      for(const line of comparisonLines(row)){
        const paint=tick.get(row.update)?.paint;
        if(paint?.after?.id==='N3'){
          line.oldGap=lineGap(paint.blade,line.line);
          line.reachFixedD=geometry?reach(line.line,line.oldGap,geometry,dEntry.shoulders[0].p):null;
          queryTimes.add(row.seconds);
        }
      }
    }
    const interpolation={};
    const finalBefore=JSON.stringify({state:now(),pose:snapshot()});
    for(const v of variants){
      const list=captured[v];
      const rows=[], lookup=new Map();
      const times=new Set(queryTimes);
      for(const f of frames)times.add(f.seconds);
      for(let i=1;i<list.length;i++){
        const a=list[i-1].seconds,b=list[i].seconds,n=Math.max(1,Math.ceil((b-a)*120-eps));
        for(let k=0;k<=n;k++)times.add(k===n?b:a+(b-a)*k/n);
      }
      for(const t of [...times].sort((a,b)=>a-b)){
        const i=list.findIndex(k=>k.seconds>=t-eps);
        if(i<0||t<list[0].seconds-eps||list.length<2)continue;
        const a=list[Math.max(0,i-1)], b=list[Math.max(1,i)];
        const u=b.seconds-a.seconds>eps?THREE.MathUtils.clamp((t-a.seconds)/(b.seconds-a.seconds),0,1):0;
        const yaw=q().fromArray(a.state.yaw).slerp(q().fromArray(b.state.yaw),u).toArray();
        const visual=setYaw(yaw,()=>window.__n3Pose.between(a.state,b.state,u,()=>sample(!spec.noMesh)));
        const r={t,from:a.name,to:b.name,u,visual};
        rows.push(r); lookup.set(t,r);
      }
      interpolation[v]=rows;
      for(const row of source)for(const line of comparisonLines(row)){
        if(!line.oldGap||!lookup.has(row.seconds))continue;
        line.variants??={};
        line.variants[v]=lineGap(lookup.get(row.seconds).visual.blade,line.line);
        if(geometry)line.variants[v].reach=reach(line.line,line.oldGap,geometry,lookup.get(row.seconds).visual.shoulders[0].p);
      }
    }
    symmetry.push(finalBefore===JSON.stringify({state:now(),pose:snapshot()}));
    return {spec,rules:rules(),events,frames,sweeps,substeps,keys,interpolation,
      dEntry, coverage:{start:start??null,end:end??null,reachedD,lastN2,geometry,overlaysRestored:symmetry.length>0&&symmetry.every(Boolean),
        directExitMeasured:next, posesOnly:true, gapPairs:source.reduce((n,s)=>n+comparisonLines(s).filter(l=>l.oldGap).length,0)}};
  }
  function takeImage(pose,v,view){
    const views=images[pose]?.[v], data=views?.[view]??null;
    if(views)delete views[view];
    return data;
  }
  return {run,takeImage,lineGap,reach};
})();
