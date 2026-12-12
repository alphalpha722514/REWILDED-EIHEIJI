// 描画直前の骨と武器を、実際の classic の親子・r128・本編の姿勢適用順で測る。
// node tests/p3f-nata-pose.cjs --frames で、各コマの世界座標を JSON で出す。
// --compare 旧本体.html で、同じ計測器で試作OFFの全行とONの命中窓を旧版と照合する。
// --compare-json は --reference の出力を直接読む。
// --soles を加えると、初期服のスキン付き靴の描画頂点で最低高も検査する。
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const refArg=process.argv.indexOf('--reference');
const reference=refArg<0?null:process.argv[refArg+1];
if(refArg>=0&&!reference) throw Error('--reference の後に旧本体のHTMLを指定してください');
const html = fs.readFileSync(path.resolve(root,reference||'index.html'), 'utf8');
function section(begin, end, start = 0) {
  const i = html.indexOf(begin, start), j = html.indexOf(end, i + begin.length);
  assert(i >= 0 && j > i, begin);
  return html.slice(i, j);
}
// 同梱済みの r128 を使うため、オフラインでもパッケージの取得は不要。
const study = fs.readFileSync(path.join(root, 'previews/boar-study/index.html'), 'utf8');
const library = [...study.matchAll(/<script>([\s\S]*?)<\/script>/g)].find(m => m[1].includes('Three.js Authors'));
const three = {};
const sharedMath=vm.runInNewContext('Math');
vm.runInNewContext(library[1], {exports: three, module: {exports: three}, Math:sharedMath});
assert.equal(three.REVISION, '128');
const rig = html.indexOf('function makeHumanClassic(o)');
const bonesOnly = [
  'function player(o){',
  section('const gi=o.girth', '// ---- 体の部品', rig),
  section('const B={}; const mk=', 'const bones=', rig),
  section('const armL=B.armL', 'let setWear', rig),
  'return {g,root,body:B.body,chest:B.chest,head:B.head,armL,armR,legs,restHip:0,soft:{},classic:true,rigid:true};}'
].join('\n');
const skinnedBody = [
  section('function hash3(', '\n'),
  section('const SDF={','// v0.48:'),
  section('const BONE_NAMES=', '// 肘・膝'),
  section('function makeHumanClassic(', '// v0.54 差し替え:'),
  'function player(o){const m=makeHumanClassic(o);m.classic=m.rigid=true;m.restHip=0;return m;}'
].join('\n');
const source = [
  html.includes('function withFxRandom(fn)')?section('function withFxRandom(fn)', '\n'):'',
  section('const CLASSIC_PLAYER_OPTS=', '// v0.60'),
  section('const MV=o=>','// ---- スタミナ ----'),
  section('const FAM=', 'const FAM_NAME='),
  section('const SCALE_ARMS=', 'const SCALE_ARM_COST='),
  section('const WSPD=', 'const WPOISE='),
  section('function pickMove(', 'function wantsChop('),
  section('function makeAtk(', '// 比較試作：刃の当たった所'),
  section('function endAttack(', '// ---- スタミナの輪'),
  section('function tryAttack(', '// 2026-12-03 鉈'),
  section('function tryDodge(', 'function eat('),
  section('function f47WeaponScale(', '// 主人公から見た位置'),
  section('const D2R=', '// 武器の残像（先端'),
  section('function startAttack(', '// v0.58：攻撃の向き'),
  section('function f11Sim(', '// 獣を消したとき'),
  section('const easeOut=t=>', '// 主人公の動き：'),
  section('const easeOutExpo=', 'function poseMix('),
  section('function softPose(', '// v0.47：武器ディテール'),
  section('function poseMix(', '\n'),
  section('function animatePlayer(', 'function updateNPCs('),
  section('const CAM={','\n'),section('const cam={','function camPitchScene('),
  section('function camPitchScene(', 'function resetCamPitch('),
  section('const _cv=new THREE.Vector3()', '\n'),
  section('function updateCamera(', '// ================= ループ')
].join('\n');
const noop = () => {};
const v = (x,y,z) => new three.Vector3(x,y,z);
const dt = 1/60;
// 高価な初期服の形は一度だけ生成し、各走行で新しい骨にバインドする。
let skinTemplate;
function attachSkin(pm,context){
  skinTemplate??=vm.runInContext('(()=>{'+skinnedBody+'\nreturn player(CLASSIC_PLAYER_OPTS);})()',context);
  const src=skinTemplate.skin;
  pm.skin=new three.SkinnedMesh(src.geometry,src.material);
  pm.root.add(pm.skin);
  pm.root.updateMatrixWorld(true);
  const bones=src.skeleton.bones.map(b=>pm.body.getObjectByName(b.name));
  pm.skin.bind(new three.Skeleton(bones));
  pm.parts=skinTemplate.parts;
}
// 正式なLv2で表示されるGLBの鋼の先端。ゲームのWTIP測定点と区別する。
function readNataTip(){
  const file=fs.readFileSync(path.join(root,'assets/models/weapons/normal/nata/game/nata_normal.glb'));
  const size=file.readUInt32LE(12), gltf=JSON.parse(file.subarray(20,20+size));
  const positions=gltf.accessors[gltf.meshes[0].primitives[0].attributes.POSITION];
  const view=gltf.bufferViews[positions.bufferView], start=28+size+(view.byteOffset||0)+(positions.byteOffset||0);
  let tip;
  for(let i=0;i<positions.count;i++){
    const at=start+i*(view.byteStride||12), y=file.readFloatLE(at+4);
    if(!tip||y<tip[1]) tip=[file.readFloatLE(at),y,file.readFloatLE(at+8)];
  }
  return tip.map(x=>x*1.046);
}
let nataTip;
function measure(on, step, {combo=false, kind='light', weapon='nata2', frameDt=dt,queueOffset=.01,chainAim=0,soles=false,ground=()=>0,
    lock=true,ik=true,stance=false,prepare=null,move=false,distance=1.9,bodyContact=false,obstacle=null,opponent='front',skinGround=false,glb=false,audit=false,probe=false,interrupt=null,timing=null}={}) {
  const P={weapon,r:.5,facing:0,x:0,z:0,walk:0,readyK:1,stagger:0,st:100,full:100,dur:100,blob:true};
  const S={mode:'playing',time:0,hitstop:0,shake:0};
  const foe={id:1,type:'monkey',x:0,z:distance,r:.45,state:'stun'};
  if(opponent==='dead') foe.state='dead';
  if(opponent==='behind') foe.z=-1.9;
  const enemies=opponent==='none'?[]:[foe];
  if(opponent==='multiple') enemies.push({...foe,id:2,x:-.55});
  const contact=[];
  const camera=new three.PerspectiveCamera(64,960/540,.1,500);
  // 入力・攻撃時計・踏み込み・軌跡判定・止め・描画姿勢は本編。
  // 地形と障害物は条件ごとに指定する。音・粒子・HUD・敵AIは動かさない。
  const context=vm.createContext({THREE:three,Math:sharedMath,scene:new three.Scene(),P,S,enemies,
    camera,P3A:{},bossE:null,camFoe:()=>enemies[0]||null,camObstruct:()=>1,camPitchSettings:{sens:0},
    CAM_PITCH_SENS:[{gain:1}],FX_RNG:()=>.5,vibrate52:noop,torches:[],NPCS:[],fadeables:[],fadeForest:noop,p3fSight:noop,
    toneTex:null,shadowBlob:noop,ATK_PROTO:{on,step,move,lock,ik},TAU:2*Math.PI,groundH:ground,dist:(x,z,u,w)=>Math.hypot(x-u,z-w),
    lerp:(a,b,t)=>a+(b-a)*t,clamp:(x,a,b)=>Math.min(b,Math.max(a,x)),angDiff:(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a)),
    slashTick:noop,updateDebug:noop,f48Plant:noop,trail2:{},TRUCK:{},SZR:{},P3D:{},WEAPONS:{},
    bossCinema52:()=>false,stfCutOn:()=>false,f4Busy:()=>false,wantsChop:()=>false,swapOpen:()=>false,
    f4DropAll:noop,spawnParticles:noop,f4AttachChop:noop,sfx:noop,atkProtoHit:noop,damageEnemy:()=>contact.push(P.atk.t),weaponDmg:()=>18,
    p3cWear:()=>1,attackAimNow:aim=>aim??0,heavyRing:new three.Group(),f31Stam:mv=>mv.stam,spendSt:noop,
    f78Wpn:()=>null,equippedWeapon:()=>({}),updateStamina:noop,updateF6C:noop,inputWorld:()=>({x:0,z:0,mag:0}),
    held:{},keys:new Set(),mouse:{},f4SpeedMul:()=>1,carrySpeedMul:()=>1,f47Stats:()=>({speed:0,dodge:0}),
    resolve:noop,f7Update:noop,F11:{},F11D:{rawMax:.25,subDt:.05},updateSuzuki:noop,updateEnemies:noop,
    updateNPCs:noop,updateWorld:noop,updateEvent:noop,updateProgress:noop,stfUpdate:noop});
  if(obstacle){
    // 本編のグリッド・円と箱の衝突・座標の押し戻しをそのまま使用する。
    Object.assign(context,{REG:{},BOUNDS:{minX:-50,maxX:50,minZ:-50,maxZ:50},isWater:()=>false});
    vm.runInContext(section('const boxes=[];', 'function pointBoxDist('),context);
    context.barrier=vm.runInContext('addBox',context)(0,obstacle.z+.1,10,.2,obstacle.tag);
  }
  if(bodyContact){
    const contactCode=section('    const d=dist(e.x,e.z,P.x,P.z), rs=e.r+P.r;', '    if(e.pushV)');
    context.updateEnemies=vm.runInContext('(dt)=>{for(const e of enemies){if(e.state!=="dead"&&!e.removed){'+contactCode+'}}}',context);
  }
  const {pm,mesh,sim,press,blade,hit,updateView}=vm.runInContext(bonesOnly+'\n'+source+`
    const pm=player(CLASSIC_PLAYER_OPTS), weaponPivot=new THREE.Group(); let weaponMesh=new THREE.Group();
    pm.armR.userData.hand.add(weaponPivot);weaponPivot.add(weaponMesh);weaponMesh.scale.setScalar(f47WeaponScale(P.weapon));
    scene.add(pm.g);cam.yaw=0;cam.foe=camFoe();
    ({pm,mesh:weaponMesh,sim:f11Sim,updateView:updateCamera,press:tryAttack,blade:weaponWorld,hit:swingPts})`,context);
  // 診断スイッチのない第89回にも同じ比較を適用する。旧HTMLは書き換えない。
  if(reference&&(!ik||!lock)&&!html.includes('ATK_PROTO.ik===false')){
    vm.runInContext(`const solveReferenceLeg=nataLegIK;
      nataLegIK=function(leg,toe,...rest){
        if(!ATK_PROTO.ik) return;
        if(!ATK_PROTO.lock){
          leg.userData.shin.children[0].localToWorld(nataAnkle.set(0,-.075,.14));
          const lift=toe.y-groundH(toe.x,toe.z);
          toe.set(nataAnkle.x,groundH(nataAnkle.x,nataAnkle.z)+lift,nataAnkle.z);
        }
        solveReferenceLeg(leg,toe,...rest);
      }`,context);
  }
  if(glb) mesh.userData.wglb=weapon;
  if(timing){
    context.timedPose=(fn,dt,spd)=>{
      const t=process.hrtime.bigint(); fn(dt,spd);
      if(P.atk) timing.push(Number(process.hrtime.bigint()-t)/1000);
    };
    vm.runInContext('const originalPose=animatePlayer; animatePlayer=(dt,spd)=>timedPose(originalPose,dt,spd)',context);
  }
  if(soles) attachSkin(pm,context);
  // 2026-12-12：本編の既定が PA-R 有効になった（docs/par/adoption.md）。この計測器の基準は今までどおり PA-R 無効の旧仕様（試作の鉈の比較）で、
  // PA-R を測る時は prepare で有効にする（tests/par-pose.cjs の enable）。期待値は変えていない。
  vm.runInContext('if(typeof PAR!=="undefined") PAR.on=false',context);
  if(prepare) prepare({context,P,S,pm,sim});
  for(let i=0;i<36;i++){sim(dt);updateView(dt);}
  const wp = object => object.getWorldPosition(v()).toArray();
  const rows=[],bones=[];
  pm.body.traverse(b=>{if(b.isBone) bones.push(b);});
  // 靴メッシュのうち実際の描画に含まれる頂点。初期服の左右は別々に生成される。
  let shoeVertices;
  if(soles){
    const g=pm.skin.geometry, visible=new Set(g.index.array.subarray(0,g.drawRange.count));
    shoeVertices=pm.parts.filter(p=>p.name==='shoes').map(p=>[...new Set(p.tl)].filter(i=>visible.has(i)));
    assert(shoeVertices.length===2&&shoeVertices.every(ids=>ids.length));
  }
  function sample() {
    const a=P.atk,t=a?.t??null;
    pm.g.updateMatrixWorld(true);
    const [L,R]=pm.legs;
    const ankle=L.getObjectByName('footL');
    const localPoint=(bone,x,y,z)=>bone.localToWorld(v(x,y,z)).toArray();
    const soleClearance=skinGround?[]:undefined;
    const soleY=shoeVertices?.map(indices=>{
      let y=Infinity,clearance=Infinity;
      const vertex=v();
      for(const i of indices){
        pm.skin.boneTransform(i,vertex).applyMatrix4(pm.skin.matrixWorld);
        y=Math.min(y,vertex.y);
        if(skinGround) clearance=Math.min(clearance,vertex.y-ground(vertex.x,vertex.z));
      }
      if(skinGround) soleClearance.push(clearance);
      return y;
    });
    camera.updateMatrixWorld(true);
    const project=point=>{
      const p=v().fromArray(point).project(camera);
      return [(p.x+1)*480,(1-p.y)*270];
    };
    const [base, tip]=blade().map(p=>p.toArray());
    const support=localPoint(mesh,0,.13,0); // 柄頭側の左手首の目標
    const screen={head:project(wp(pm.head)),hand:project(wp(pm.armR.userData.hand)),tip:project(tip),
      shoulder:project(wp(pm.armR)),elbowL:project(wp(pm.armL.userData.fore)),elbowR:project(wp(pm.armR.userData.fore))};
    // 背面カメラから、模型の刃元〜先の等間隔11点へ視線を通す。
    // 地形・HUD・敵は含めず、初期服の主人公自身が遮った点だけを数える。
    let visibleBlade;
    if(soles&&a?.id==='N1'&&[4,9,16].includes(rows.length-1)){
      const ray=new three.Raycaster(),[base,tip]=blade();
      visibleBlade=0;
      for(let i=0;i<=10;i++){
        const direction=v().lerpVectors(base,tip,i/10).sub(camera.position);
        ray.far=direction.length()-.0001;
        ray.set(camera.position,direction.normalize());
        if(!ray.intersectObject(pm.skin).length) visibleBlade++;
      }
    }
    // 本編の初期服のスキンに対し、刃元〜先端の線分を両側から通す。指や刃の体積は含まない。
    const metalTip=glb&&audit?localPoint(mesh,...(nataTip??=readNataTip())):null;
    const bladeCrossings=new Set();
    if(probe&&pm.skin&&a){
      const ray=new three.Raycaster(), indices=pm.skin.geometry.attributes.skinIndex,weights=pm.skin.geometry.attributes.skinWeight;
      for(const [from,to] of [[base,tip],[tip,base],[base,metalTip||tip],[metalTip||tip,base]]){
        const direction=v().fromArray(to).sub(v().fromArray(from));
        ray.far=direction.length(); ray.set(v().fromArray(from),direction.normalize());
        for(const h of ray.intersectObject(pm.skin)){
          const id=h.face.a; let joint=0;
          for(let j=1;j<4;j++) if(weights.array[4*id+j]>weights.array[4*id+joint]) joint=j;
          bladeCrossings.add(pm.skin.skeleton.bones[indices.array[4*id+joint]].name);
        }
      }
    }
    const joints=Object.fromEntries(bones.map(b=>[b.name,[...wp(b),...b.getWorldQuaternion(new three.Quaternion()).toArray()]]));
    const supportTarget=glb?localPoint(mesh,0,.22,0):localPoint(mesh,-.078,.105,0);
    const extra=audit?{
      metalTip,bladeCrossings:[...bladeCrossings],drawn:wp(pm.g),facing:P.facing,aim:a?.aimAngle??P.facing,
      gripQ:mesh.getWorldQuaternion(new three.Quaternion()).toArray(),
      wrist:pm.armR.userData.hand.rotation.toArray().slice(0,3),
      palm:localPoint(pm.armR.userData.hand,.012,-.075,.005),
      palmL:localPoint(pm.armL.userData.hand,-.012,-.075,.005),
      gripLoad:!!pm.motion47.feet,
    }:{};
    rows.push({...extra,supportTarget,joints,soleY,soleClearance,visibleBlade,screen,a0:a?.a0,a1:a?.a1,frame:rows.length-1,id:a?.id??null,t,hitstop:S.hitstop,contact:[...contact],
      rootY:a?.rootY,fwdOff:a?.fwdOff,hipTurn:pm.body.rotation.y,chestTurn:pm.chest.rotation.y,player:[P.x,0,P.z],hand:wp(pm.armR.userData.hand),freeHand:wp(pm.armL.userData.hand),
      grip:wp(mesh),support,base,tip,curve:P.atk?hit(P.atk,t).slice(0,3).map(p=>p.toArray()):null,
      body:wp(pm.body),hip:v().fromArray(wp(L)).lerp(v().fromArray(wp(R)),.5).toArray(),
      chest:wp(pm.chest),head:wp(pm.head),shoulder:wp(pm.armR),elbow:wp(pm.armR.userData.fore),shoulderL:wp(pm.armL),elbowL:wp(pm.armL.userData.fore),
      kneeL:wp(L.userData.shin),kneeR:wp(R.userData.shin),ankle:wp(ankle),
      heel:localPoint(ankle,0,-.075,-.06),toe:localPoint(ankle,0,-.075,.14),
      heelR:localPoint(R.getObjectByName('footR'),0,-.075,-.06),toeR:localPoint(R.getObjectByName('footR'),0,-.075,.14)});
  }
  sample();
  if(stance){
    for(let i=0;i<46;i++){sim(frameDt);updateView(frameDt);sample();}
    return rows;
  }
  press(kind,0);
  assert(P.atk,'攻撃開始');
  const queued=new Set(), next=combo===true?{N1:'light',N2:'light'}:combo;
  for(let i=0;i<Math.ceil(3/frameDt)&&P.atk;i++){
    const a=P.atk;
    if(next?.[a.id]&&a.t>=a.chainT+queueOffset&&!queued.has(a.id)){
      press(next[a.id],chainAim);
      queued.add(a.id);
    }
    if(interrupt&&interrupt({i,P,S,pm,mesh,sim,context,sample,frameDt})) break;
    sim(frameDt);updateView(frameDt);sample();
  }
  if(!interrupt) assert(!P.atk,'攻撃終了');
  return JSON.parse(JSON.stringify(rows));
}
const sequences={
  single:{}, heavy:{kind:'heavy'}, double:{combo:{N1:'light'}}, chain:{combo:true},
  thrust:{combo:{N1:'heavy'}}, spin:{combo:{N1:'light',N2:'heavy'}}
};
if(require.main!==module){ module.exports={measure,sequences,three}; return; }
const withSoles=process.argv.includes('--soles');
const samples={};
for(const [name,options] of Object.entries(sequences)){
  for(const [mode,on] of [['off',false],['on',true]]){
    samples[name+'_'+mode]=measure(on,true,{...options,soles:withSoles});
  }
}
const {single_off:off,single_on:on,chain_on:chain,heavy_on:heavy,double_on:double}=samples;
// 第86回の --reference / --frames の off, on, chain を残す。
const results={off,on,chain,...samples};
if(reference){
  console.log(JSON.stringify(results));
  return;
}
const gap=(a,b)=>v().fromArray(a).distanceTo(v().fromArray(b));
const at=(rows,id,t)=>rows.find(r=>r.id===id&&Math.abs(r.t-t)<.0001);
function sameCombat(before,after){
  assert.equal(after.length,before.length);
  for(const [i,row] of after.entries()){
    for(const key of ['id','t','a0','a1','hitstop','contact','rootY','fwdOff','player','curve'])
      assert.deepEqual(row[key],before[i][key],key+' f'+row.frame);
    assert(Object.values(row.joints).every(j=>j.every(Number.isFinite)), '最終骨 f'+row.frame);
    if(row.id&&row.t>=row.a0&&row.t<=row.a1+.02){
      for(const key of ['base','tip','grip']) assert(gap(row[key],before[i][key])<1e-9,key+' 命中窓 f'+row.frame);
      assert(gap(row.base,row.curve[1])<1e-9,'刃元と判定線');
      // WTIPの模型先端は判定線からローカルZに .08。刃の幅に伴う既存の差。
      assert(Math.abs(gap(row.tip,row.curve[2])-.08*.64)<1e-9,'刃先と判定線');
    }
    if(i>0&&row.id&&before[i-1].t===row.t&&before[i-1].id===row.id){
      assert.deepEqual(row.joints,after[i-1].joints,'止めの最終骨');
      assert.deepEqual(row.tip,after[i-1].tip,'止めの刃');
    }
  }
}
for(const [name,options] of Object.entries(sequences)){
  sameCombat(samples[name+'_off'],samples[name+'_on']);
  assert.deepEqual(measure(true,false,{...options,soles:withSoles}),samples[name+'_off'],'step無効 '+name);
}
// 腰を高くした案Aはその構えへ戻る。試作OFFの座標は --compare で旧版と全行照合する。
for(const key of ['base','tip','body','chest','head','hand']){
  const first=on[0],last=on.at(-1);
  assert(gap(first[key].map((n,i)=>n-first.player[i]),last[key].map((n,i)=>n-last.player[i]))<.012,key+' 構えへ復帰');
}
assert(on.at(-1).contact.length===1,'単発は1回命中');
const touch=on.find(r=>r.contact.length);
assert(Math.abs(touch.t-1/6)<1e-9);
assert.equal(on.filter(r=>r.t===touch.t).length,5);
const maxGrip=rows=>Math.max(...rows.filter(r=>r.id).map(r=>gap(r.hand,r.grip)));
assert(maxGrip(on)<.008&&maxGrip(chain)<.008,'握りと手首');
const early=measure(true,true,{combo:true,queueOffset:-.05});
sameCombat(measure(false,true,{combo:true,queueOffset:-.05}),early);
assert(early.some(r=>r.id==='N2'&&r.t===0&&r.contact.length===1),'先行入力した段が初段の接触と同じコマに始まる');
assert(maxGrip(measure(true,true,{frameDt:1/240,weapon:'nata3'}))<.008,'高速の鉈');
const wind=on.find(r=>r.frame===4);
assert(wind.hip[0]<-.05&&touch.hip[0]>.05&&wind.hip[1]>touch.hip[1], '左足で溜め、右足へ腰を送って受ける');
assert(wind.toeR[1]-touch.toeR[1]>.06&&wind.toe[1]<.02,'左足を残し、右足を接触前に着ける');
for(const id of ['N2','N3']){
  const i=chain.findIndex(r=>r.id===id), previous=chain[i-1], entry=chain[i];
  assert(i>0&&entry.t===0);
  assert(Math.abs(previous.hipTurn-entry.hipTurn)<1e-8&&Math.abs(previous.chestTurn-entry.chestTurn)<1e-8);
  for(const key of ['hand','hip','chest','head','kneeL','kneeR']){
    const delta=entry[key].map((n,j)=>n-entry.player[j]);
    assert(gap(delta,previous[key].map((n,j)=>n-previous.player[j]))<.04,key+' '+id);
  }
}
for(const options of [{weapon:'axeStone'},{weapon:'axeStone',kind:'heavy'},{weapon:'club',kind:'heavy'}])
  assert.deepEqual(measure(true,true,options),measure(true,false,options),'別系統 '+options.weapon);
