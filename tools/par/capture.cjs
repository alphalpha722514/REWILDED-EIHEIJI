// 平地、初期服、鍛えた鉈。既存のテストと同じ本編の更新を通して描画直前を保存する。
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {measure, three: T} = require('../../tests/p3f-nata-pose.cjs');
const root = path.resolve(__dirname, '../..');
const out = process.argv[2];
if (!out) throw Error('node tools/par/capture.cjs 出力先 [--mesh] [--reference 基準HTML]');
fs.mkdirSync(out, {recursive:true});
const meshCheck = process.argv.includes('--mesh');
const save = (name, data) => fs.writeFileSync(path.join(out,name), JSON.stringify(data));

function equipment(file) {
  const bytes = fs.readFileSync(path.join(root,'assets/models/weapons',file));
  const size = bytes.readUInt32LE(12), gltf = JSON.parse(bytes.subarray(20,20+size));
  function view(id) {
    const v = gltf.bufferViews[id], offset = 28+size+(v.byteOffset||0);
    return bytes.subarray(offset,offset+v.byteLength);
  }
  function attribute(id, width) {
    const a = gltf.accessors[id], v = gltf.bufferViews[a.bufferView];
    const Type = {5123:Uint16Array,5125:Uint32Array,5126:Float32Array}[a.componentType];
    const b = view(a.bufferView);
    const size=Type.BYTES_PER_ELEMENT, stride=(v.byteStride||width*size)/size;
    const source=new Type(b.buffer,b.byteOffset,Math.floor(b.length/size));
    const data=new Type(a.count*width), offset=(a.byteOffset||0)/size;
    for(let i=0;i<a.count;i++) data.set(source.subarray(offset+i*stride,offset+i*stride+width),i*width);
    return new T.BufferAttribute(data,width);
  }
  const p = gltf.meshes[0].primitives[0], g = new T.BufferGeometry();
  g.setAttribute('position',attribute(p.attributes.POSITION,3));
  g.setAttribute('uv',attribute(p.attributes.TEXCOORD_0,2));
  g.setIndex(attribute(p.indices,1));
  return {mesh:new T.Mesh(g),texture:view(gltf.images[0].bufferView)};
}
function geometry(o) {
  const g=o.geometry, attrs={};
  for(const [k,a] of Object.entries(g.attributes)) attrs[k]=Array.from(a.array);
  return {...attrs,indices:Array.from(g.index.array.subarray(g.drawRange.start,g.drawRange.start+g.drawRange.count))};
}
measure(true,true,{soles:true,glb:true,prepare:({context,sim,P,S,pm})=>{
  const run = code=>vm.runInContext(code,context);
  const blade = equipment('normal/nata/game/nata_normal.glb');
  const sheath = equipment('accessory/nata_sheath/game/sheath_nata.glb');
  // 取り付けの基準、模型の補正は本編の buildHolsters / wglbFill から適用する。
  const html=fs.readFileSync(path.resolve(root,process.argv.includes('--reference')?process.argv[process.argv.indexOf('--reference')+1]:'index.html'),'utf8');
  const section=(a,b)=>html.slice(html.indexOf(a),html.indexOf(b,html.indexOf(a)));
  context.HOL={mesh:{}}; context.G={box:new T.BoxGeometry()}; context.mat=()=>new T.MeshBasicMaterial();
  context.mesh=(g,m,x,y,z,sx,sy,sz)=>{const o=new T.Mesh(g,m);o.position.set(x,y,z);o.scale.set(sx,sy,sz);return o;};
  context.makeWeapon=()=>new T.Group();context.wglbUse=()=>{};
  run(section('function buildHolsters(', 'function updHolster(')+'\nbuildHolsters()');
  run(section('const WGLB={','// 光：')+'\n'+section('function wglbDef(', 'function wglbOk('));
  function attach(id,asset,parent) {
    const def=run('wglbDef('+JSON.stringify(id)+')'), o=asset.mesh;
    o.scale.fromArray(def.sc||[1,1,1]).multiplyScalar(def.s||1);
    if(def.p)o.position.fromArray(def.p);
    parent.add(o);
    fs.writeFileSync(path.join(out,id+'.jpg'),asset.texture);
    save(id+'.json',geometry(o));
  }
  const hol=context.HOL;
  attach('nata2',blade,run('weaponMesh'));attach('sheath',sheath,hol.sheath);
  hol.sheath.visible=true;hol.hipBox.visible=false;
  save('body.json',geometry(pm.skin));
  run('PAR.on=true');P.readyK=0;
  if(meshCheck){
    context.window={};
    const checker=fs.readFileSync(path.join(root,'tools/qa/mesh-check.js'),'utf8');
    const finish='    return out;\n  };';
    if(!checker.includes(finish)) throw Error('面検査の出力を確認してください');
    // 取り付けの左右が逆になったので、同じ格子・同じ除外で両腕とも両脚へ照合する。
    run(checker.replace(finish,`    for(const side of ['L','R']){
      out['arm'+side+'_legs']=worstAny(['thighL','thighR','shinL','shinR'],Q['lo'+side].concat(Q['up'+side]));
    }
    out.sheath_head=worst('head',sh);out.sheath_torso=worst('torso',sh);
`+finish));
  }
  const frames=[], hits={}, keyHits={}, attackHits={}, corrections=[];
  function inspect(results,label,i){
    if(!meshCheck) return;
    for(const [pair,r] of Object.entries(context.window.__meshCheck())){
      if(r.d<=.012||typeof r!=='object') continue;
      const result=results[pair]??={max:0,frames:[]};
      result.max=Math.max(result.max,r.d);
      result.frames.push([label,i]);
    }
  }
  const dt=1/60, update=run('updateCamera'), camera=context.camera;
  function snapshot(label,i){
      pm.g.updateMatrixWorld(true);blade.mesh.updateWorldMatrix(true,false);
      const sk=pm.skin, left=new T.Matrix4().multiplyMatrices(sk.matrixWorld,sk.bindMatrixInverse);
      const bones=sk.skeleton.bones.map((b,j)=>left.clone().multiply(b.matrixWorld).multiply(sk.skeleton.boneInverses[j]).multiply(sk.bindMatrix).toArray());
      const state=pm.par93;
      return {label,i,time:S.time,z:P.z,bones,phase:state.walkPhase??null,stop:state.stopTime??null,
        hand:pm.armL.userData.hand.getWorldPosition(new T.Vector3()).toArray(),
        hip:hol.hip.getWorldPosition(new T.Vector3()).toArray(),
        blade:blade.mesh.matrixWorld.toArray(),sheath:sheath.mesh.matrixWorld.toArray(),
        camera:new T.Matrix4().multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse).toArray()};
  }
  context.camFoe=()=>Math.abs(context.enemies[0].z-P.z)<9?context.enemies[0]:null;
  context.enemies[0].z=40;
  // 本編カメラの初期化を終えてから同じ入力列を記録する。
  for(let i=0;i<90;i++) update(dt);
  for(const [label,count,mag,near] of [['idle',216,0,false],['walk',100,.25,false],['stop',65,0,false],['guard',240,0,true]]){
    context.inputWorld=()=>({x:0,z:1,mag});
    for(let i=0;i<count;i++){
      context.enemies[0].z=P.z+(near?1.9:40);
      sim(dt);update(dt);pm.g.updateMatrixWorld(true);camera.updateMatrixWorld(true);
      const frame=snapshot(label,i);
      frames.push(frame);
      inspect(hits,label,i);
      if(pm.par93.pose && ((label==='walk' && [30,38].includes(i)) || (label==='stop' && i===9) || (label==='guard' && i===152))){
        for(const {bone,key} of pm.par93.bones) run('parCopy')(bone,key);
        corrections.push(snapshot(label+' FK',i),{...frame,label:label+' final'});
        run('parDisplay')(pm.par93);
        pm.g.updateMatrixWorld(true);
      }
    }
  }
  if(run('typeof parApplyKey')==='function'){
    const authored=[];
    for(const [label,table] of [['idle','PAR_IDLE'],['stop','PAR_STOP'],['guard','PAR_GUARD'],['walk','PAR_WALK']]){
      const keys=run(table);
      for(const [i,key] of keys.entries()){
        const state=pm.par93;
        run('parResetBase')(state);
        run('parApplyKey')(state,key);
        run('parPelvis')(state);
        for(const {bone,key:base} of state.bones) run('parCopy')(bone,base);
        authored.push(snapshot(label,i));
        inspect(keyHits,label,i);
      }
    }
    run('parDisplay')(pm.par93);
    save('keys.json',authored);
  }
  if(corrections.length) save('corrections.json',corrections);
  const boundary=[snapshot('guard',0)];
  run("tryAttack('light',P.facing)");
  if(!P.atk) throw Error('初段が始まらない');
  let n=0;
  while(P.atk){
    sim(dt);update(dt);camera.updateMatrixWorld(true);
    n++;
    if(P.atk) inspect(attackHits,'N1',n);
    if(n<=3||!P.atk||P.atk.t>.32) boundary.push(snapshot(P.atk?'attack':'return',n));
  }
  save('boundary.json',boundary);
  save('frames.json',frames);
  if(meshCheck){save('penetration.json',{count:frames.length,hits,keyHits,attackHits,info:context.window.__meshCheckInfo()});console.log(Object.keys(hits));}
  context.inputWorld=()=>({x:0,z:0,mag:0});
}});
