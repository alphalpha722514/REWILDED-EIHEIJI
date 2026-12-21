// 第114回。すべて作業用の VM 内で実行する。本体や既存のテストは書き換えない。
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {createRequire} = require('node:module');
const {createHash} = require('node:crypto');

const here = __dirname;
const root = path.resolve(here, '../..');
const test = path.join(root, 'tests/p3f-nata-pose.cjs');
const project = name => fs.readFileSync(path.join(root, name), 'utf8');
const designText=fs.readFileSync(path.join(here,'poses.json'),'utf8');
const design=JSON.parse(designText);
const index=project('index.html');
const hash=s=>createHash('sha256').update(s).digest('hex');
assert(process.env.THREE_JS,'THREE_JS に three.js r128 のパスを指定してください');

// 既存の骨・入力・攻撃時計の治具へ、第三段の追加計測だけを差し込む。
let harness = fs.readFileSync(test, 'utf8');
function replace(anchor, value) {
  assert.equal(harness.split(anchor).length, 2, anchor);
  harness = harness.replace(anchor, value);
}
replace("const study = fs.readFileSync(path.join(root, 'previews/boar-study/index.html'), 'utf8');",
  "const study = '<script>' + fs.readFileSync(process.env.THREE_JS, 'utf8') + '</script>';");
replace('const pm=player(CLASSIC_PLAYER_OPTS), weaponPivot=new THREE.Group(); let weaponMesh=new THREE.Group();',
  'const pm=player(CLASSIC_PLAYER_OPTS), weaponPivot=new THREE.Group(); let weaponMesh=new THREE.Group(); const HOL={}; const WMESH={nata2:weaponMesh};');
replace('  if(prepare) prepare({context,P,S,pm,sim});', '  return prepare({context,P,S,pm,sim});');
const fixture = {exports:{}};
vm.runInThisContext('(function(require,module,__dirname){' + harness + '\n})', {filename:test})(
  createRequire(test), fixture, path.dirname(test));
const {measure, three} = fixture.exports;
assert.equal(three.REVISION,'128');

function geometry(file) {
  const data = fs.readFileSync(path.join(root, file));
  const jsonSize = data.readUInt32LE(12);
  const glb = JSON.parse(data.subarray(20, 20 + jsonSize));
  const p = glb.meshes[0].primitives[0], geo = new three.BufferGeometry();
  assert.equal(glb.meshes[0].primitives.length, 1);
  function read(index, size, Ctor, componentType) {
    const a = glb.accessors[index], b = glb.bufferViews[a.bufferView];
    assert.equal(a.componentType, componentType);
    assert(!a.sparse);
    const start = 28 + jsonSize + (b.byteOffset || 0) + (a.byteOffset || 0);
    const stride = b.byteStride ?? size * Ctor.BYTES_PER_ELEMENT;
    const get = componentType===5126?'readFloatLE':componentType===5123?'readUInt16LE':'readUInt32LE';
    const values = new Ctor(a.count * size);
    for(let i=0;i<a.count;i++) for(let j=0;j<size;j++)
      values[i*size+j]=data[get](start+i*stride+j*Ctor.BYTES_PER_ELEMENT);
    return new three.BufferAttribute(values, size);
  }
  geo.setAttribute('position', read(p.attributes.POSITION, 3, Float32Array, 5126));
  const short = glb.accessors[p.indices].componentType === 5123;
  geo.setIndex(read(p.indices, 1, short ? Uint16Array : Uint32Array, short ? 5123 : 5125));
  return geo;
}
const nata = geometry('assets/models/weapons/normal/nata/game/nata_normal.glb');
const sheath = geometry('assets/models/weapons/accessory/nata_sheath/game/sheath_nata.glb');
const metricsSource = project('tools/par-n3/measure.js');
const candidateSource = project('tools/par-n3/pose.js');
const meshSource = project('tools/qa/mesh-check.js');
const meshEnabled = process.argv.includes('--mesh');
const extended = process.argv.includes('--matrix');
const review = process.argv.includes('--review');

