// r128 と classic の表示用15骨を本編から構築する。
const assert=require('node:assert/strict');
const vm=require('node:vm');
const {measure,sequences,three}=require('./p3f-nata-pose.cjs');
function release(){
  measure(false,true,{prepare:({context})=>{
    const pivot=vm.runInContext(`(()=>{
      const s=parRig(pm);
      parResetBase(s);s.base.body.rotation.x=.3;
      const old=s.pelvis.clone().applyQuaternion(s.base.body.quaternion);
      parPelvis(s);const corrected=old.clone().add(s.base.body.position);
      return [pm.root.scale.y*(old.z-s.pelvis.z),corrected.distanceTo(s.pelvis)];
    })()`,context);
    assert(pivot[0]>.23&&pivot[1]<1e-12);
    const frames=vm.runInContext(`(()=>{
      const s=parRig(pm),frames=[];
      for(let frame=0;frame<3;frame++){
        parResetBase(s);
        s.base.body.rotation.set(.3,.42,-.13);
        parPelvis(s);
        parBeginSolve(s);
        if(frame===1){
          nataLegIK(s.work.legR,new THREE.Vector3(.24,.07,.29),0,.04,1,true);
          s.work.body.position.x+=.13;
          s.work.handR.scale.set(.92,1.03,.98);
        }
        parDisplay(s);
        pm.g.updateMatrixWorld(true);
        frames.push(s.bones.map(({bone})=>[...bone.position.toArray(),...bone.quaternion.toArray(),...bone.scale.toArray(),...bone.matrixWorld.elements]));
      }
      return frames;
    })()`,context);
    assert.equal(frames[0].length,15);
    assert.notDeepEqual(frames[0],frames[1]);
    assert.deepEqual(frames[0],frames[2]);
  }});
  console.log('合格　補正1コマを外すと15骨の局所TRS・世界行列が完全一致');
}
release();

// 作業開始時の021cc1a配布本体から同じ計測器・同じ出力順で得た全行のSHA-256。
const {createHash}=require('node:crypto');
const gold=[
  [false,true,false,'4cb2e9f6cad06fceec6e37c2444d91aee3ddb2e6dcba512e05c580f41473d8d1'],
  [true,true,false,'9b5fea6caf723798d6a567406efbb6da8005ca75c6296c67ae9001b8dd8305b2'],
  [true,false,false,'4cb2e9f6cad06fceec6e37c2444d91aee3ddb2e6dcba512e05c580f41473d8d1'],
  [true,true,true,'dde50614b1c5f356552a230891983936ac4c1638389ba75a1acea9f9c0e51774']
];
for(const [on,step,move,expected] of gold){
  const hash=createHash('sha256');let count=0;
  for(const hz of [30,60]) for(const options of Object.values(sequences)){
    const rows=measure(on,step,{...options,glb:true,audit:true,move,frameDt:1/hz});
    hash.update(JSON.stringify(rows));count+=rows.length;
  }
  assert.equal(count,490);assert.equal(hash.digest('hex'),expected);
}
console.log('合格　PAR無効の4設定×490行、旧本体の全項目と一致');

