// 初段に入る直前の実位相を8区間から選ぶ。両足の地面からの高さはつま先と踵で測る。
const {measure,three:T}=require('../../tests/p3f-nata-pose.cjs');
const {flat,incline}=require('../../tests/p3f-nata-control.cjs');
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const result=[];
for(const hz of [20,30,60]) for(const [site,ground] of Object.entries({flat,incline}))
for(const speed of [false,true]) for(const [label,mag,near] of [
  ['idle',0,false],['guard',0,true],['walk',.4,false],['guardWalk',.4,true],['run',1,false],['guardRun',1,true]
]){
  measure(true,true,{ground,prepare:({P,pm,context,sim})=>{
    const run=code=>vm.runInContext(code,context),dt=1/hz;
    run('PAR.on=true; PAR_SPEED.on='+speed);
    const foe=context.enemies[0], pivot=run('weaponPivot'), mesh=run('weaponMesh');
    const hip=new T.Group();
    pm.body.add(hip);context.HOL={hip};
    function feet(){
      pm.g.updateMatrixWorld(true);
      return pm.legs.map(leg=>{
        const f=leg.userData.shin.children[0];
        return [.14,-.06].map(z=>f.localToWorld(new T.Vector3(0,-.075,z)));
      });
    }
    function move(){context.inputWorld=()=>({x:0,z:1,mag});foe.z=P.z+(near?1.9:40);sim(dt);}
    function phase(){return mag===1?pm.par93.run.phase:pm.par93.walkPhase;}
    for(let k=0;k<(mag?8:1);k++){
      // 各試行を同じ斜面の近くで始める。瞬間移動後は十分に歩き、KI-08も通る。
      P.z=0;
      for(let n=0;n<hz*2;n++) move();
      let n=0;
      while(mag&&Math.floor((phase()%1)*8)!==k&&n++<hz*8) move();
      if(mag&&Math.floor((phase()%1)*8)!==k) throw Error([hz,site,speed,label,k,phase()]);
      const row={hz,site,speed,label,k,phase:phase(),startZ:P.z,spd:P.lvz48,air:0,slide:0,minGap:9,soleMin:9,wrongHand:0};
      P.dur=100;
      const before=feet(),mount=hip.matrix.toArray();
      row.entryHeight=before.map(ends=>Math.min(...ends.map(p=>p.y-ground(p.x,p.z))));
      foe.z=P.z+1.9;
      run("tryAttack('light',P.facing)");
      if(!P.atk) throw Error('初段に入れない');
      let planted=null;row.firstSupport=null;row.airBeforeLaunch=0;
      while(P.atk){
        sim(dt);
        const a=P.atk;
        if(!a)break;
        const f=feet(),h=f.map(ends=>Math.min(...ends.map(p=>p.y-ground(p.x,p.z))));
        if(Math.min(...h)<=.021&&row.firstSupport==null)row.firstSupport=a.t;
        if(a.t<=.045&&Math.min(...h)>.021)row.airBeforeLaunch++;
        assert.deepEqual(hip.matrix.toArray(),mount,'帯から鞘への取り付け');
        if(a.t>=.045 && Math.min(...h)>.021) row.air++;
        row.soleMin=Math.min(row.soleMin,...h);
        row.minGap=Math.min(row.minGap,f[1][0].x-f[0][0].x);
        if(a.t>=.144){
          if(!planted){planted=f[1];row.land=a.t;row.advance=planted[0].z-before[1][0].z;}
          row.slide=Math.max(row.slide,...f[1].map((p,i)=>p.distanceTo(planted[i])));
        }
        if(pivot.parent!==pm.armL.userData.hand||mesh.parent!==pivot)row.wrongHand++;
      }
      for(let n=0;n<hz/2;n++){
        move();pm.g.updateMatrixWorld(true);
        assert(pivot.parent===pm.armL.userData.hand&&mesh.parent===pivot,'復帰時の右手保持');
        assert.deepEqual(hip.matrix.toArray(),mount,'復帰時の鞘');
      }
      result.push(row);
    }
    context.inputWorld=()=>({x:0,z:0,mag:0});
  }});
}
fs.writeFileSync(process.argv[2],JSON.stringify(result));
assert(result.every(r=>r.air===0&&r.slide<.001&&r.minGap>0&&r.wrongHand===0),'支持・滑り・足の交差・持ち手');
console.log(result.length+' 列で支持・滑り・足の左右・握り・鞘を確認');
