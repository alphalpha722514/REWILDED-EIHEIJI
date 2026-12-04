// classic の実際の骨と描画用リグを、攻撃時計・最終姿勢から測る。
// --report [--reference 旧本体.html] は旧版にも使える。同じ環境で --bench を別に実行する。
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {measure,sequences,three}=require('./p3f-nata-pose.cjs');
const V=p=>new three.Vector3().fromArray(p);
const Q=p=>new three.Quaternion().fromArray(p);
const gap=(p,q)=>V(p).distanceTo(V(q));
const horizontal=(p,q)=>Math.hypot(p[0]-q[0],p[2]-q[2]);
const degrees=x=>x*180/Math.PI;
const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
const flat=()=>0;
// 本編の上志比の標高格子と補間関数。歩行可セル (545,235) 内を原点に移す。
const fs=require('node:fs'),path=require('node:path');
const root=path.join(__dirname,'..'),mapContext={window:{},atob,clamp:(x,a,b)=>Math.min(b,Math.max(a,x))};
vm.runInNewContext(fs.readFileSync(path.join(root,'data/kamishihi/kamishihi-map.js'),'utf8'),mapContext);
const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
const terrain=html.slice(html.indexOf('let KAMI=null;'),html.indexOf('function kamiCls('));
const kamiHeight=vm.runInNewContext(terrain+';kamiGrid();kamiH',mapContext);
const incline=(x,z)=>kamiHeight(6745.28+x,833.16+z);
const returns={N1:.24,N2:.235,N3:.295,NH0:.58,NH1:.32,NH2:.42};
function footRows(rows,side,ground){
  let first=null,largest=0,sum=0,toePath=0,previous=null;
  let min=Infinity,max=-Infinity;
  const events=[];
  for(const r of rows){
    const heel=r['heel'+side],toe=r['toe'+side];
    const y=Math.min(heel[1]-ground(heel[0],heel[2]),toe[1]-ground(toe[0],toe[2]));
    min=Math.min(min,y); max=Math.max(max,y);
    if(y<=.02){
      if(!first){
        events.push([r.id,r.t,'着']); first={heel,toe,worst:0};
      }else{
        first.worst=Math.max(first.worst,horizontal(heel,first.heel),horizontal(toe,first.toe));
        toePath+=horizontal(toe,previous);
      }
      largest=Math.max(largest,first.worst); previous=toe;
    }else if(first){
      events.push([r.id,r.t,'離']); sum+=first.worst; first=null;
    }
  }
  return {largest,sum:sum+(first?.worst||0),toePath,min,max,events};
}
function metrics(all,ground){
  // 撮影道具と同じく最初の攻撃コマから終了直後まで。攻撃前の構えを除く。
  const rows=all.slice(1), active=rows.filter(r=>r.id), hits=active.filter(r=>r.t>=r.a0&&r.t<=r.a1+.02);
  const yaw=r=>{const f=new three.Vector3(0,0,1).applyQuaternion(Q(r.joints.head.slice(3)));
    return wrap(Math.atan2(f.x,f.z)-r.aim);};
  const step=(key,filter)=>Math.max(0,...rows.slice(1).map((r,i)=>!filter||filter(rows[i],r)?gap(r[key],rows[i][key]):0));
  const max=(xs,fn)=>Math.max(0,...xs.map(fn));
  const handAxis=r=>new three.Vector3(0,-1,0).applyQuaternion(Q(r.joints.handR.slice(3)));
  const shaft=r=>new three.Vector3(0,-1,0).applyQuaternion(Q(r.gripQ));
  return {frames:rows.length,L:footRows(rows,'',ground),R:footRows(rows,'R',ground),
    head:max(rows,r=>Math.abs(degrees(yaw(r)))),headStep:max(rows.slice(1),(r,i)=>Math.abs(degrees(wrap(yaw(r)-yaw(rows[i]))))),
    move:horizontal(rows[0].player,rows.at(-1).player),draw:max(rows,r=>horizontal(r.drawn,r.player)),
    hip:max(rows,r=>horizontal(r.hip,r.player)),hand:step('hand'),blade:step('tip'),
    recovery:step('tip',(p,r)=>p.id&&p.t>=returns[p.id]&&(p.id===r.id||!r.id)),
    final:gap(rows.at(-1).tip,rows.at(-2).tip),grip:max(active,r=>gap(r.grip,r.hand)),
    metalTipError:max(hits,r=>r.metalTip?gap(r.metalTip,r.curve[2]):0),
    gripFrameAngle:max(hits,r=>degrees(Q(r.joints.handR.slice(3)).angleTo(Q(r.gripQ)))),
    shaftAngle:max(hits,r=>degrees(handAxis(r).angleTo(shaft(r)))),
    palmRadius:max(hits,r=>V(r.palm).sub(V(r.grip)).cross(shaft(r)).length()),
    wrist:max(active,r=>Math.max(...r.wrist.map(n=>Math.abs(degrees(n))))),
    baseError:max(hits,r=>gap(r.base,r.curve[1])),tipError:max(hits,r=>gap(r.tip,r.curve[2])),
    hits:rows.at(-1).contact};
}
if(require.main!==module){module.exports={metrics,flat,incline};return;}
const move=process.argv.includes('--move');
const reporting=process.argv.includes('--report');
const bench=process.argv.includes('--bench');
const arg=(key,fallback)=>process.argv.includes(key)?process.argv[process.argv.indexOf(key)+1]:fallback;
if(process.argv.includes('--geometry')){
  const hz=Number(arg('--hz','60'));
  assert([30,60].includes(hz));
  const ground=process.argv.includes('--slope')?incline:flat;
  for(const name of ['single','chain','heavy']){
    const rows=measure(true,true,{...sequences[name],frameDt:1/hz,ground,skinGround:true,move,audit:true,glb:true,soles:true,probe:true}).filter(r=>r.id);
    const out={};
    for(const side of ['R','L']){
      const angles=rows.map(r=>{
        const shoulder=V(r.joints['arm'+side]),elbow=V(r.joints['fore'+side]),hand=V(r.joints['hand'+side]);
        const upper=elbow.clone().sub(shoulder),fore=hand.sub(elbow);
        const down=new three.Vector3(0,-1,0).applyQuaternion(Q(r.joints.chest.slice(3)));
        return [degrees(down.angleTo(upper)),degrees(upper.angleTo(fore))];
      });
      out[side]=[0,1].map(i=>[Math.min(...angles.map(a=>a[i])),Math.max(...angles.map(a=>a[i]))]);
    }
    if(move&&hz===60&&ground===flat) assert(rows.every(r=>r.bladeCrossings.length===0),'案Bの初期服と刃の線分 '+name);
    console.log(JSON.stringify({name,hz,move,angles:out,sole:Math.min(...rows.flatMap(r=>r.soleY)),soleClearance:Math.min(...rows.flatMap(r=>r.soleClearance)),
      crossings:rows.filter(r=>r.bladeCrossings.length).map(r=>[r.frame,r.id,r.t,r.bladeCrossings])}));
  }
  return;
}
if(process.argv.includes('--frames')){
  const name=arg('--case','single'), hz=Number(arg('--hz','60')), ground=process.argv.includes('--slope')?incline:flat;
  assert(Object.hasOwn(sequences,name)&&[30,60].includes(hz),'入力列と fps');
  for(const row of measure(!process.argv.includes('--off'),true,{...sequences[name],frameDt:1/hz,ground,move,glb:true,audit:true})){
    const height=p=>p[1]-ground(p[0],p[2]);
    console.log(JSON.stringify({...row,soleClearance:['heel','toe','heelR','toeR'].map(key=>height(row[key]))}));
  }
  return;
}
if(bench){
  const timing=[];
  for(let i=0;i<12;i++){
    for(const k of ['single','chain','heavy']) measure(true,true,{...sequences[k],glb:true,timing});
    if(i===2) timing.length=0;
  }
  timing.sort((a,b)=>a-b);
  console.log(JSON.stringify({calls:timing.length,median_us:timing[Math.floor(timing.length*.5)],p95_us:timing[Math.floor(timing.length*.95)]}));
  return;
}
// --move の通常実行でも移動を伴う経路を通す。案Aとの座標一致は案Bの仕様に合わない。
if(move&&!reporting){
  for(const hz of [30,60]) for(const ground of [flat,incline]){
    for(const [name,options] of Object.entries(sequences)){
      const rows=measure(true,true,{...options,frameDt:1/hz,ground,move,glb:true,audit:true});
      const m=metrics(rows,ground);
      assert(m.draw<1e-9&&m.grip<.008&&m.hits.length>=1,name+' 案Bの握りと命中');
      if(ground===flat) assert(m.baseError<1e-9,'案Bの平地の刃元');
      if(name==='single') assert(Math.abs(rows.at(-1).player[2]-.42)<1e-8,'案Bの初段の前進');
    }
    for(const tag of ['wall','fence','facility']){
      const rows=measure(true,true,{move,ground,frameDt:1/hz,obstacle:{z:.70,tag}});
      assert(rows.every(r=>r.player[2]<=.200001),'案Bの障害物停止 '+tag);
    }
  }
  console.log('合格　案Bで6入力列・平地と斜面・30/60 Hzの移動と命中、壁・柵・設備前の停止');
  return;
}
const sampled={};
for(const [terrain,ground] of [['平地',flat],['斜面',incline]]) for(const hz of [60,30]){
  for(const [name,options] of Object.entries(sequences)){
    const runs=[];
    for(const on of [false,true]){
      const rows=measure(on,true,{...options,glb:true,audit:true,ground,frameDt:1/hz});
      const m=metrics(rows,ground); runs.push(rows);
      if(reporting){
        const offHash=on?undefined:require('node:crypto').createHash('sha256').update(JSON.stringify(rows)).digest('hex');
        console.log(JSON.stringify({terrain,hz,name,on,offHash,...m}));
      }
      if(!reporting&&on){
        assert(m.draw<1e-10,'描画原点と主人公');
        assert(m.grip<.008,'主手 '+name);
        for(const foot of [m.L,m.R]) assert(foot.min>-.014,'足の埋まり '+terrain+name);
        if(terrain==='平地') for(const foot of [m.L,m.R])
          assert(foot.largest<.002,'支持区間の踵とつま先 '+name+' '+foot.largest);
        assert(m.final<.012,'通常構えへの受け渡し '+name);
        const heavy=rows.filter(r=>r.id?.startsWith('NH')&&r.t>=.09&&r.t<=returns[r.id]);
        for(const r of heavy) assert(gap(r.freeHand,r.supportTarget)<.009,'正式模型の柄頭 '+name);
      }
    }
    for(let i=0;i<runs[0].length;i++){
      const before=runs[0][i], after=runs[1][i];
      for(const key of ['id','t','player','contact','rootY','fwdOff','curve','hitstop']) assert.deepEqual(after[key],before[key],key);
      if(before.id&&before.t>=before.a0&&before.t<=before.a1+.02){
        assert(gap(after.tip,before.tip)<1e-9&&gap(after.base,before.base)<1e-9,'判定窓の描画刃');
      }
    }
    if(terrain==='平地') sampled[name+hz]=runs[1];
  }
}
if(reporting){
  for(const name of ['single','heavy','chain']){
    const rows=sampled[name+30], fine=sampled[name+60], diffs=[];
    for(const r of rows.filter(r=>r.id)){
      const s=fine.find(s=>r.id===s.id&&Math.abs(s.t-r.t)<1e-8);
      if(s) diffs.push({player:gap(r.player,s.player),toe:gap(r.toe,s.toe),head:gap(r.head,s.head)});
    }
    console.log(JSON.stringify({fps:name,matches:diffs.length,...Object.fromEntries(['player','toe','head'].map(k=>[k,Math.max(...diffs.map(d=>d[k]))]))}));
  }
  return;
}
const coarse=sampled.single30.filter(r=>r.id);
for(const r of coarse){
  const fine=sampled.single60.find(s=>s.id===r.id&&Math.abs(s.t-r.t)<1e-8);
  if(fine) for(const key of ['toe','toeR','head','hand'])
    assert(gap(r[key],fine[key])<1e-6,'初段の共通時刻の最終姿勢 '+key);
}
const turned=measure(true,true,{combo:{N1:'light'},chainAim:Math.PI/2,audit:true});
const next=turned.findIndex(r=>r.id==='N2');
assert.equal(turned[next].facing,Math.PI/2);
assert(gap(turned[next].base,turned[next-1].base)<1e-8,'連携で方向を変えた瞬間の刃元');
assert(gap(turned[next].toe,turned[next-1].toe)<.01,'連携で方向を変えた瞬間の支持足');
for(const opponent of ['none','dead','multiple','behind']){
  const rows=measure(true,true,{opponent,audit:true});
  assert(rows.every(r=>r.aim===0&&r.facing===0),'相手の状態で攻撃方向を変えない');
  assert(metrics(rows,flat).head<12,'首の向き '+opponent);
}
for(const change of ['pause','dodge','stagger','weapon','death','stop','stepOff']){
  let checked=false;
  measure(true,true,{audit:true,interrupt:({i,P,S,pm,mesh,sim,context,sample,frameDt})=>{
    if(i!==5) return false;
    const w=pm.motion47,old=w.feet;
    assert(old);
    if(change==='pause'){
      S.mode='paused';const before=pm.head.matrixWorld.toArray(); const t=P.atk.t;
      sim(.20);assert.equal(t,P.atk.t);assert.deepEqual(before,pm.head.matrixWorld.toArray());assert.equal(old,w.feet);
      S.mode='playing';sim(frameDt);assert(P.atk.t>t);assert.equal(old,w.feet);
    }else{
      if(change==='dodge'){ P.atk=null;P.dodge={t:0,ang:0}; }
      if(change==='stagger') P.stagger=.2;
      if(change==='weapon') P.weapon='nata3';
      if(change==='stop') P.atk=null;
      if(change==='stepOff') context.ATK_PROTO.step=false;
      if(change==='death'){
        vm.runInContext('nataResetPose(pm.motion47)',context);P.dead=true;P.atk=null;
        assert(!w.feet&&!w.nataMove);P.x=12;P.dead=false;
      }
      sim(frameDt);
      assert.notEqual(w.feet,old,change+' 古い支持点を破棄');
      assert(!w.nataMove&&!w.nataEntry,change+' 技の引継ぎを破棄');
      for(const arm of [pm.armR,pm.armL]) assert(arm.userData.hand.quaternion.angleTo(new three.Quaternion())<1e-8);
    }
    checked=true;return true;
  }});
  assert(checked,change);
}
console.log('合格　平地と斜面・30/60 Hz・6入力列の命中窓と移動、足・首・正式模型の握り、停止再開と中断の後始末');