const {flat,incline,metrics}=require('./p3f-nata-control.cjs');
let gripOffset,lookScale=1; // 2026-12-08：PA-R の鉈の見た目の大きさ（PAR_LOOK.scale）。握りを中心に縮めるので、刃元は「握り＋大きさ×（判定の刃元−握り）」に乗る
const enable=({context})=>{vm.runInContext('PAR.on=true',context);lookScale=vm.runInContext('PAR_LOOK.scale',context);gripOffset=vm.runInContext('new THREE.Vector3(...PAR_GRIP.position).multiply(pm.armL.userData.hand.getWorldScale(new THREE.Vector3())).toArray()',context);};
for(const on of [false,true]) for(const hz of [30,60]) for(const ground of [flat,incline]){
  for(const opponent of ['front','none']){
    const options={frameDt:1/hz,ground,opponent,glb:true,audit:true};
    // 2026-12-13：比較試作なし（on=false）の旧初段は、PA-R の1段目 A を使わない設定（PAR.n1=false）で今までどおり確かめる。
    // 既定（PAR.n1=true）では比較試作なしでも A（体の右手のまま）になった（docs/par/independence.md）。それは下の別の確かめ
    const prepOld=on?enable:(ctx)=>{enable(ctx);vm.runInContext('PAR.n1=false',ctx.context);};
    const before=measure(on,true,options),after=measure(on,true,{...options,prepare:prepOld});
    assert.equal(before.length,after.length);
    for(let i=0;i<after.length;i++){
      const row=after[i];for(const key of ['id','t','a0','a1','curve','rootY','fwdOff','hitstop','contact','player'])
        assert.deepEqual(row[key],before[i][key],key+' '+i);
      assert(Object.values(row.joints).flat().every(Number.isFinite));
    }
    assert.equal(after.at(-1).contact.length,opponent==='front'?1:0);
    const m=metrics(after,ground);
    if(on){
      for(const r of after.filter(r=>r.id)){
        const hand=r.joints.handL;
        const mounted=new three.Vector3().fromArray(gripOffset).applyQuaternion(new three.Quaternion().fromArray(hand,3)).add(new three.Vector3().fromArray(hand));
        assert(mounted.distanceTo(new three.Vector3().fromArray(r.grip))<1e-8,'体の右手の握りを全コマで保持');
      }
    }else assert(Math.abs(m.grip-metrics(before,ground).grip)<1e-6,'旧初段（PAR.n1=false）の握りは PA-R なしの旧初段と同じ'); // 2026-12-13：前の期待値（PA-R の中の旧初段の握り）は、持ち替えの不具合を生む経路だったので無くした（docs/par/independence.md）
    if(ground===flat&&opponent==='front'){
      assert(Math.abs(after.at(-1).contact[0]-1/6)<1e-8,'正面初段の命中時計');
      const hits=after.slice(1).filter(r=>r.id&&r.t>=r.a0&&r.t<=r.a1+.02);
      assert(hits.length>0&&lookScale>0&&lookScale<=1);
      if(!on) for(const r of hits){ const g=r.grip,c=r.curve[1],want=g.map((x,j)=>x+lookScale*(c[j]-x));
        assert(Math.hypot(...r.base.map((x,j)=>x-want[j]))<1e-8,'有効区間の刃元（握りを中心に見た目の大きさで縮めた判定の刃元）'); }
    }
  }
}
console.log('合格　Aと従来の判定・移動の全コマ、斜面と平地、30/60 Hz、命中と空振り');
// 2026-12-13：比較試作なし（本編・通常の試遊版）でも、既定（PAR.n1=true）の1段目は A で、全コマ体の右手の握りを保つ。判定・移動・時刻は比較試作なしの旧初段と全コマ同じ
for(const hz of [30,60]) for(const ground of [flat,incline]){
  const options={frameDt:1/hz,ground,opponent:'front',glb:true,audit:true};
  const before=measure(false,true,options),after=measure(false,true,{...options,prepare:enable});
  assert.equal(before.length,after.length);
  for(let i=0;i<after.length;i++) for(const key of ['id','t','a0','a1','curve','rootY','fwdOff','hitstop','contact','player']) assert.deepEqual(after[i][key],before[i][key],'A（比較試作なし）'+key+' '+i);
  for(const r of after.filter(r=>r.id)){
    const hand=r.joints.handL;
    const mounted=new three.Vector3().fromArray(gripOffset).applyQuaternion(new three.Quaternion().fromArray(hand,3)).add(new three.Vector3().fromArray(hand));
    assert(mounted.distanceTo(new three.Vector3().fromArray(r.grip))<1e-8,'比較試作なしでも体の右手の握りを全コマで保持（持ち替えない）');
  }
}
console.log('合格　比較試作なしでも1段目は A（体の右手のまま・持ち替えなし）、判定・移動・時刻は旧初段と全コマ同じ');
// 2026-12-11：PA-R の歩きの速さ（PAR_SPEED）を採用設定にした。speedOn=false が従来の速さ（旧設定の期待値：PA-R の有無で移動が全コマ一致）、
// speedOn=true が採用の速さ（改善設定の期待値：歩き 0.607 倍・警戒歩行 0.5 倍、ほかは同じ。下で別に確かめる）。
function sequence(par,speedOn=false){
  const samples=[];
  measure(true,true,{prepare:({context,P,S,pm,sim})=>{
    const foe=context.enemies[0];foe.z=40;P.readyK=0;
    if(par){enable({context});vm.runInContext('PAR_SPEED.on='+(speedOn?'true':'false'),context);}
    const hol=new three.Group();hol.rotation.set(-.5,0,-.1);
    pm.body.add(hol);context.HOL={hip:hol};
    const rest=hol.rotation.clone(),footHistory=[];
    const tick=(kind,n,speed,near)=>{
      context.inputWorld=()=>({x:0,z:1,mag:speed/6.2});
      for(let i=0;i<n;i++){
        foe.z=P.z+(near?1.9:40);
        sim(1/60);pm.g.updateMatrixWorld(true);
        samples.push([kind,P.x,P.z,P.facing]);
        const feet=pm.legs.map(l=>l.userData.shin.children[0].localToWorld(new three.Vector3(0,-.075,.14)));
        footHistory.push({kind,feet});
      }
    };
    // 敵は遠く、描画用UUIDを含む一連の処理による戦闘乱数の消費を監視する。
    const rng=vm.runInContext('Math',context),saved=rng.random;let calls=0;
    rng.random=()=>{calls++;return .31;};
    try{
      tick('待機',60,0,false);tick('歩き',90,2.4,false);tick('停止',45,0,false);
      tick('構え',60,0,true);
      if(par){
        const w=footHistory.filter(r=>r.kind==='歩き');
        for(const i of [0,1]){
          assert(w.some(r=>r.feet[i].y>.09));
          assert(w.every(r=>r.feet.some(f=>f.y<.021)));
          for(let j=1;j<w.length;j++){
            const a=w[j-1].feet[i],b=w[j].feet[i];
            if(a.y<.02&&b.y<.02)assert(Math.hypot(b.x-a.x,b.z-a.z)<.002,'歩行中の支持点');
          }
        }
        assert(pm.par93.guard>.95);
        assert.notDeepEqual(hol.rotation.toArray(),rest.toArray());
      }
      vm.runInContext("tryAttack('light',P.facing)",context);
      assert(P.atk);
      const targetZ=foe.z;
      context.inputWorld=()=>({x:0,z:0,mag:0});
      do{
        foe.z=targetZ;sim(1/60);samples.push(['初段',P.x,P.z,P.atk?.t,S.hitstop]);
      }while(P.atk);
      tick('戻り',60,0,true);
      tick('構えから歩き',45,2.4,true);
      vm.runInContext('PAR.on=false',context);tick('解除',1,0,true);
      assert.deepEqual(hol.rotation.toArray(),rest.toArray());
      assert.equal(calls,0);
    }finally{rng.random=saved;}
    context.inputWorld=()=>({x:0,z:0,mag:0});
  }});
  return samples;
}
// 旧設定の期待値：従来の速さ（PAR_SPEED.on=false）では、PA-R の有無で移動が全コマ一致（基準は今までと同じ）
const seqOff=sequence(false);
assert.deepEqual(sequence(true,false),seqOff);
console.log('合格　（従来の速さ）一続きの待機・歩行・停止・警戒・再歩行、実移動一致、戦闘乱数0回、鞘の追従と解除');
// 改善設定の期待値：採用の速さ（PAR_SPEED.on=true、PA-R の既定）。足の支持・戦闘乱数・鞘は sequence の中で同じ基準で確かめる。
// 移動は、歩き（敵が遠い）が従来の 0.607 倍・構えからの歩き（敵が 1.9m）が 0.5 倍の速さで、向き・攻撃の時計・ヒットストップ・攻撃の間の移動は従来と同じ
{
  const seqOn=sequence(true,true);
  assert.deepEqual(seqOn.map(r=>r[0]),seqOff.map(r=>r[0]),'並びの種類とコマ数');
  const speed=(seq,kind,last)=>{ const w=seq.map((r,i)=>[r,i]).filter(([r])=>r[0]===kind).slice(-last); const a=w[0][0],b=w.at(-1)[0]; return Math.hypot(b[1]-a[1],b[2]-a[2])/((w.length-1)/60); };
  const rw=speed(seqOn,'歩き',30)/speed(seqOff,'歩き',30), rc=speed(seqOn,'構えから歩き',15)/speed(seqOff,'構えから歩き',15);
  assert(Math.abs(rw-.607)<.01,'歩きの速さの比 '+rw);
  assert(Math.abs(rc-.5)<.02,'構えからの歩きの速さの比 '+rc);
  for(let i=0;i<seqOn.length;i++) if(seqOn[i][0]!=='初段') assert(Math.abs(seqOn[i][3]-seqOff[i][3])<1e-9,'向き '+i);
  const atk=seq=>{ const w=seq.filter(r=>r[0]==='初段'); return w.map(r=>[r[1]-w[0][1],r[2]-w[0][2],r[3],r[4]]); };
  const ao=atk(seqOn),af=atk(seqOff); assert.equal(ao.length,af.length,'初段のコマ数');
  for(let i=0;i<ao.length;i++){ assert(Math.hypot(ao[i][0]-af[i][0],ao[i][1]-af[i][1])<1e-9,'初段の移動 '+i); assert.equal(ao[i][2],af[i][2],'初段の時計 '+i); assert.equal(ao[i][3],af[i][3],'ヒットストップ '+i); }
  console.log(`合格　（採用の速さ）同じ一続きで、歩きの速さの比 ${rw.toFixed(3)}（期待 0.607）・構えからの歩き ${rc.toFixed(3)}（期待 0.5）、向き・初段の移動と時計・ヒットストップは従来と同じ、足の支持・戦闘乱数0回・鞘`);
}

