// 描画直前の骨と武器を、実際の classic の親子・r128・本編の姿勢適用順で測る。
// node tests/p3f-nata-pose.cjs --frames で、各コマの世界座標を JSON で出す。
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
vm.runInNewContext(library[1], {exports: three, module: {exports: three}});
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
  section('const CLASSIC_PLAYER_OPTS=', '// v0.60'),
  section('const MV=o=>','// ---- スタミナ ----'),
  section('const FAM=', 'const FAM_NAME='),
  section('const SCALE_ARMS=', 'const SCALE_ARM_COST='),
  section('const WSPD=', 'const WPOISE='),
  section('function pickMove(', 'function wantsChop('),
  section('function makeAtk(', '// 比較試作：刃の当たった所'),
  section('function endAttack(', '// ---- スタミナの輪'),
  section('function tryAttack(', '// 2026-12-03 鉈'),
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
function measure(on, step, {combo=false, kind='light', weapon='nata2', frameDt=dt,queueOffset=.01,soles=false}={}) {
  const P={weapon,facing:0,x:0,z:0,walk:0,readyK:1,stagger:0,st:100,full:100,dur:100,blob:true};
  const S={mode:'playing',time:0,hitstop:0,shake:0};
  const foe={id:1,type:'monkey',x:0,z:1.9,r:.45,state:'stun'};
  const contact=[];
  const camera=new three.PerspectiveCamera(64,960/540,.1,500);
  // 固定の平地。入力・攻撃時計・踏み込み・軌跡判定・止め・描画姿勢は本編。
  // 外部の音・粒子・HUD・敵AI・地形衝突は動かさない。
  const context=vm.createContext({THREE:three,scene:new three.Scene(),P,S,enemies:[foe],
    camera,P3A:{},bossE:null,camFoe:()=>foe,camObstruct:()=>1,camPitchSettings:{sens:0},
    CAM_PITCH_SENS:[{gain:1}],FX_RNG:()=>.5,vibrate52:noop,torches:[],NPCS:[],fadeables:[],fadeForest:noop,p3fSight:noop,
    toneTex:null,shadowBlob:noop,ATK_PROTO:{on,step},TAU:2*Math.PI,groundH:()=>0,dist:(x,z,u,w)=>Math.hypot(x-u,z-w),
    lerp:(a,b,t)=>a+(b-a)*t,clamp:(x,a,b)=>Math.min(b,Math.max(a,x)),angDiff:(a,b)=>b-a,
    slashTick:noop,updateDebug:noop,f48Plant:noop,trail2:{},TRUCK:{},SZR:{},P3D:{},WEAPONS:{},
    bossCinema52:()=>false,stfCutOn:()=>false,f4Busy:()=>false,wantsChop:()=>false,swapOpen:()=>false,
    f4AttachChop:noop,sfx:noop,atkProtoHit:noop,damageEnemy:()=>contact.push(P.atk.t),weaponDmg:()=>18,
    p3cWear:()=>1,attackAimNow:()=>0,heavyRing:new three.Group(),f31Stam:mv=>mv.stam,spendSt:noop,
    f78Wpn:()=>null,equippedWeapon:()=>({}),updateStamina:noop,updateF6C:noop,inputWorld:()=>({x:0,z:0,mag:0}),
    held:{},keys:new Set(),mouse:{},f4SpeedMul:()=>1,carrySpeedMul:()=>1,f47Stats:()=>({speed:0}),
    resolve:noop,f7Update:noop,F11:{},F11D:{rawMax:.25,subDt:.05},updateSuzuki:noop,updateEnemies:noop,
    updateNPCs:noop,updateWorld:noop,updateEvent:noop,updateProgress:noop,stfUpdate:noop});
  const {pm,mesh,sim,press,blade,hit,updateView}=vm.runInContext((soles?skinnedBody:bonesOnly)+'\n'+source+`
    const pm=player(CLASSIC_PLAYER_OPTS), weaponPivot=new THREE.Group(), weaponMesh=new THREE.Group();
    pm.armR.userData.hand.add(weaponPivot);weaponPivot.add(weaponMesh);weaponMesh.scale.setScalar(f47WeaponScale(P.weapon));
    scene.add(pm.g);cam.yaw=0;cam.foe=camFoe();
    ({pm,mesh:weaponMesh,sim:f11Sim,updateView:updateCamera,press:tryAttack,blade:weaponWorld,hit:swingPts})`,context);
  for(let i=0;i<36;i++){sim(dt);updateView(dt);}
  const wp = object => object.getWorldPosition(v()).toArray();
  const rows=[];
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
    const soleY=shoeVertices?.map(indices=>{
      let y=Infinity;
      const vertex=v();
      for(const i of indices){
        pm.skin.boneTransform(i,vertex).applyMatrix4(pm.skin.matrixWorld);
        y=Math.min(y,vertex.y);
      }
      return y;
    });
    camera.updateMatrixWorld(true);
    const project=point=>{
      const p=v().fromArray(point).project(camera);
      return [(p.x+1)*480,(1-p.y)*270];
    };
    const screen={head:project(wp(pm.head)),hand:project(wp(pm.armR.userData.hand)),tip:project(blade()[1].toArray())};
    // 背面カメラから、模型の刃元〜先の等間隔11点へ視線を通す。
    // 地形・HUD・敵は含めず、初期服の主人公自身が遮った点だけを数える。
    let visibleBlade;
    if(soles&&[4,9,16].includes(rows.length-1)){
      const ray=new three.Raycaster(),[base,tip]=blade();
      visibleBlade=0;
      for(let i=0;i<=10;i++){
        const direction=v().lerpVectors(base,tip,i/10).sub(camera.position);
        ray.far=direction.length()-.0001;
        ray.set(camera.position,direction.normalize());
        if(!ray.intersectObject(pm.skin).length) visibleBlade++;
      }
    }
    rows.push({soleY,visibleBlade,screen,frame:rows.length-1,id:a?.id??null,t,hitstop:S.hitstop,contact:[...contact],
      rootY:a?.rootY,fwdOff:a?.fwdOff,hipTurn:pm.body.rotation.y,chestTurn:pm.chest.rotation.y,player:[P.x,0,P.z],hand:wp(pm.armR.userData.hand),freeHand:wp(pm.armL.userData.hand),
      grip:wp(mesh),tip:blade()[1].toArray(),curve:P.atk?hit(P.atk,t).slice(0,3).map(p=>p.toArray()):null,
      body:wp(pm.body),hip:v().fromArray(wp(L)).lerp(v().fromArray(wp(R)),.5).toArray(),
      chest:wp(pm.chest),head:wp(pm.head),shoulder:wp(pm.armR),elbow:wp(pm.armR.userData.fore),
      kneeL:wp(L.userData.shin),kneeR:wp(R.userData.shin),ankle:wp(ankle),
      heel:localPoint(ankle,0,-.075,-.06),toe:localPoint(ankle,0,-.075,.14),
      heelR:localPoint(R.getObjectByName('footR'),0,-.075,-.06),toeR:localPoint(R.getObjectByName('footR'),0,-.075,.14)});
  }
  sample();
  press(kind,0);
  assert(P.atk,'攻撃開始');
  const queued=new Set();
  for(let i=0;i<Math.ceil(3/frameDt)&&P.atk;i++){
    const a=P.atk;
    if(combo&&['N1','N2'].includes(a.id)&&a.t>=a.chainT+queueOffset&&!queued.has(a.id)){
      press('light',0);
      queued.add(a.id);
    }
    sim(frameDt);updateView(frameDt);sample();
  }
  assert(!P.atk,'攻撃終了');
  return JSON.parse(JSON.stringify(rows));
}
// 旧版の記録には新版のポーズの合格条件を適用しない。
if(reference){
  const results={off:measure(false,true),on:measure(true,true,{soles:process.argv.includes('--soles')}),
    chain:measure(true,true,{combo:true})};
  console.log(JSON.stringify(results));
  return;
}
const off=measure(false,true), on=measure(true,true);
const gap=(a,b)=>v().fromArray(a).distanceTo(v().fromArray(b));
assert.deepEqual(measure(true,false),off);
function sameCombat(before,after) {
  assert.equal(after.length,before.length);
  for(const [i,row] of after.entries()){
    for(const key of ['id','t','hitstop','contact','rootY','fwdOff','player','curve'])
      assert.deepEqual(row[key],before[i][key],key+' f'+row.frame);
    assert(row.hand.every(Number.isFinite));
    if(row.id==='N1'&&row.t>=.08) assert(gap(row.tip,before[i].tip)<1e-10,'描画した刃の先');
  }
}
const chain=measure(true,true,{combo:true});
sameCombat(off,on);
sameCombat(measure(false,true,{combo:true}),chain);
assert.deepEqual(on[0],off[0]);
assert.deepEqual(on.at(-1),off.at(-1));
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
assert(touch.head[0]-wind.head[0]>.65&&wind.head[1]-touch.head[1]>.25,'溜めから接触の横移動と沈み');
assert(wind.toe[1]-touch.toe[1]>.06,'前足のつま先測定点が接触で下がる');
for(const id of ['N2','N3']){
  const i=chain.findIndex(r=>r.id===id), previous=chain[i-1], entry=chain[i];
  assert(i>0&&entry.t===0);
  assert(Math.abs(previous.hipTurn-entry.hipTurn)<1e-8&&Math.abs(previous.chestTurn-entry.chestTurn)<1e-8);
  for(const key of ['hand','hip','chest','head','kneeL','kneeR']){
    const delta=entry[key].map((n,j)=>n-entry.player[j]);
    assert(gap(delta,previous[key].map((n,j)=>n-previous.player[j]))<.04,key+' '+id);
  }
}
assert.deepEqual(measure(true,true,{kind:'heavy'}),measure(false,true,{kind:'heavy'}));
assert.deepEqual(measure(true,true,{weapon:'axeStone'}),measure(true,false,{weapon:'axeStone'}));
const results={off,on,chain,early};
if(process.argv.includes('--soles')){
  results.soles=measure(true,true,{soles:true}).map(({frame,t,soleY,visibleBlade})=>({frame,t,soleY,visibleBlade}));
  const at=frame=>results.soles.find(r=>r.frame===frame).soleY;
  assert(at(4)[0]>.06&&at(4)[1]<.015,'溜めで前の靴だけを浮かす');
  assert(at(9).every(y=>Math.abs(y)<.015),'接触で両方の靴の最低点が地面の1.5cm以内');
  assert(Math.abs(at(16)[0])<.015,'振り抜きの前足');
  assert(results.soles.find(r=>r.frame===9).visibleBlade>=6,'接触で刃の半分以上の測定点に背面から視線が通る');
}
if(process.argv.includes('--frames')) console.log(JSON.stringify(results));
else console.log('合格　鉈N1の毎コマの最終骨・描画刃・判定刃、握り、接触と止め、N2・N3の受け継ぎ、強攻撃・スイッチ'+(results.soles?'・靴の実頂点':''));
