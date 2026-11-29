// Equipment regression with real Three.js models, skinned geometry, and raycasting.
const assert=require('node:assert/strict');
const fs=require('node:fs');
process.env.SHOP_STARTUP_EQUIPMENT='1';
const {openPage,go,html,TestRenderer}=require('./p3e3-shop-startup.cjs');
const integrated=process.env.SHOP_STARTUP_INTEGRATED==='1';
const PREFIX=integrated?'eiheiji_p3e3ui6check_':'eiheiji_p3e3ui3check_';
const KEY=PREFIX+'save';

class ProbeRenderer extends TestRenderer {
  constructor(options){super(); this.canvas=options?.canvas; this.draws=0;}
  render(){this.draws++;}
}
class BrokenRenderer extends ProbeRenderer {
  constructor(options){
    if(options?.canvas?.id==='bagStage') throw new Error('dedicated context unavailable');
    super(options);
  }
}
class FailedPainter extends ProbeRenderer {
  render(){
    if(this.canvas?.id==='bagStage') throw new Error('dedicated draw failed');
    super.render();
  }
}
const storedKeys=['eiheiji_vs_beasts_v010','eiheiji_equipQuality','eiheiji_bagFx','REWILDED_EIHEIJI_SETTINGS',
  'eiheiji_p3e3ui2_save','eiheiji_p3e3ui2check_save','eiheiji_p3e3ui2_bagFx','eiheiji_p3e3uibag_save',
  'eiheiji_p3e3ui3_save','eiheiji_p3e3ui3_equipQuality'];

function controller(page){
  const {el,game:g}=page, doc=el('inv').ownerDocument, Stage=el('equipStage');
  const tick=n=>{for(let i=0;i<n;i++) page.step();};
  const json=code=>JSON.parse(g('JSON.stringify('+code+')'));
  const emit=(target,type,prop={})=>{
    const event=new doc.defaultView.Event(type,{bubbles:true,cancelable:true});
    Object.assign(event,prop);
    target.dispatchEvent(event);
    return event;
  };
  function pointer(type,target,x,y,pointerType='mouse',pointerId=1,extra={}){
    return emit(target,type,{clientX:x,clientY:y,pointerId,pointerType,button:0,isPrimary:pointerId===1,...extra});
  }
  Stage.getBoundingClientRect=()=>({left:100,top:50,width:250,height:270});
  el('equipFigure').getBoundingClientRect=()=>({left:35,top:50,width:380,height:270});
  Object.defineProperties(el('equipPicker'),{offsetWidth:{value:192},offsetHeight:{value:136}});
  const slot=key=>el('equipSlots').querySelector('[data-equip-slot='+key+']');
  const candidate=name=>[...el('equipCandidates').children].find(row=>row.textContent.startsWith(name));
  const tab=key=>el('bagViews').onclick({target:el('bagViews').querySelector('[data-view='+key+']')});
  const enter=()=>{g('openInv()');tab('gear');tick(1);assert.equal(g('equipShowing()'),true);};
  function drag(source,destination,type='mouse',target=[189,144]){
    doc.elementFromPoint=()=>destination;
    pointer('pointerdown',source,12,12,type);
    pointer('pointermove',Stage,...target,type);
    pointer('pointerup',Stage,...target,type);
  }
  const modelAt=part=>json(`(()=>{
    const art=EQUIP_UI.art, box=art.hit.find(b=>b.userData.part===${JSON.stringify(part)});
    const p=box.getWorldPosition(new THREE.Vector3()).project(art.camera);
    return [100+(p.x+1)*125,50+(1-p.y)*135];
  })()`);
  const map=()=>json('EQUIP_UI.art.hit.map(b=>b.userData.part)');
  return {el,g,doc,tick,json,emit,pointer,slot,candidate,tab,enter,drag,modelAt,map,Stage};
}