// 歩きの途中から直接押す列。左足が浮いている場合と、右足がすでに前にある場合を含む。
for(const hz of [30,60]) for(const lead of [8,12,21,34]){
  measure(true,true,{prepare:({context,P,pm,sim})=>{
    enable({context});
    context.inputWorld=()=>({x:0,z:1,mag:2.4/6.2});
    for(let i=0;i<lead;i++) sim(1/hz);
    context.inputWorld=()=>({x:0,z:0,mag:0});context.enemies[0].z=P.z+1.9;
    vm.runInContext("tryAttack('light',P.facing)",context);assert(P.atk);
    do{
      sim(1/hz);pm.g.updateMatrixWorld(true);
      const toes=pm.legs.map(l=>l.userData.shin.children[0].localToWorld(new three.Vector3(0,-.075,.14)));
      assert(toes.some(t=>t.y<.021),'歩きからの抜きで少なくとも一足が支持');
    }while(P.atk);
  }});
}
console.log('合格　歩きから直接押す8列、30/60 Hzで支持足を照合');

// 第94回。平地の同じ入力で、立位・支持膝・遊脚を分けて最終姿勢を調べる。
// 当たり判定を変えずに足が滑ったり腰が沈んだりする回帰は、攻撃時計だけでは拾えない。
function postureCycle(hz){
  measure(true,true,{glb:true,prepare:({context,P,pm,sim})=>{
    enable({context});
    const dt=1/hz,foe=context.enemies[0];
    const phase=(seconds,mag,near)=>{
      const rows=[];
      context.inputWorld=()=>({x:0,z:1,mag});
      for(let i=0;i<Math.round(seconds*hz);i++){
        foe.z=P.z+(near?1.9:40);
        sim(dt);
        const feet=pm.legs.map(leg=>{
          const shin=leg.userData.shin,foot=shin.children[0];
          const pos=o=>o.getWorldPosition(new three.Vector3());
          const hip=pos(leg),knee=pos(shin),ankle=pos(foot);
          const bend=hip.clone().sub(knee).angleTo(knee.clone().sub(ankle))*180/Math.PI;
          return {bend,hip:hip.y,toe:foot.localToWorld(new three.Vector3(0,-.075,.14)),
            heel:foot.localToWorld(new three.Vector3(0,-.075,-.06))};
        });
        rows.push(feet);
      }
      return rows;
    };
    const stand=phase(2,0,false).at(-1);
    assert(stand.every(f=>f.bend>=5&&f.bend<=15&&f.hip>.78),'立位の両膝と腰');
    const walk=phase(1.5,.25,false);
    const anchors=[],support=[];
    let maxDrift=0;
    for(const feet of walk){
      assert(feet.some(f=>Math.min(f.toe.y,f.heel.y)<=.02),'歩行中の支持');
      feet.forEach((f,i)=>{
        if(Math.min(f.toe.y,f.heel.y)>.02){anchors[i]=null;return;}
        anchors[i]??=f;
        support.push(f.bend);
        for(const end of ['toe','heel']){
          const start=anchors[i][end],p=f[end];
          maxDrift=Math.max(maxDrift,Math.hypot(p.x-start.x,p.z-start.z));
        }
      });
    }
    const mean=support.reduce((a,b)=>a+b,0)/support.length;
    assert(mean>=5&&mean<=20&&maxDrift<=.04,'支持膝と連続接地区間のずれ');
    const guard=phase(2,0,true).at(-1);
    assert(guard.every(f=>f.bend>=20&&f.bend<=35),'歩きから警戒へ');
    const held=phase(3,0,true);
    assert(held.every(feet=>feet.every((f,i)=>f.toe.distanceTo(guard[i].toe)<.001)),'構えを保つ間の両足');
    const exit=phase(1,.25,false);
    assert(exit.some(feet=>feet.some(f=>f.toe.y>.09)),'構えからの最初の歩行');
    assert(phase(1,0,false).at(-1).every(f=>f.bend>=5&&f.bend<=15),'止まって立位へ');
    context.inputWorld=()=>({x:0,z:0,mag:0});
  }});
}
for(const hz of [30,60]) postureCycle(hz);
console.log('合格　平地30/60 Hz、立位・支持膝・接地4 cm以内、歩きから警戒・足を留めて再歩行・停止');