function scenario({pressAt, dt = [1/60], distance=1.9, targetX=0, follow=false, restart=null, staticReview=false}) {
  const rows=[], events=[];
  const setup = ({context,P,S,pm,sim}) => {
    context.n3Assets={nata,sheath,baseline:design.baseline};
    context.window=context;
    context.events=events;
    context.sfx = name => events.push({sound:name, id:P.atk?.id, t:P.atk?.t});
    context.damageEnemy = (foe, damage, kind, facing, detail) => events.push({
      hit:detail.mv.name, id:P.atk.id, t:P.atk.t, damage, foe:foe.id
    });
    context.F6={debug:false};
    context.AIM={mode:'facing'};
    context.F11.subMax=0;
    vm.runInContext(`
      ${index.match(/^const CAM_FIX=.*$/m)[0]}
      ${index.match(/^const CAM_CMP=.*$/m)[0]}
      ${index.match(/^const ATK_SND=.*$/m)[0]}
      ${index.match(/^function atk(?:Snd|Hit)P.*$/gm).join('\n')}
      const plainStart=startAttack;
      startAttack=(kind,aim)=>{
        const previous=P.atk;
        const ok=plainStart(kind,aim);
        if(ok) events.push({start:P.atk.id, from:previous?.id??null, fromClock:previous?.t??null, simSeconds:S.time});
        return ok;
      };
      const plainSweep=sweepHits;
      sweepHits=(a,lo,hi,cb)=>{
        const calls=[];const orig=swingPts;
        swingPts=(a,t,out,lift)=>{const s=orig(a,t,out,lift);calls.push({t,blade:s.slice(1,3).map(v=>v.toArray())});return s;};
        try{plainSweep(a,lo,hi,(...args)=>{
          events.push({contact:a.id, previousRootY:a.rootY, previousFwdOff:a.fwdOff, lo,hi, sample:calls.at(-1), point:args.slice(1)});
          cb(...args);
        });}finally{swingPts=orig;}
      };
      Object.assign(PAR_N2,n3Assets.baseline);
      PAR.on=true;
      weaponPivot.rotation.x=-.85;
      weaponMesh.add(new THREE.Mesh(n3Assets.nata,new THREE.MeshBasicMaterial()));
      weaponMesh.children[0].scale.setScalar(1.046);
      HOL.hip=new THREE.Group(); HOL.hip.position.set(-.25,-.08+pm.legs[0].position.y,-.03);
      HOL.hip.rotation.set(-.5,0,-.1); pm.body.add(HOL.hip);
      HOL.sheath=new THREE.Group(); HOL.hip.add(HOL.sheath);
      const sheathGeo=new THREE.Mesh(n3Assets.sheath,new THREE.MeshBasicMaterial());
      sheathGeo.position.set(0,-.12,.10);sheathGeo.scale.set(1.2,1,1.25);HOL.sheath.add(sheathGeo);
      `,context);
    vm.runInContext(meshSource + '\n' + metricsSource + '\n' + candidateSource,context);
    const api=vm.runInContext(`({
      tryAttack,updateCamera,attack:()=>P.atk?.id??null,
      moveFoe:(x,z)=>{enemies[0].x=x;enemies[0].z=z;},
      spec:()=>({...MOVES.N3,buffer:BUF_T,scale:WSPD.nata2,cameraYaw:CAM_CMP.yawOff}),
      scan:(mesh)=>window.__n3Measure.scan(mesh),
      snapshot:()=>window.__n3Measure.snapshot(),
      preview:(pose,entry)=>window.__n3Pose.withPose(pose,entry,()=>({
        measurement:window.__n3Measure.scan(true), snapshot:window.__n3Measure.snapshot()
      })),
      blend:(from,to,u)=>window.__n3Pose.between(from,to,u,window.__n3Measure.motion),
      render:(pose,entry)=>window.__n3Pose.withPose(pose,entry,()=>window.__n3Measure.polygons())
    })`,context);
    const initial=api.spec();
    const cameraFix=vm.runInContext('CAM_CMP.yawOff=25; CAM_FIX.on',context);
    api.moveFoe(targetX, distance);
    for(let i=0;i<60;i++){
      sim(1/60);api.updateCamera(1/60);
      if(follow) api.moveFoe(P.x+targetX,P.z+distance);
    }
    const scan = (frame,tag='step') => rows.push({frame,tag,...api.scan(
      meshEnabled&&(P.atk?.id==='N2'||P.atk?.id==='N3'||P.lastMv==='N3')?'grid':false)});
    let elapsed=0,second=false,third=false,end=null,reopened=false,entry=null;
    const selected={},reviewRows={},endpoints={},interpolation={};
    function compare(id){
      const key=design?.poses.find(p=>p.id===id);
      if(!key) return;
      selected[id]={old:api.scan(true)};
      endpoints[id]={};
      const before=api.snapshot();
      for(const name of ['A','B']){
        const {measurement,snapshot}=api.preview(design[name][id],entry);
        selected[id][name]=measurement;
        endpoints[id][name]=snapshot;
        assert.deepEqual(api.snapshot(),before,'撮影後の姿勢・装備の復元 '+id);
      }
      if(review){
        reviewRows[id]={old:api.render(null,entry)};
        for(const name of ['A','B']) if(design[name]?.[id]) reviewRows[id][name]=api.render(design[name][id],entry);
      }
    }
    scan(0,'guard');
    api.tryAttack('light',0); scan(0,'pressN1');
    for(let i=0;i<800 && elapsed<3;i++){
      if(!second&&P.atk?.id==='N1'&&P.atk.t>=.10-1e-9){
        api.tryAttack('light',0);scan(i,'pressN2');second=true;
      }
      if(!third&&((P.atk?.id==='N2'&&P.atk.t>=pressAt-1e-9)||
          (!P.atk&&P.lastMv==='N2'&&S.time-P.lastMvEnd>=.08))){
        api.tryAttack('light',0);scan(i,'pressN3');third=true;
      }
      if(restart!==null&&!reopened&&((P.atk?.id==='N3'&&P.atk.t>=restart-1e-9)||
          (!P.atk&&P.lastMv==='N3'&&S.time-P.lastMvEnd>=.10))){
        api.tryAttack('light',0);scan(i,'pressNext');reopened=true;
      }
      const prev=P.atk, prevPose=staticReview&&prev?.id==='N2'?api.snapshot():null;
      const step=dt[i%dt.length]; elapsed+=step;
      sim(step); api.updateCamera(Math.min(.05,step));
      if(follow) api.moveFoe(P.x+targetX,P.z+distance);
      scan(i+1);
      if(staticReview&&P.atk?.id==='N3'){
        if(prev?.id==='N2'){entry={...prevPose,start:[P.x,0,P.z]}; compare('P0');}
        if(!selected.P1&&P.atk.t>=design.poses[1].seconds-1e-9) compare('P1');
        if(!selected.P2&&P.atk.landed&&S.hitstop>0) compare('P2');
        for(const id of ['P2b','P3']) if(!selected[id]&&P.atk.t>=design.poses.find(p=>p.id===id).seconds-1e-9) compare(id);
      }
      if(prev?.id==='N3'&&P.atk!==prev) end=S.time;
      if(end!==null&&S.time-end>=.13-1e-9&&!selected.P4&&staticReview) compare('P4');
      if(end!==null&&S.time-end>.50) break;
    }
    if(staticReview){
      assert(design.poses.every(p=>selected[p.id]),'比較の主要ポーズが揃っていません');
      for(const name of ['A','B']){
        interpolation[name]=[];
        for(let i=1;i<design.poses.length;i++){
          const a=design.poses[i-1].id,b=design.poses[i].id;
          const lo=selected[a][name].simSeconds,hi=selected[b][name].simSeconds;
          const n=Math.max(1,Math.ceil((hi-lo)*120-1e-7));
          for(let k=0;k<=n;k++){
            const u=k/n;
            interpolation[name].push({seconds:lo+(hi-lo)*u,...api.blend(endpoints[a][name],endpoints[b][name],u)});
          }
        }
      }
    }
    rows.meta={initial, camFix:cameraFix, selected, interpolation, ...(review?{polygons:reviewRows}:{})};
  };
  measure(false,true,{soles:true,glb:true,distance,prepare:setup});
  return {meta:rows.meta,rows,events};
}