const height=(r,key)=>r[key][1];
const raised=at(heavy,'NH0',.35),land=at(heavy,'NH0',29/60);
assert.equal(heavy.at(-1).contact.length,1);
assert(land.contact.length===1&&Math.abs(land.contact[0]-29/60)<1e-9);
assert(raised.hand[1]>raised.head[1]+.25&&raised.freeHand[1]>raised.head[1]+.20,'頭上で両手が柄を支える');
assert(Math.abs(raised.screen.elbowL[0]-raised.screen.elbowR[0])>15,'背面で両肘が分かれる');
assert(raised.screen.shoulder[1]+50<land.screen.shoulder[1]&&height(raised,'hip')-height(land,'hip')>1,'振り下ろしの肩と腰の落差');
for(const r of heavy.filter(r=>r.t>=.09&&r.t<=.58)) assert(gap(r.supportTarget,r.freeHand)<.008,'柄頭側の左手 f'+r.frame);
for(const [name,id,until,count,hitAt] of [['thrust_on','NH1',.32,2,11/60],['spin_on','NH2',.42,3,13/60]]){
  const rows=samples[name], contacts=rows.at(-1).contact;
  assert.equal(contacts.length,count);
  assert(Math.abs(contacts.at(-1)-hitAt)<1e-9);
  for(const r of rows.filter(r=>r.id===id&&r.t>=.09&&r.t<=until)) assert(gap(r.supportTarget,r.freeHand)<.008,'連続強攻撃の左手 '+id);
}
for(const rows of [on,double,chain,heavy,samples.thrust_on,samples.spin_on]){
  assert(gap(rows.at(-1).tip,rows.at(-2).tip)<.005,'手持ちへ戻る刃先');
  assert(maxGrip(rows)<.008,'右の握り');
}
const turn=at(chain,'N2',10/60),cut=at(chain,'N3',8/60);
assert.deepEqual(chain.at(-1).contact,[1/6,1/6,8/60]);
const returnWind=at(chain,'N2',5/60), high=at(chain,'N3',.10);
assert(returnWind.hip[0]>.09&&turn.hip[0]<-.05,'返しで右から左へ腰を移す');
assert(high.hip[1]-cut.hip[1]>.25&&cut.screen.head[1]-high.screen.head[1]>12,'袈裟の斜めの落差');
for(const r of [land,turn,cut]){
  for(const key of ['toe','heel','toeR','heelR']) assert(Math.abs(r[key][1])<.025,'着地 '+r.id+' '+key);
}
for(const [id,rows,t0,t1] of [['NH0',heavy,29/60,.55],['N2',double,.15,.20],['N3',chain,8/60,.15]]){
  const first=at(rows,id,t0);
  for(const r of rows.filter(r=>r.id===id&&r.t>=t0-1e-9&&r.t<=t1)){
    assert(gap(first.toe,r.toe)<.010,'つま先を支点にした足の滑り '+id);
  }
}
results.early=early;
if(withSoles){
  results.soles=on.map(({frame,t,soleY,visibleBlade})=>({frame,t,soleY,visibleBlade}));
  const atFrame=frame=>on.find(r=>r.frame===frame);
  assert(atFrame(3).soleY[1]>.06&&atFrame(3).soleY[0]<.015,'初段、溜めで前の靴だけを浮かす');
  for(const r of [atFrame(7),land,turn,cut,at(chain,'N3',17/60)])
    assert(r.soleY.every(y=>Math.abs(y)<.015),'靴の描画頂点が地面の1.5cm以内 '+r.id+' f'+r.frame+' '+r.soleY);
  assert(Math.abs(atFrame(16).soleY[1])<.015,'初段の振り抜きの前足');
  assert(atFrame(9).visibleBlade>=6,'初段の接触で刃の半分以上の測定点に背面から視線が通る');
}
const savedRows=process.argv.indexOf('--compare-json');
const compareArg=savedRows>=0?savedRows:process.argv.indexOf('--compare');
if(compareArg>=0){
  const file=process.argv[compareArg+1];
  assert(file,'--compare の後に旧本体のHTMLを指定してください');
  const args=[__filename,'--reference',file];
  if(withSoles) args.push('--soles');
  const old=JSON.parse(savedRows>=0?fs.readFileSync(file):require('node:child_process').execFileSync(process.execPath,args,{maxBuffer:64*1024*1024}));
  for(const name of Object.keys(sequences)){
    assert.deepEqual(samples[name+'_off'],old[name+'_off'],'変更前後の試作なし全行 '+name);
    sameCombat(old[name+'_on'],samples[name+'_on']);
  }
}
if(process.argv.includes('--frames')) console.log(JSON.stringify(results));
else console.log('合格　鉈6入力列の毎コマの最終骨・描画刃と判定刃・時刻と命中数・止め・試作の切り替え。NH0の両手と着地、N2とN3の接触・受け継ぎ、通常手持ちへの復帰'+(withSoles?'・靴の描画頂点':''));
