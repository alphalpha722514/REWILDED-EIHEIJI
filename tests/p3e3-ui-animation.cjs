// UI-2 gameplay and gesture regression with real Three.js geometry and a mock painter.
const assert=require('node:assert/strict');
process.env.SHOP_STARTUP_ANIMATION='1';
const {openPage,go,html,TestRenderer}=require('./p3e3-shop-startup.cjs');
const checkPrefix=process.env.SHOP_STARTUP_INTEGRATED==='1'?'eiheiji_p3e3ui6check_':process.env.SHOP_STARTUP_EQUIPMENT==='1'?'eiheiji_p3e3ui3check_':'eiheiji_p3e3ui2check_';

const phases=()=>({opening:'opening',open:'open',closing:'closing',closed:'closed'});
class ProbeRenderer extends TestRenderer {
  constructor(opts){ super(); this.canvas=opts?.canvas; this.draws=0; }
  info={render:{triangles:0,calls:0}};
  render(scene){
    this.draws++;
    if(this.canvas?.id!=='bagStage') return;
    let triangles=0,calls=0;
    scene.traverse(o=>{
      if(!o.isMesh) return;
      triangles+=(o.geometry.index?.count||o.geometry.attributes.position.count)*(o.isInstancedMesh?o.count:1)/3;
      calls++;
    });
    this.info.render={triangles,calls};
  }
}
class BrokenRenderer extends ProbeRenderer {
  constructor(opts){super(opts); if(opts?.canvas?.id==='bagStage') throw new Error('WebGL unavailable');}
}

function controls(p){
  const g=p.game, el=p.el, doc=el('inv').ownerDocument;
  const send=(target,type,properties={})=>{
    const event=new doc.defaultView.Event(type,{bubbles:true,cancelable:true});
    Object.assign(event,properties);
    target.dispatchEvent(event);
    return event;
  };
  const key=(value,target=el('bagCard'))=>send(target,'keydown',{key:value,code:value});
  const pointer=(target,type,x=30,pointerType='touch')=>send(target,type,
    {pointerId:1,button:0,isPrimary:true,pointerType,clientX:x,clientY:40});
  const tick=n=>{for(let i=0;i<n;i++) p.step();};
  const item=id=>el('invGrid').querySelector(`button[data-item="${id}"]`);
  const action=label=>[...el('bagDetail').querySelectorAll('button')].find(b=>b.textContent===label);
  const target=i=>el('bagBeltSlots').querySelector(`[data-belt="${i}"]`);
  const field=(id,value)=>{ const input=el(id); input.value=value; input.onchange({target:input}); };
  const json=expr=>JSON.parse(g('JSON.stringify('+expr+')'));
  return {g,el,send,pointer,key,tick,item,action,target,field,json};
}