const conditions={
  early:{pressAt:.05}, normal:{pressAt:.20}, late:{pressAt:.32},
  after:{pressAt:99}, earlyNext:{pressAt:.05,restart:.08},
  afterNext:{pressAt:.05,restart:99},
  miss:{pressAt:.05,distance:5},
  sideEarly:{pressAt:.05,targetX:-1.35,distance:1.25},
  sideLate:{pressAt:.32,targetX:-1.35,distance:1.25},
};
const results=Object.fromEntries(Object.entries(conditions).map(([name,options])=>[name,scenario(options)]));
results.review=scenario({...design.scenario,staticReview:true});
if(extended){
  for(const hz of [20,30,60,120,144,240]) results[hz+'Hz']=scenario({pressAt:.05,dt:[1/hz]});
  results.irregular=scenario({pressAt:.05,dt:[1/144,.023,1/60,.007,.031]});
  results.long=scenario({pressAt:.05,dt:[1/60,.12,.033,.25,.008]});
}
assert(results.early.rows.some(r=>r.id==='N3'));
for(const {meta, rows} of Object.values(results)){
  for(const [k,v] of Object.entries({name:'袈裟斬り',dur:.46,a0:.12,a1:.22,chain:.30,mul:1.5,lunge:.60,poise:10,anim:'spinUp',shape:'slash',arc:2,stam:0,buffer:.35}))
    assert.equal(meta.initial[k],v,k);
  assert(rows.every(row=>Number.isFinite(row.simSeconds)));
}
assert.equal(project('index.html'),index,'計測中の本体の差分');
process.stdout.write(JSON.stringify({...results,source:{indexSHA256:hash(index),designSHA256:hash(designText)}}));
