// 診断ページと Node 治具で共用。観測外の N3 と既存の sweepHits は関数ごと残す。
window.__n3r = (() => {
  const M=window.__n3rMotion, originalMeasure=window.__n3Measure;
  const V=(...a)=>new THREE.Vector3(...a);
  const eps=1e-8;
  const names=['P0','P1','P2','P2b','P3','P4'];
  const views=['game','front','side','back'];
  const hits=()=>[V(),V(),V(),V()];
  const arr=vv=>vv.map(v=>v.toArray());
  const line=s=>arr(s.slice(1,3));
  let pictures;
  const tr=o=>({p:M.world(o).toArray(),q:M.worldQ(o).toArray()});
  const grip=()=>({right:weaponMesh.parent===weaponPivot&&weaponPivot.parent===pm.armL.userData.hand,
    mount:tr(weaponMesh),local:pm.armL.userData.hand.worldToLocal(M.world(weaponMesh)).toArray(),
    localQ:M.worldQ(pm.armL.userData.hand).invert().multiply(M.worldQ(weaponMesh)).toArray(),
    hipParent:HOL.hip.parent===pm.body,hip:tr(HOL.sheath),
    hipLocal:{p:HOL.hip.position.toArray(),q:HOL.hip.quaternion.toArray(),scale:HOL.hip.scale.toArray()}});
  const attack=a=>a?{id:a.id,t:a.t,sp:a.sp,dur:a.dur,a0:a.a0,a1:a.a1,chain:a.chainT,cancel:a.cancelT,rootY:a.rootY??null,fwdOff:a.fwdOff??null}:null;
  const current=()=>({seconds:S.time,atk:attack(P.atk),stop:S.hitstop,st:P.st,dur:P.dur,
    pos:M.state(),hp:P.hp??null,last:P.lastMv,buffer:P.buffer??null});
  const gap=(a,b)=>window.__n3f.lineGap(a,b);
  function sample(points,mesh=false){
    const feet=pm.legs.map((_,i)=>({q:M.worldQ(M.foot(i)).toArray(),points:[-.07,.17].map(z=>{
      const p=M.foot(i).localToWorld(V(0,-.087,z));
      return {p:p.toArray(),ground:groundH(p.x,p.z),clearance:p.y-groundH(p.x,p.z)};
    })}));
    const arms=[pm.armL,pm.armR].map(o=>{
      const v=[o,o.userData.fore,o.userData.hand].map(M.world);
      const up=v[1].clone().sub(v[0]),low=v[2].clone().sub(v[1]);
      return {joints:arr(v),lengths:[up.length(),low.length()],bend:up.angleTo(low)*180/Math.PI,
        pole:up.cross(low).normalize().toArray()};
    });
    return {blade:points?arr(M.visible(points)):M.measure(),gear:grip(),feet,arms,body:tr(pm.body),
      head:tr(pm.head),chest:tr(pm.chest),mesh:mesh?window.__meshCheck():null};
  }
  function identity(){
    const p=originalMeasure.snapshot();
    return {hero:p.hero,yaw:pm.g.quaternion.toArray(),root:p.root,bones:p.bones,hip:p.hip,
      pivot:p.weaponPivot,gear:grip()};
  }
  function survey(v,base){
    const dx=v[0]-base.x,dz=v[2]-base.z;
    return [Math.cos(base.facing)*dx-Math.sin(base.facing)*dz,v[1]-base.y,
      Math.sin(base.facing)*dx+Math.cos(base.facing)*dz];
  }
  function capture(name, driver, full=false){
    const cams={game:camera};
    const c0=V(P.x,groundH(P.x,P.z),P.z);
    if(full)for(const [view,a] of Object.entries({front:0,side:-Math.PI/2,back:Math.PI})){
      const c=camera.clone(), f=P.facing+a;
      c.position.copy(c0).add(V(3.9*Math.sin(f),1.12,3.9*Math.cos(f)));
      c.lookAt(c0.clone().add(V(0,1.03,0)));c.fov=44;c.updateProjectionMatrix();
      cams[view]=c;
    }
    const bounds=full?originalMeasure.scan(false,cams).views:null;
    for(const [v,c] of Object.entries(cams)){
      // 実戦カメラは敵と演出を含む。人物確認用の視点では敵を外す。
      const hidden=v==='game'?[]:driver.foes.map(e=>e.m.g);
      const flags=hidden.map(o=>o.visible);
      try{
        for(const o of hidden)o.visible=false;
        renderer.render(scene,c);
        pictures[name+'-'+v]=renderer.domElement.toDataURL('image/png').split(',')[1];
      }finally{hidden.forEach((o,i)=>o.visible=flags[i]);}
    }
    return bounds;
  }

  function run(spec,variant,driver,options={}){
    const candidate=variant==='candidate', shots=options.shots, mesh=options.mesh;
    const orig={startAttack,animatePlayer,sweepHits,swingPts,damageEnemy,updatePlayer,endAttack,sfx};
    const rows=[],steps=[],sweeps=[],frames=[],events=[],dense=[],keys={};
    let entry,lastD,lastPresentedD,lastPresented,lastInternal,sweep,tick,source,end,previous,finish;
    let raw=0,wall=0,order=0,update=0,second=false,third=false,next=false,movie=[];
    let reachedD=false, lastRecovery=null;
    pictures={};
    const event=(name, data={})=>events.push({name,raw,wall,update,order:++order,...current(),...data});
    const mark=(id,why)=>{
      if(keys[id])return;
      keys[id]={raw,wall,reason:why,...current(),visual:sample(null,mesh),
        bounds:shots?capture(id,driver,true):null};
      if(options.polygons)keys[id].polygons=originalMeasure.polygons();
    };
    function predecessor(a){
      const direct=a?.id==='N2';
      if(direct&&lastPresentedD)return lastPresentedD;
      if(!direct&&lastPresented?.state&&lastPresented.right)return lastPresented;
      return direct?lastD:lastInternal;
    }
    function initialise(a,before,prior){
      source=a;
      const priorScene=M.snapshot();
      try{
        if(prior)M.restore(prior.state);
        const pose=M.entry(a);
        entry={pose,previous:prior?{raw:prior.raw,t:prior.t,rendered:prior.rendered}:null,
          clock:attack(before),shape:identity(),visual:sample(pose.endpoints,mesh),
          origin:{...pose.start,facing:pose.facing},localPoints:arr(pose.endpoints)};
      }finally{M.restore(priorScene);}
      event('entry',{direct:before?.id==='N2',source:entry.previous,activeD:reachedD,
        inputState:entry.origin,attackSp:a.sp,n2Clock:before?.t??null});
      previous={t:0,pos:M.state()};
    }
    startAttack=(...args)=>{
      const before=P.atk;
      const prior=predecessor(before);
      const ok=orig.startAttack(...args);
      if(ok){
        event('start',{from:attack(before),input:args});
        if(P.atk.id==='N3'&&!entry)initialise(P.atk,before,prior);
      }
      return ok;
    };
    endAttack=a=>{
      if(source&&a===source){
        end={seconds:S.time,wall,clock:a.t};
        if(candidate)finish=M.snapshot();
      }
      event('end',{ended:attack(a)});
      return orig.endAttack(a);
    };
    // 旧の lo/hi・分割・対象選別・ダメージを通り、その内側で刃の2点だけを差し替える。
    sweepHits=(a,lo,hi,cb)=>{
      if(!tick)return orig.sweepHits(a,lo,hi,cb);
      const pos=M.state(), n=Math.max(2,Math.ceil((hi-lo)/.008));
      const r={raw,wall,update,order:++order,seconds:S.time,id:a.id,lo,hi,clock:a.t,
        pos,rootY:a.rootY??null,fwdOff:a.fwdOff??null,lines:[],used:[],contacts:[],
        targets:driver.foes.map(driver.enemy)};
      sweeps.push(r);
      if(source&&a===source){
        if(!entry)throw Error('第三段の入口がありません');
        const base=entry.origin;
        const controls=()=>JSON.stringify([identity(),current(),a.hit.size]);
        const before=controls();
        for(let i=0;i<=n;i++){
          const t=lo+(hi-lo)*i/n, scratch=orig.swingPts(a,parHitT(a,t),hits());
          const p=M.predict(entry.pose,t*a.sp,pos,candidate), old=line(scratch), fresh=arr(p.blade);
          r.lines.push({t,old,new:fresh,grip:p.grip.toArray(),
            subtimeDisplay:p.display,localOld:old.map(v=>survey(v,base)),localNew:fresh.map(v=>survey(v,base))});
        }
        r.shadowRestored=before===controls();
      }
      sweep=r;
      try{
        return orig.sweepHits(a,lo,hi,(e,x,y,z)=>{
          const contact={order:++order,sample:r.used.length-1,attack:a.id,t:r.used.at(-1)?.t,
            updateClock:a.t,enemy:driver.enemy(e),point:[x,y,z],stopBefore:S.hitstop};
          r.contacts.push(contact);r.contact=contact;
          try{return cb(e,x,y,z);}
          finally{
            Object.assign(contact,{after:driver.enemy(e),stopAfter:S.hitstop});delete r.contact;
          }
        });
      }finally{sweep=null;}
    };
    swingPts=(a,t,out,lift)=>{
      const s=orig.swingPts(a,t,out,lift);
      if(sweep&&out===_h0){
        const i=sweep.used.length,diagnosis=sweep.lines[i];
        if(diagnosis&&candidate){
          s[1].fromArray(diagnosis.new[0]);s[2].fromArray(diagnosis.new[1]);
        }
        sweep.used.push({order:++order,t,line:line(s)});
      }
      return s;
    };
    damageEnemy=(e,dmg,...args)=>{
      if(sweep?.contact)sweep.contact.damage=dmg;
      return orig.damageEnemy(e,dmg,...args);
    };
    sfx=(name,...args)=>{
      if(P.atk&&/swing|hit|stomp/i.test(name))event('sound',{sound:name});
      return orig.sfx(name,...args);
    };
    function diagnostics(a,t0,s0,t1,s1){
      if(!mesh||!candidate||t1<=t0)return;
      const saved=M.snapshot(), n=Math.max(1,Math.ceil((t1-t0)*120-eps));
      try{
        for(let i=1;i<n;i++){
          const u=i/n,t=t0+(t1-t0)*u;
          const state=Object.fromEntries(Object.keys(s1).map(k=>[k,THREE.MathUtils.lerp(s0[k],s1[k],u)]));
          state.y=groundH(state.x,state.z);
          const supports=M.apply(entry.pose,t*a.sp,state);
          dense.push({t,update,kind:'betweenUpdates',supports,visual:sample(null,true)});
        }
      }finally{M.restore(saved);}
    }
    // 既存の N3 流線が照会する刃の端点を合わせる。N1/D の寿命と生成は元の処理。
    if(typeof SLASH!=='undefined'){
      const slash=slashTick;
      orig.slashTick=slash;
      slashTick=(a,dt,held)=>{
        if(a!==source||!source||!candidate)return slash(a,dt,held);
        const get=swingPts;
        swingPts=(a,t,out,lift)=>{
          const s=get(a,t,out,lift);
          if(out===SLASH.out){
            const p=M.predict(entry.pose,t*a.sp,M.state());
            s[1].copy(p.blade[0]);s[2].copy(p.blade[1]);
          }
          return s;
        };
        try{return slash(a,dt,held);}finally{swingPts=get;}
      };
    }
    animatePlayer=(...args)=>{
      const a=P.atk, relevant=!!source&&(a===source||end&&S.time-end.seconds<=.18);
      const legacyBefore=attack(a);
      const beforeExit=relevant&&a!==source?sample(null,false):null;
      const result=orig.animatePlayer(...args);
      if(a?.id==='N2')reachedD||=pm.par93?.b97?.n2===P2_SET[12];
      if(source&&a===source){
        const state=M.state();
        diagnostics(a,previous.t,previous.pos,a.t,state);
        previous={t:a.t,pos:state};
        const supports=candidate?M.apply(entry.pose,a.t*a.sp,state):null;
        const visual=sample(null,mesh&&candidate);
        const entryShape=a.t===0&&candidate?identity():null;
        const row={order:++order,raw,wall,update,state,seconds:S.time,before:legacyBefore,atk:attack(a),
          stop:S.hitstop,supports,visual,entryShape,presented:false,
          postLegacyQuery:line(orig.swingPts(a,a.t,hits())),
          postCandidateQuery:candidate?arr(M.predict(entry.pose,a.t*a.sp,state).blade):null};
        steps.push(row); tick.paint=row;
        for(const sw of sweeps.slice(tick.firstSweep)){
          if(sw.id!=='N3')continue;
          for(const [i,l] of sw.used.entries()){
            const at=sw.lines[i];
            const predicted=candidate?at.subtimeDisplay:visual.blade;
            l.gap=gap(predicted,l.line);
            // pose の時刻と位置を明示。旧は当該更新で実際に描けた時刻、候補は同じ小区間。
            l.comparison={clock:candidate?at.t:a.t,state:candidate?sw.pos:state,blade:predicted};
            l.gapToUpdatePose=gap(visual.blade,l.line);
            l.sameStateModelGap=Math.abs(at.t-a.t)<eps&&
              Math.hypot(sw.pos.x-state.x,sw.pos.z-state.z)<eps?gap(visual.blade,l.line):null;
          }
        }
      }else if(relevant){
        let recovery=null;
        if(candidate&&finish&&!a&&!P.dodge&&P.stagger<=0&&weaponPivot.parent===finish.pp){
          const guard=M.snapshot(), u=THREE.MathUtils.smoothstep(S.time-end.seconds,0,.12);
          guard.bones.forEach((o,i)=>{
            o.p.lerp(finish.bones[i].p,1-u);o.q.slerp(finish.bones[i].q,1-u);
          });
          for(const k of ['hip','root']){
            guard[k].p.lerp(finish[k].p,1-u);guard[k].q.slerp(finish[k].q,1-u);
          }
          M.restore(guard);recovery=u;
          if(mesh&&lastRecovery){
            const prev=lastRecovery, now=S.time, dt=now-prev.seconds;
            const n=Math.max(1,Math.ceil(dt*120-eps));
            const parts=p=>[p.hero,p.root,p.hip,...p.bones];
            const old=parts(prev.pose), fresh=parts(guard);
            try{
              for(let i=1;i<n;i++){
                const f=i/n, mid=M.snapshot();
                parts(mid).forEach((part,k)=>{
                  part.p.copy(old[k].p).lerp(fresh[k].p,f);
                  part.q.copy(old[k].q).slerp(fresh[k].q,f);
                });
                M.restore(mid);dense.push({t:null,update,kind:'guardBetweenUpdates',
                  seconds:prev.seconds+dt*f,visual:sample(null,true)});
              }
            }finally{M.restore(guard);}
          }
          lastRecovery={seconds:S.time,pose:guard};
        }
        const row={order:++order,raw,wall,update,seconds:S.time,atk:attack(a),visual:sample(null,mesh&&candidate),
          stop:S.hitstop,recovery,beforeExit,presented:false};
        steps.push(row);tick.paint=row;
      }
      if(!source||a?.id==='N2'){
        const p={raw,t:a?.t??null,id:a?.id??null,rendered:false,state:M.snapshot(),right:grip().right};
        lastInternal=p;
        if(a?.id==='N2')lastD=p;
        if(!source)tick.frozen={id:p.id,pose:identity(),variantD:pm.par93?.b97?.n2===P2_SET[12]};
      }
      return result;
    };
    updatePlayer=dt=>{
      tick={raw,wall,update:++update,dt,before:current(),firstSweep:sweeps.length};
      const r=orig.updatePlayer(dt);
      tick.after=current();
      tick.foes=driver.foes.map(driver.enemy);
      delete tick.firstSweep;
      rows.push(tick);
      tick=null;
      return r;
    };
    const press=(name,f)=>{
      event('press',{tag:name,aim:f});
      tryAttack('light',f);
      event('inputResult',{tag:name});
    };
    try{
      event('initial',{foes:driver.foes.map(driver.enemy)});
      while(wall<4){
        const a=P.atk;
        if(!second&&a?.id==='N1'&&a.t>=.10-eps){press('N2',driver.facing);second=true;}
        if(!third&&(!spec.after&&a?.id==='N2'&&a.t>=spec.pressAt-eps||
          spec.after&&!a&&P.lastMv==='N2'&&S.time-P.lastMvEnd>=.08-eps)){
          press('N3',driver.facing+(spec.turn??0));third=true;
        }
        if(!next&&spec.next!=null&&a&&a===source&&a.t>=spec.next-eps){
          press('N1再連携',driver.facing);next=true;
        }
        if(spec.mash&&third&&raw%3===0&&(!source||a===source))press('連打',driver.facing);
        const dt=spec.dt[raw%spec.dt.length];
        const lastStep=steps.at(-1), wasStop=S.hitstop;
        raw++;wall+=Math.min(dt,F11D.rawMax);
        driver.step(dt,wall);
        if(!source&&lastInternal){
          lastPresented={...lastInternal,rendered:true};
          if(lastInternal.id==='N2')lastPresentedD={...lastPresented};
        }
        if(shots&&(P.atk?.id==='N2'||entry&&(!end||S.time-end.seconds<.16))){
          const name='frame-'+String(movie.length).padStart(3,'0');
          capture(name,driver);movie.push({name,wall,attack:attack(P.atk)});
        }
        if(!entry)continue;
        const step=steps.at(-1);
        if(!step)continue;
        if(step!==lastStep)step.presented=true;
        const frame={raw,wall,dt,substeps:F11.sub,order:++order,...current(),
          paintUpdate:step.update,paintClock:step.atk?.t??null,selected:step===lastStep?'held':'updated',
          stopBefore:wasStop,blade:step.visual.blade,foes:driver.foes.map(driver.enemy)};
        frames.push(frame);
        const b=P.atk;
        if(b===source){
          mark('P0',b.t===0?'entry':'entryAfterSubsteps');
          if(b.t>=.10-eps)mark('P1','preparation');
          if(b.landed&&S.hitstop>0||b.t>=.192-eps)mark('P2',b.landed&&S.hitstop>0?'hitstop':'noVisibleHitstop');
          if(keys.P2&&(b.t>(keys.P2.atk?.t??0)+eps)&&b.t>=.1666)mark('P2b','afterContact');
          if(b.t>=.256-eps)mark('P3','followthrough');
        }
        if(end&&S.time-end.seconds>=.13-eps)mark('P4',b?'nextAttack':'guard');
        if(end&&S.time-end.seconds>.16)break;
      }
    }finally{
      ({startAttack,animatePlayer,sweepHits,swingPts,damageEnemy,updatePlayer,endAttack,sfx}=orig);
      if(orig.slashTick)slashTick=orig.slashTick;
    }
    return {variant,spec,rows,steps,sweeps,frames,events,dense,keys,movie,end,coverage:{reachedD,keys:names.every(k=>keys[k])},
      entry:entry?{...entry,pose:undefined}:null, rules:{move:{...MOVES.N3},D:{...PAR_N2},
      speeds:{...WSPD},thickness:SHAPE_T.slash,band:{...BAND},buffer:BUF_T,
      wp:typeof WPOISE==='undefined'?null:{...WPOISE},
      sizes:typeof ET==='undefined'?null:Object.fromEntries(['weasel','monkey','bear'].map(k=>[k,ET[k].r])),
      three:THREE.REVISION}};
  }
  return {run, take(name){const p=pictures[name];delete pictures[name];return p??null;},views,sample};
})();