// 初期服と正式鉈を測る重い検査。通常回帰のほかに --report で比較値を出す。
if(process.argv.includes('--report')){
  const {inspect}=require('./p3f-body-mechanics.cjs');
  const point=a=>new three.Vector3().fromArray(a);
  let referenceContact;
  for(const mode of ['reference','legacy','rightHand']){
    const par=mode!=='reference',rightHand=mode==='rightHand';
    const rows=measure(true,true,{glb:true,audit:true,soles:true,probe:true,prepare:par?env=>{
      enable(env);
      if(!rightHand) env.context.ATK_PROTO.snd='B';
    }:null});
    const m=metrics(rows,flat),frames=inspect(rows,60),hits=rows.at(-1).contact;
    const impact=rows.find(r=>r.t===hits[0]),end=rows.at(-1),unique=rows.filter((r,i)=>!i||rows[i-1].t!==r.t);
    const headFromHip=point(impact.head).sub(point(impact.hip));
    const gaze=new three.Vector3(0,0,1).applyQuaternion(new three.Quaternion().fromArray(impact.joints.head,3));
    const contactPose={
      lean:headFromHip.angleTo(new three.Vector3(0,1,0))*180/Math.PI,
      pitch:Math.asin(gaze.y)*180/Math.PI,
      arm:point(rightHand?impact.freeHand:impact.hand).distanceTo(point(rightHand?impact.shoulderL:impact.shoulder)),
      bladeAhead:impact.metalTip[2]-impact.hip[2]
    };
    if(rightHand){
      const wind=unique.find(r=>r.t>=.08),finish=unique.find(r=>r.t>=.22),land=unique.find(r=>r.t>=.144);
      assert(wind.metalTip[0]<wind.hip[0]&&finish.metalTip[0]>finish.hip[0],'体の右から左へ振り抜く');
      assert(impact.hip[2]>wind.hip[2]&&impact.hip[1]<wind.hip[1],'踏み込む足に腰を送る');
      assert(land.t<hits[0]&&land.toeR[1]<.021,'命中前に体の左足で接地');
      for(const r of unique.filter(r=>r.t>=land.t&&r.t<=.30))
        assert(point(r.toeR).distanceTo(point(land.toeR))<.001,'振り抜きまで同じ地面を踏む');
      assert(Math.abs(contactPose.pitch)<15,'命中時の目線');
    }else if(par){
      assert(contactPose.lean>=referenceContact.lean&&contactPose.arm>=referenceContact.arm,'接触の傾きと腕の伸び');
      assert(contactPose.bladeAhead>=referenceContact.bladeAhead&&Math.abs(contactPose.pitch)<15,'接触の刃先と目線');
    }else referenceContact=contactPose;
    const cosines=[];
    for(let i=1;i<unique.length;i++){
      const a=unique[i-1],b=unique[i];
      if(!a.id||!b.id||a.t<a.a0||b.t>a.a1)continue;
      const mid=r=>point(r.grip).lerp(point(r.metalTip),.5);
      const delta=mid(b).sub(mid(a));
      if(delta.length()/(b.t-a.t)>1.5){
        const edge=new three.Vector3(0,0,1).applyQuaternion(new three.Quaternion().fromArray(a.gripQ));
        cosines.push(delta.normalize().dot(edge));
      }
    }
    const crossings=rows.filter(r=>r.bladeCrossings.length).map(r=>[r.t,r.bladeCrossings]);
    console.log(JSON.stringify({mode,hits,active:[impact.a0,impact.a1],travel:point(end.player).distanceTo(point(rows[0].player)),
      drift:[m.L.largest,m.R.largest],crossings,cosines,baseError:m.baseError,tipError:m.tipError,metalTipError:m.metalTipError,
      contactPose,visibleBlade:impact.visibleBlade,returnJump:m.final,
      frames:frames.filter((f,i)=>!i||f.t!==frames[i-1].t).map(f=>({t:f.t,support:f.support,hip:f.hip,com:f.com,margin:f.margin,toeL:f.toeL,toeR:f.toeR}))}));
    if(par) assert.equal(crossings.length,0);
    if(mode==='legacy') assert(cosines.every(c=>c>0));
  }
  console.log('合格　正式鉈と初期服の線分交差、旧試作の刃向き、新初段の支持と振り抜き');
}