async function run(){
  const check=html('check'), saved=new Map([
    ['eiheiji_vs_beasts_v010','main'],['eiheiji_bagFx','mainFx'],['eiheiji_p3e3uibag_save','ui1'],
    ['eiheiji_p3e3uicheck_save','ui1Check'],['eiheiji_p3e3ui2_save','normal'],
  ]);
  assert(!html('normal').includes('function ui2PreviewCheckStart'));
  const p=openPage('check',check,saved,{holdTimers:true,animation:true,Renderer:ProbeRenderer});
  const {g,el,send,pointer,key,tick,item,action,target,field,json}=controls(p);
  const phase=expected=>assert.equal(g('BAG_FX.phase'),expected);
  const camera=()=>g('JSON.stringify([camera.position.toArray(),camera.quaternion.toArray(),cam.yaw,cam.curDist])');
  await go(p,'btnNew','ui2-use');
  const initialCamera=camera();
  g('openInv()'); phase(phases().opening);
  assert.equal(el('bagCard').inert,true);
  const time=g('S.time');
  tick(37); phase('opening');
  assert.equal(camera(),initialCamera);
  assert.equal(g('S.time'),time);
  assert(g('BAG_FX.stats.triangles')>1000);
  console.log('Standard model geometry',json('BAG_FX.stats'));
  assert.equal(g('BAG_FX.model.view===camera'),false);
  tick(1); phase('open');
  assert(el('bagStage').hidden);
  assert.equal(el('bagCard').inert,false);
  const draws=g('BAG_FX.model.renderer.draws');
  tick(4);
  assert.equal(g('BAG_FX.model.renderer.draws'),draws);
  assert.equal(camera(),initialCamera);
  el('btnInvClose').onclick(); phase('closing');
  tick(18); phase('closing');
  tick(1); phase('closed');
  assert(el('inv').hidden);
  assert.equal(camera(),initialCamera);

  g('openInv()'); tick(12); el('bagFxReverse').onclick(); phase('closing');
  tick(3); el('bagFxReverse').onclick(); phase('opening');
  assert(g('BAG_FX.progress>0&&BAG_FX.progress<1'));
  send(el('inv'),'resize'); phase('open');
  g('closeOverlay()'); send(el('inv'),'blur'); phase('closed');
  g('openInv()'); tick(5);
  g('Object.defineProperty(document,"hidden",{value:true,configurable:true})');
  send(el('inv'),'visibilitychange'); phase('open');
  g('Object.defineProperty(document,"hidden",{value:false,configurable:true})');

  field('bagFxQuality','light');
  field('bagFxTiming','short');
  g('closeOverlay()'); tick(11); phase('closed');
  g('openInv()'); tick(21); phase('opening'); tick(1); phase('open');
  const lightGeometry=json('BAG_FX.stats');
  console.log('Light model geometry',lightGeometry);
  assert(lightGeometry.triangles>0);
  send(el('bagStage'),'webglcontextlost');
  assert.equal(g('BAG_FX.model'),null); phase('open');
  field('bagFxTiming','off'); g('closeOverlay()'); phase('closed'); g('openInv()'); phase('open');
  assert.equal(JSON.parse(saved.get(checkPrefix+'bagFx')).timing,'off');
  assert.deepEqual(json(`(()=>{
    const original={AC,noise,tone};let count=0;
    AC={state:'running'}; noise=()=>{count++;};tone=()=>{};
    BAG_FX.soundAt=-Infinity;
    bagSound('open');bagSound('close');const soundCount=count;
    BAG_FX.soundAt=-Infinity;S.muted=true;bagSound('open');S.muted=false;
    SND.se=false;bagSound('open');SND.se=true;
    AC=original.AC;noise=original.noise;tone=original.tone;
    return [soundCount,count];
  })()`),[9,9]);
  console.log('PASS 3D opening and closing, reversals, interruption, camera, frame stop, sound and settings');

  const foodNode=item('oldSnacks');
  const count=()=>g('inv.oldSnacks');
  const [hp,st]=json('[P.hp,P.st]');
  pointer(foodNode,'pointerdown'); tick(37); assert.equal(count(),5);
  assert(foodNode.classList.contains('bagHolding')); tick(1);
  assert.equal(count(),4); assert.equal(g('P.hp'),hp+g('P.maxHp')*.1);
  assert.equal(g('P.st'),st+g('STAM.max')*.1);
  tick(45); pointer(foodNode,'pointerup'); foodNode.onclick(); assert.equal(count(),4);
  pointer(item('oldSnacks'),'pointerdown'); tick(9); pointer(item('oldSnacks'),'pointerup'); tick(39);
  pointer(item('oldSnacks'),'pointerdown'); tick(9); send(el('invGrid'),'scroll'); tick(39);
  pointer(item('oldSnacks'),'pointerdown'); tick(9); pointer(item('oldSnacks'),'pointermove',65); tick(39);
  assert.equal(count(),4);
  pointer(item('preservedFood'),'pointerdown'); tick(38); pointer(item('preservedFood'),'pointerup');
  assert.equal(g('inv.preservedFood'),4);
  g('P.hp=P.maxHp; P.st=STAM.max');
  pointer(item('oldSnacks'),'pointerdown'); tick(38); pointer(item('oldSnacks'),'pointerup'); assert.equal(count(),4);
  item('oldSnacks').onclick(); // consume the compatibility click after the hold
  g('P.hp=30; P.st=30');
  pointer(item('oldSnacks'),'pointerdown'); g('inv.oldSnacks=0'); tick(38); assert.equal(count(),0);
  g('inv.oldSnacks=4; bagObserve(); bagRender()');
  field('bagMode','manual');
  pointer(item('oldSnacks'),'pointerdown'); tick(38);
  assert.equal(count(),4); assert.equal(g('BAG_UI.moving'),'oldSnacks');
  pointer(item('oldSnacks'),'pointerup');
  g('bagCancelPlacement()'); field('bagMode','auto');
  pointer(item('axeStone'),'pointerdown'); tick(38); pointer(item('axeStone'),'pointerup');
  assert.equal(g('P.weapon'),'nata1');
  assert.equal(g('hbType("hallKey")'),null);
  assert.equal(g('hbType("carrotSeed")'),null);
  console.log('PASS hold duration, one use, cancellation, freshness items, full guard and placement isolation');

  const goods=json('[inv,prog.gear,prog.arms,prog.bag.order]');
  const belt=()=>json('prog.bag.belt');
  const start=belt();
  assert.equal(g('HB.defs.length'),10);
  assert.equal(g('HB.defs[9].kind'),'bp');
  item('preservedFood').onclick();
  action('ベルトに登録').onclick();
  assert(target(9).disabled);
  target(0).onclick(); assert.equal(belt()[0],'preservedFood');
  assert(!el('bagBeltUndo').hidden);
  el('bagBeltUndo').onclick(); assert.deepEqual(belt(),start);

  g('document.elementFromPoint=x=>x===80?$("bagBeltSlots").children[4]:null');
  pointer(item('oldSnacks'),'pointerdown',30,'mouse'); pointer(item('oldSnacks'),'pointermove',80,'mouse');
  assert(target(4).classList.contains('beltTarget')); assert(!el('bagBeltGhost').hidden);
  pointer(item('oldSnacks'),'pointerup',80,'mouse'); assert.equal(belt()[4],'oldSnacks');
  assert(el('bagBeltGhost').hidden); assert.equal(count(),4);
  pointer(item('preservedFood'),'pointerdown',30,'mouse');
  pointer(item('preservedFood'),'pointermove',90,'mouse'); pointer(item('preservedFood'),'pointerup',90,'mouse');
  assert.equal(belt()[4],'oldSnacks');

  pointer(item('axeStone'),'pointerdown'); pointer(item('axeStone'),'pointerup'); item('axeStone').onclick();
  const handle=action('ベルトへドラッグ');
  g('document.elementFromPoint=x=>x===110?$("bagBeltSlots").children[5]:null');
  handle.onpointerdown({button:0,isPrimary:true,pointerType:'touch',pointerId:1,clientX:30,clientY:40});
  pointer(handle,'pointermove',110); pointer(handle,'pointerup',110); handle.onclick();
  assert.equal(belt()[5],'axeStone'); assert.equal(g('BELT_UI.pick'),null);

  assert(g('beltWrite(0,"preservedFood")'));
  const oldUndo=g('BELT_UI.undo');
  assert(g('beltWrite(0,"axeStone")'));
  g('window.latestUndo=BELT_UI.undo'); g('BELT_UI.undo=window.latestUndo');
  assert.equal(oldUndo.rev+1,g('BELT_UI.revisions[0]'));
  g('BELT_UI.undo.rev-=1'); assert.equal(g('beltUndo()'),false);
  assert.equal(belt()[0],'axeStone');
  assert(g('beltWrite(0,"oldSnacks")'));
  tick(251); assert.equal(g('beltUndo()'),false);
  assert.deepEqual(json('[inv,prog.gear,prog.arms,prog.bag.order]'),goods);
  g('closeOverlay()'); key('1',el('cv')); assert.equal(count(),3);
  g('inv.oldSnacks=0; hbRefresh()');
  assert(el('items').children[0].classList.contains('empty'));
  g('inv.oldSnacks=2; hbRefresh()');
  assert(!el('items').children[0].classList.contains('empty'));
  g('foodTake("food",1); foodAdd("food",1,FOODS.food.life*.8); beltWrite(6,"food"); hbRefresh()');
  assert(el('items').children[6].classList.contains('f7w'));
  const slot=el('items').children[5];
  pointer(slot,'pointerdown');pointer(slot,'pointerup');
  assert.equal(g('P.weapon'),'axeStone');
  assert.equal(g('saveGame()'),true);
  const save=JSON.parse(saved.get(checkPrefix+'save'));
  assert.equal(save.v,1);
  assert.deepEqual(save.bag.belt,belt());
  assert(!JSON.stringify(save.bag).includes('expires'));
  for(const [k,v] of [['eiheiji_vs_beasts_v010','main'],['eiheiji_bagFx','mainFx'],
    ['eiheiji_p3e3uibag_save','ui1'],['eiheiji_p3e3uicheck_save','ui1Check'],['eiheiji_p3e3ui2_save','normal']]){
    assert.equal(saved.get(k),v);
  }
  console.log('PASS belt slots, manual target, mouse and touch drag, invalid drop, guarded undo, inventory, hotbar usage and save');

  const reload=openPage('check',check,saved,{animation:true,Renderer:BrokenRenderer});
  await go(reload,'btnContinue');
  assert.equal(reload.game('BAG_FX.timing'),'off');
  assert.deepEqual(JSON.parse(reload.game('JSON.stringify(prog.bag.belt)')),save.bag.belt);
  reload.game('BAG_FX.timing="standard"; BAG_FX.quality="standard"; openInv()');
  assert.equal(reload.game('BAG_FX.phase'),'open');
  assert.equal(reload.game('BAG_FX.failed'),true);
  assert.equal(reload.game('BAG_FX.model'),null);
  assert(reload.el('bagStage').hidden);
  assert.equal(reload.el('inv').hidden,false);
  reload.game('closeOverlay()');
  assert.equal(reload.game('BAG_FX.phase'),'closed');
  console.log('PASS configured settings, belt persistence, WebGL failure fallback and close');
}
run().catch(error=>{console.error(error);process.exitCode=1;});