async function test(){
  const check=html('check'), normal=html('normal');
  const main=fs.readFileSync('index.html','utf8');
  assert(!normal.includes('ui3PreviewCheckStart'));
  assert(!main.includes('ui3PreviewCheckStart'));
  assert(normal.includes(integrated?'eiheiji_p3e3ui6_equipQuality':'eiheiji_p3e3ui3_equipQuality'));
  assert(!normal.includes(PREFIX+'equipQuality'));
  const saved=new Map(storedKeys.map(k=>[k,'protected']));
  const page=openPage('check',check,saved,{transitions:true,holdTimers:true,Renderer:ProbeRenderer});
  const c=controller(page), {el,g,tick,json,pointer,doc,Stage,slot,candidate,tab,drag,modelAt}=c;
  await go(page,'btnNew','ui3-owned');
  const camera=()=>json('[camera.position,camera.quaternion,cam.yaw,cam.dist,pm.g.position,pm.g.rotation]');
  const beforeCamera=camera();
  const writeBefore=saved.get(KEY);
  const gameBefore=json('[prog.gear,prog.arms,inv,prog.bag.order,prog.bag.belt,P.dur,P.weapon]');
  c.enter();
  assert.deepEqual(camera(),beforeCamera);
  assert.equal(saved.get(KEY),writeBefore);
  assert.equal(g('EQUIP_UI.art.model.g===pm.g'),false);
  assert.equal(g('EQUIP_UI.art.model.skin.geometry.attributes.position.count===pm.skin.geometry.attributes.position.count'),true);
  assert.equal(g('EQUIP_UI.art.model.skin.geometry===pm.skin.geometry'),false);
  assert.equal(g('EQUIP_UI.art.weapon.parent===EQUIP_UI.art.pivot&&EQUIP_UI.art.pivot.parent===EQUIP_UI.art.model.armR.userData.hand'),true);
  assert.equal(el('equipSlots').children.length,5);
  for(const part of ['head','chest','legs','feet']) assert(slot(part));
  assert.match(slot('head').textContent,/未装備/);
  assert.match(slot('feet').textContent,/町民の作業靴/);
  assert.equal(g('uiPreviewRenderer.canvas.parentNode===$("equipStage")'),true);
  console.log('PASS 独立モデルと同一形状、武器・防具・未装備、表示時のセーブと本編カメラ');

  const picker=el('equipPicker'), link=el('equipPickerLink'), labels={head:'頭',chest:'胸',legs:'脚',feet:'靴',weapon:'手持ち'};
  assert.equal(picker.hidden,true);
  const anchors=new Map();
  for(const [part,label] of Object.entries(labels)){
    el('equipReset').onclick(); slot(part).onclick(); g('EQUIP_UI.goal=null'); tick(1);
    assert.equal(picker.hidden,false);
    assert.equal(el('equipPickerTitle').textContent,label+'の候補');
    assert.equal(slot(part).getAttribute('aria-expanded'),'true');
    assert.equal(link.hidden,false);
    assert(parseFloat(picker.style.left)>=0&&parseFloat(picker.style.left)+192<=380);
    anchors.set(part,parseFloat(link.style.top));
  }
  assert(anchors.get('head')<anchors.get('chest')&&anchors.get('chest')<anchors.get('legs')&&anchors.get('legs')<anchors.get('feet'));
  const handAnchor=link.style.left;
  pointer('pointerdown',Stage,210,130);
  pointer('pointermove',Stage,278,133);
  pointer('pointerup',Stage,278,133);tick(1);
  assert.equal(picker.hidden,false,'rotation does not dismiss the picker');
  assert.notEqual(link.style.left,handAnchor);

  const background=[101,51];
  assert.equal(g('equipRay(101,51)'),null);
  pointer('pointerdown',Stage,...background,'touch');
  pointer('pointerup',Stage,...background,'touch');
  assert.equal(picker.hidden,true);
  assert.equal(g('EQUIP_UI.part'),'weapon','dismissal keeps the selected equipment actions');
  el('equipReset').onclick();tick(1);
  const headTap=modelAt('head');
  pointer('pointerdown',Stage,...headTap,'touch');
  pointer('pointerup',Stage,...headTap,'touch');
  assert.equal(picker.hidden,false);
  assert.equal(el('equipPickerTitle').textContent,'頭の候補');
  assert.match(candidate('山守の保安帽').textContent,/合計軽減 \+3pt/);
  el('equipPickerClose').onclick(); assert.equal(picker.hidden,true);
  assert.equal(slot('head').getAttribute('aria-expanded'),'false');

  // Responsive fit works on the figure's local coordinates in both orientations.
  const mobile=json(`equipPickerLayout({x:61,y:0,w:219,h:244},{x:169,y:102},
    {left:128,right:212,top:19,bottom:226},192,136,340)`);
  assert.deepEqual(mobile,{x:73,y:252,dock:true});
  const wide=json(`equipPickerLayout({x:68,y:4,w:580,h:260},{x:349,y:105},
    {left:305,right:391,top:21,bottom:235},192,136,652)`);
  assert.equal(wide.dock,false);
  assert(wide.x>=68&&wide.x+192<=648&&wide.y>=4&&wide.y+136<=264);
  assert.equal(saved.get(KEY),writeBefore);
  el('equipReset').onclick();tick(1);
  console.log('PASS 5部位の吹き出しと3Dへの追従、縦横の収まり、背景とボタンで閉じる');

  slot('head').onclick();
  assert(candidate('山守の保安帽'));
  tick(22);
  assert(g('EQUIP_UI.view.distance')<2.6);
  el('equipReset').onclick();
  tick(1);
  const oldSaved=saved.get(KEY), oldSet=json('SCALE_FX.emit.blue.length');
  el('equipTry').onclick();
  slot('head').onclick();
  candidate('蒼鱗の頭部装甲').firstElementChild.onclick();
  tick(1);
  assert.match(slot('head').textContent,/蒼鱗/);
  assert.equal(g('EQUIP_UI.art.model.layers.head.find(l=>l.visible).userData.variant'),'blue');
  assert.equal(g('SCALE_FX.emit.blue.length'),oldSet);
  assert.equal(g('pm.layers.head.some(l=>l.visible)'),false);
  assert.equal(saved.get(KEY),oldSaved);
  assert.deepEqual(json('[prog.gear,prog.arms,inv,prog.bag.order,prog.bag.belt,P.dur,P.weapon]'),gameBefore);
  assert.match(el('equipCompare').textContent,/現在試着増減/);
  c.emit(el('bagCard'),'keydown',{key:'Escape'});
  assert.equal(picker.hidden,true);
  assert.equal(g('EQUIP_UI.trial.gear.equip.head'),'blue_head');
  assert.equal(saved.get(KEY),oldSaved);
  el('equipOriginal').onclick(); tick(1);
  assert.match(slot('head').textContent,/未装備/);
  el('equipOriginal').onclick(); tick(1);
  const expected=json('equipNumbers(EQUIP_UI.trial)');
  g('BAG_FX.timing="standard"');
  el('equipCommit').onclick();tick(1);
  assert.equal(g('prog.gear.equip.head'),'blue_head');
  assert.deepEqual(json('equipNumbers(equipLive())'),expected);
  assert.equal(g('pm.layers.head.find(l=>l.visible).userData.variant'),'blue');
  assert.equal(JSON.parse(saved.get(KEY)).prog.gear.equip.head,'blue_head');
  assert(slot('head').classList.contains('equipFlash'));
  g('BAG_FX.timing="off"');
  el('equipTry').onclick();
  console.log('PASS 試着・現在切替、独立エミッター、本編と保存の不変性、部位確定・性能一致');

  // PC drag from the inventory into a wrong, then the correct, real equipment slot.
  const bag=id=>el('invGrid').querySelector('[data-item='+id+']');
  drag(bag('forest_head'),slot('feet'));
  assert.equal(g('prog.gear.equip.head'),'blue_head');
  drag(bag('forest_head'),slot('head'));
  assert.equal(g('prog.gear.equip.head'),'forest_head');
  assert.equal(g('prog.gear.owned.filter(id=>id==="forest_head").length'),1);
  doc.elementFromPoint=()=>slot('head');
  const stock=bag('blue_head');
  pointer('pointerdown',stock,10,10);
  pointer('pointermove',Stage,170,130);
  assert.equal(el('equipGhost').hidden,false);
  assert(el('equipFigure').classList.contains('equipPickerDragging'));
  pointer('pointercancel',Stage,170,130);
  assert.equal(el('equipGhost').hidden,true);
  assert(!el('equipFigure').classList.contains('equipPickerDragging'));
  assert.equal(g('prog.gear.equip.head'),'forest_head');
  assert.equal(g('equipChange("head","fake_head")'),false);

  el('equipReset').onclick();tick(1);
  const initialYaw=g('EQUIP_UI.view.yaw'), initialDist=g('EQUIP_UI.view.distance');
  pointer('pointerdown',Stage,180,130);
  pointer('pointermove',Stage,180+Math.PI*2/.012,145);
  pointer('pointerup',Stage,180,145);
  const yaw=g('EQUIP_UI.view.yaw');
  assert(Math.abs(Math.cos(yaw)-Math.cos(initialYaw))<1e-9);
  assert.notEqual(g('EQUIP_UI.view.pitch'),.085);
  pointer('pointerdown',Stage,128,195,'touch',1);
  pointer('pointerdown',Stage,170,195,'touch',2);
  pointer('pointermove',Stage,208,195,'touch',2);
  pointer('pointerup',Stage,208,195,'touch',2);
  pointer('pointerup',Stage,128,195,'touch',1);
  assert(g('EQUIP_UI.view.distance')<initialDist);
  el('equipPan').onclick();
  pointer('pointerdown',Stage,190,145);
  pointer('pointermove',Stage,215,167);
  pointer('pointerup',Stage,215,167);
  assert.notEqual(g('EQUIP_UI.view.x'),0);
  el('equipReset').onclick();
  assert.equal(g('EQUIP_UI.view.x'),0);
  assert.equal(g('EQUIP_UI.view.distance'),initialDist);
  pointer('pointerdown',Stage,160,144);
  pointer('pointermove',Stage,188,138);
  pointer('pointerup',Stage,188,138);el('equipZoomIn').onclick();tick(1);
  const head=modelAt('head');
  assert.equal(g(`equipRay(${head.join(',')})`),'head');
  slot('head').onclick();
  // Draw immediately after selecting so hit-testing sees the camera it will use at drop.
  g('EQUIP_UI.goal=null');tick(1);
  drag(candidate('蒼鱗の頭部装甲').lastElementChild,Stage,'touch',modelAt('head'));
  assert.equal(g('prog.gear.equip.head'),'blue_head');
  assert.equal(g('equipRay(101,51)'),null);
  assert.deepEqual(camera(),beforeCamera);
  console.log('PASS 無効・有効ドロップ、PC所持品、実Raycast、回転・拡大・ピンチ・位置調整と中断');

  slot('weapon').onclick();
  el('equipReset').onclick(); tick(1);
  const hand=modelAt('weapon');
  assert.equal(g(`equipRay(${hand.join(',')})`),'weapon');
  drag(candidate('石の手斧').lastElementChild,Stage,'touch',hand);
  assert.equal(g('P.weapon'),'axeStone');
  tick(1);
  assert.equal(g('EQUIP_UI.art.weapon.parent===EQUIP_UI.art.pivot'),true);
  assert.equal(g('prog.arms.axeStone'),90);
  slot('weapon').onclick();
  el('equipReturn').onclick();tick(1);
  assert.equal(g('P.weapon'),null);
  assert.equal(g('EQUIP_UI.art.weapon'),null);
  slot('head').onclick();
  drag(slot('head'),el('invGrid'));
  assert.equal(g('prog.gear.equip.head'),null);
  slot('head').onclick();
  candidate('蒼鱗の頭部装甲').firstElementChild.onclick();
  drag(el('equipRemoveGrip'),el('equipReturn'),'touch');
  assert.equal(g('prog.gear.equip.head'),null);
  assert(g('prog.gear.owned.includes("blue_head")'));
  slot('feet').onclick();
  el('equipTry').onclick();
  candidate('蒼鱗の足部装甲').firstElementChild.onclick();
  assert.equal(g('EQUIP_UI.trial.gear.equip.feet'),'blue_feet');
  c.emit(doc,'resize');tick(1);
  assert.equal(g('EQUIP_UI.trial'),null);
  assert.equal(g('prog.gear.equip.feet'),'work_feet');
  assert(c.emit(slot('feet'),'contextmenu').defaultPrevented);
  assert(c.emit(candidate('蒼鱗の足部装甲').firstElementChild,'dragstart').defaultPrevented);
  assert(!c.emit(el('bagSearch'),'dragstart').defaultPrevented);
  console.log('PASS 既存武器の持ち替えと解除、防具解除、アイテム非複製、試着破棄、Safari抑制の範囲');

  const shared={world:g('pm.skin.geometry'),glow:g('SA.time'),render:g('uiPreviewRenderer')};
  let disposed=0;
  shared.world.addEventListener('dispose',()=>disposed++);
  for(const scenario of ['ui3-empty','ui3-blue','ui3-raw','ui3-mixed']){
    g('closeOverlay()');await go(page,'btnNew',scenario);c.enter();
    const expectedSet={'ui3-blue':'blue','ui3-raw':'raw'}[scenario];
    if(expectedSet){
      assert.equal(g('f47Stats().set'),expectedSet);
      assert.equal(g(`EQUIP_UI.art.model.previewScale.emit.${expectedSet}.some(o=>o.userData.layer.visible)`),true);
      assert(g('EQUIP_UI.art.particles.some(s=>s?.visible)'));
    }
    if(scenario==='ui3-empty') assert.equal(g('P.weapon===null&&G47S.every(k=>prog.gear.equip[k]===null)'),true);
    if(scenario==='ui3-raw') assert.equal(g('f31MaxHp(prog.level)'),g('P.maxHp'));
    if(scenario==='ui3-mixed') assert.equal(g('f47Stats().set'),null);
  }
  assert.equal(g('uiPreviewRenderer'),shared.render,'single reused UI context');
  assert.equal(g('EQUIP_UI.art.model.previewScale.time')===shared.glow,false);
  el('equipQuality').value='minimum';el('equipQuality').onchange({target:el('equipQuality')});
  tick(2);
  assert.equal(el('equipStill').hidden,false);
  const draws=shared.render.draws;
  tick(10);
  assert.equal(shared.render.draws,draws);
  g('closeOverlay()'); tick(3);
  assert.equal(shared.render.draws,draws);
  assert.equal(el('bagStage').parentNode,el('inv'));
  c.emit(doc,'pagehide'); assert.equal(disposed,0);
  assert.equal(g('EQUIP_UI.art'),null);
  assert.equal(saved.get(PREFIX+'equipQuality'),'minimum');
  for(const key of storedKeys) assert.equal(saved.get(key),'protected');
  console.log('PASS 全装備シナリオ、蒼鱗と変異鱗、専用資源の再使用、静止描画、停止、保存分離');

  const old=JSON.parse(saved.get(KEY));delete old.bag; saved.set(KEY,JSON.stringify(old));
  const reloaded=openPage('check',check,saved,{transitions:true,Renderer:BrokenRenderer});
  await go(reloaded,'btnContinue');
  const alt=controller(reloaded);alt.enter();
  assert.equal(alt.g('readSave().v'),1);
  assert.equal(alt.g('prog.gear.equip.head'),old.prog.gear.equip.head);
  assert.equal(alt.g('EQUIP_UI.trial'),null);
  assert.equal(alt.el('equipStatic').hidden,false);
  alt.slot('head').onclick();
  assert.equal(alt.el('equipPicker').hidden,false);
  alt.el('equipTry').onclick();
  alt.candidate('変異した鱗の頭部装甲').firstElementChild.onclick();
  assert.match(alt.el('equipStatic').textContent,/変異した鱗の頭部装甲/);
  assert.equal(alt.g('prog.gear.equip.head'),old.prog.gear.equip.head);
  alt.el('equipCommit').onclick();
  assert.equal(alt.g('readSave().prog.gear.equip.head'),'raw_head');
  const lost=openPage('check',check,saved,{transitions:true,Renderer:FailedPainter});
  await go(lost,'btnContinue');
  const l=controller(lost);l.enter(); assert.equal(l.el('equipStatic').hidden,false);
  console.log('PASS 旧形式と再開、作成・描画エラー時の装備操作と試着');
}
test().catch(e=>{ console.error(e);process.exitCode=1; });