// 第95回。装備の切替と敗北は次の描画を待たずに発生する。本編の入口で親と局所座標を調べる。
measure(false,true,{prepare:({context,P,S,pm,sim})=>{
  const html=require('node:fs').readFileSync(require('node:path').join(__dirname,'../index.html'),'utf8');
  const run=code=>vm.runInContext(code,context);
  function load(start,end){
    const i=html.indexOf(start),j=html.indexOf(end,i+start.length);
    assert(i>=0&&j>i,start);
    run(html.slice(i,j));
  }
  Object.assign(context,{F4:{},G47S:[],G47:{},prog:{arms:{nata2:1,axeStone:1},gear:{equip:{}}},
    makeWeapon:()=>new three.Group(),p3fBattle:null,p3fFx:null,stats:{deaths:0,hunt:{}},
    p3fState:()=>null,ev:{},bossActive:false,$:()=>({}),TRUCK_SEAT:{x:-.4,y:1.31,z:.6}});
  pm.setWear=()=>{};context.f60WearOf=()=>({});
  Object.assign(context.WEAPONS,{nata2:{},axeStone:{}});
  load('const WMESH={};','// ---- 新しい武器');
  load('const INKC=','function inkInst(');
  load('function f47ApplyVisual(','function f47Equip(');
  load('const SEAT_POSE=','// いま見せる形');
  load('function playerDie(reason)','// 2026-12-02 総監督');
  const hol=new three.Group();pm.body.add(hol);hol.position.set(-.25,.79,-.03);hol.rotation.set(-.5,0,-.1);
  context.HOL={hip:hol};context.TRUCK.m=new three.Group();
  const original=hol.position.toArray().concat(hol.quaternion.toArray());
  const hand=run('weaponPivot'),weapon=run('WMESH.nata2=weaponMesh');
  // 2026-12-09：手に持つ鉈の模型の代わり（鉈の見え方の写しが作られ、試作を外すと元に戻ることを確かめる）
  const body=new three.Mesh(new three.BoxGeometry(.05,1.3,.2).translate(0,-.6,0),new three.MeshToonMaterial());weapon.add(body);
  const look=()=>weapon.children.find(o=>o.userData.parLook);
  const wantLook=run('PAR_NATA_LOOK.blade!==1||PAR_NATA_LOOK.handle!==1||PAR_NATA_LOOK.ink>0'),k=run('PAR_LOOK.scale');
  const tick=()=>sim(1/60);
  function enter(){
    run('PAR.on=true');tick();
    assert.equal(hand.parent,pm.armL.userData.hand);
    assert.equal(weapon.parent,hand);
    assert(hol.position.x>0||run('!!PAR_SHEATH.mount'));
    // 見た目の大きさ（握りと鞘の口を中心に縮める）と鉈の見え方は、試作の間だけ
    assert(Math.abs(hand.scale.x-k)<1e-12&&Math.abs(hol.scale.x-k)<1e-12);
    if(wantLook){assert(look()&&look().visible&&!body.visible);if(run('PAR_NATA_LOOK.ink>0')) assert(look().children.some(o=>o.userData.isOutline));}else assert(!look()||!look().visible);
  }
  function restored(){
    assert.equal(hand.parent,pm.armR.userData.hand);
    assert.equal(hand.position.lengthSq(),0);
    assert.deepEqual(hol.position.toArray().concat(hol.quaternion.toArray()),original);
    assert.equal(pm.par93,null);
    assert.equal(hand.scale.x,1);assert.equal(hol.scale.x,1);
    assert(body.visible&&(!look()||!look().visible));
  }
  enter();run('PAR.on=false');tick();restored();
  enter();P.weapon='axeStone';run('showWeapon(P.weapon)');restored();
  assert.equal(run('weaponMesh.parent'),hand);tick();restored();
  P.weapon='nata2';run('showWeapon(P.weapon)');enter();
  run('f47ApplyVisual()');restored();
  enter();context.TRUCK.drive=true;run('truckSeatPose()');restored();
  assert.equal(hand.visible,false);context.TRUCK.drive=false;run('truckSeatOff()');
  assert.equal(hand.visible,true);
  enter();run('playerDie("health")');restored();assert(P.dead);
  S.mode='playing';P.dead=false;
  enter();run('PAR.n1=false');run("tryAttack('light',P.facing)");tick(); // 旧初段（PAR.n1=false）は体の左手
  assert.equal(hand.parent,pm.armR.userData.hand);
  assert.equal(weapon.parent,run('weaponRig'));
  assert(Math.abs(run('weaponRig.scale.x')-k)<1e-12);
  while(P.atk) tick();
  run('PAR.n1=true;P.lastMv=null;P.lastMvEnd=-9');enter();run("tryAttack('light',P.facing)");tick(); assert.equal(run('P.atk.id'),'N1'); // 既定（PAR.n1=true）は比較試作なしでも A＝体の右手のまま
  assert.equal(hand.parent,pm.armL.userData.hand);
  while(P.atk){ tick(); assert.equal(hand.parent,pm.armL.userData.hand); }
  enter();run('PAR.on=false');tick();restored();
}});
console.log('合格　装備・敗北等の表示復元。旧初段（PAR.n1=false）は体の左手、復帰で右手。既定の1段目は比較試作なしでも体の右手のまま');

// 第96回。初段だけが右手保持。予約が発火したコマで旧2段目への出口を通る。
measure(true,true,{prepare:({context,P,pm,sim})=>{
  enable({context});
  const run=code=>vm.runInContext(code,context),pivot=run('weaponPivot'),blade=run('weaponMesh');
  for(let i=0;i<60;i++)sim(1/60);
  run("tryAttack('light',0)");
  let i=0;
  while(P.atk?.id==='N1'&&i<30){
    if(i===3) run("tryAttack('light',0)");
    sim(1/60);i++;
    if(P.atk?.id==='N1'){
      assert.equal(pivot.parent,pm.armL.userData.hand);
      assert.equal(blade.parent,pivot);
    }
  }
  assert.equal(i,10);assert.equal(P.atk?.id,'N2');
  assert.equal(pivot.parent,pm.armR.userData.hand);
  assert.equal(blade.parent,run('weaponRig'));
  while(P.atk)sim(1/60);
  P.lastMv=null;
}});
console.log('合格　体の右手のまま初段。早押し10コマ目で旧2段目へ接続（KI-02）');
