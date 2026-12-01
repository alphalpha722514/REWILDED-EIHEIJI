const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
process.env.SHOP_STARTUP_BAG='1';
const {openPage,go,html}=require('./p3e3-shop-startup.cjs');

const equipmentPreview=process.env.SHOP_STARTUP_EQUIPMENT==='1';
const integratedPreview=process.env.SHOP_STARTUP_INTEGRATED==='1';
const animationPreview=integratedPreview||equipmentPreview||process.env.SHOP_STARTUP_ANIMATION==='1';
const prefix=integratedPreview?'eiheiji_p3e3ui6check_':equipmentPreview?'eiheiji_p3e3ui3check_':animationPreview?'eiheiji_p3e3ui2check_':'eiheiji_p3e3uicheck_';
const normalPrefix=integratedPreview?'eiheiji_p3e3ui6_':equipmentPreview?'eiheiji_p3e3ui3_':animationPreview?'eiheiji_p3e3ui2_':'eiheiji_p3e3uibag_';
const protectedKeys=['eiheiji_vs_beasts_v010','eiheiji_bagText','REWILDED_EIHEIJI_SETTINGS','eiheiji_p3e3shop_save',
  'eiheiji_p3e3search_save','eiheiji_p3e3check_save','eiheiji_p3e3search_detail','eiheiji_vs_beasts_p3e3farm',
  'eiheiji_p3e3uibag_save','eiheiji_p3e3uibag_bagText','eiheiji_p3e3uicheck_save','eiheiji_bagFx',
  'eiheiji_p3e3ui2_save','eiheiji_p3e3ui2_bagFx'].filter(key=>!key.startsWith(prefix));
const checkHTML=html('check');
const normalHTML=html('normal');
const saved=new Map(protectedKeys.map(key=>[key,'protected']));
function verifyStorage(html,prefix){
  const script=[...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)].filter(m=>!m[1].includes('src=')&&!m[1].includes('application/json'));
  for(const m of script) new vm.Script(m[2]);
  const initial=new Map(protectedKeys.filter(key=>!key.startsWith(prefix)).map(key=>[key,'protected']));
  const values=new Map(initial);
  class Storage{
    getItem(key){return values.get(key);}
    setItem(key,value){values.set(key,value);}
    removeItem(key){values.delete(key);}
    clear(){values.clear();}
  }
  vm.runInNewContext(script[0][2],{Storage});
  const store=new Storage();
  for(const key of initial.keys()){
    assert.equal(store.getItem(key),null);
    store.setItem(key,'changed'); store.removeItem(key);
  }
  store.setItem(prefix+'bagText','large');
  store.setItem(prefix+'save','work');
  assert.equal(store.getItem(prefix+'bagText'),'large');
  if(animationPreview){
    store.setItem(prefix+'bagFx','off');
    assert.equal(store.getItem(prefix+'bagFx'),'off');
  }
  store.clear();
  for(const [key,val] of initial) assert.equal(values.get(key),val);
}
const mainSource=fs.readFileSync(require('node:path').join(__dirname,'../index.html'),'utf8');
assert.match(mainSource,/const SAVE_KEY='eiheiji_vs_beasts_v010'/);
assert(!mainSource.includes('function bagPreviewCheckStart'));
assert(!normalHTML.includes('function bagPreviewCheckStart'));
assert(checkHTML.includes('function bagPreviewCheckStart'));
assert(/#inv \.bagGrid \.bagSlot img\s*\{[^}]*-webkit-touch-callout:none[^}]*-webkit-user-drag:none[^}]*pointer-events:none/.test(checkHTML),'画像のWebKit抑制設定');
assert(/#inv \.bagManual \.bagSlot\{touch-action:pan-y pinch-zoom\}/.test(checkHTML),'手動配置の縦スクロールとピンチを許可');
assert(/\.bagSlot\.bagMoving\{border:1px solid/.test(checkHTML),'移動元も通常枠と同じ実寸の境界線');
assert(/\.bagSlot\[aria-pressed=true\]\{border:1px solid/.test(checkHTML),'通常選択も枠の寸法を維持');
assert(/\.bagSlot\.bagMoving::after\{[^}]*position:absolute[^}]*pointer-events:none[^}]*inset 0 0 0 3px[^}]*animation:bag-move-start \.28s/.test(checkHTML),'実寸を変えない移動元の枠と短い発光');
assert(/\.bagMoveLabel\{display:none;[^}]*pointer-events:none\}[^}]*\.bagMoving \.bagMoveLabel\{display:block\}/.test(checkHTML),'移動元の文字は選択中だけ表示');
const targetSelector='.bagPlacing button[data-slot]:not(:disabled):not(.bagMoving)';
assert(checkHTML.includes(targetSelector+'::before{'),'有効な移動先だけに目印を付けるCSS');
verifyStorage(normalHTML,normalPrefix);
verifyStorage(checkHTML,prefix);

async function run(){
  const p=openPage('check',checkHTML,saved,{holdTimers:true});
  const g=p.game;
  const grid=p.el('invGrid');
  const slots=()=>[...grid.querySelectorAll('button[data-item]')].map(el=>el.dataset.item);
  const slot=id=>p.el('invGrid').querySelector(`[data-item="${id}"]`);
  const picture=id=>slot(id).querySelector('img').getAttribute('src');
  const click=id=>slot(id).onclick();
  const action=label=>[...p.el('bagDetail').querySelectorAll('button')].find(b=>b.textContent===label);
  const field=(id,value)=>{
    const el=p.el(id); el.value=value;
    (el.onchange||el.oninput)({target:el});
  };
  const pocket=kind=>p.el('bagPockets').onclick({target:p.el('bagPockets').querySelector(`[data-kind="${kind}"]`)});
  const camera=()=>g('JSON.stringify([camera.position.toArray(),camera.quaternion.toArray(),cam.yaw,cam.curDist])');
  const key=(code,target=p.el('bagCard'))=>{
    const event=new target.ownerDocument.defaultView.Event('keydown',{bubbles:true,cancelable:true});
    event.key=code;
    event.code=code;
    target.dispatchEvent(event);
  };
  const dispatch=(target,type,props={})=>{
    const event=new grid.ownerDocument.defaultView.Event(type,{bubbles:true,cancelable:true});
    Object.assign(event,props);
    target.dispatchEvent(event);
    return event;
  };
  const press=(target,type='pointerdown',x=45,pointerType='touch')=>{
    dispatch(target,type,{pointerType,pointerId:1,button:0,isPrimary:true,clientX:x,clientY:40});
  };
  const tick=n=>{for(let i=0;i<n;i++) p.step();};
  const markers=()=>[...p.el('inv').querySelectorAll(targetSelector)];
  const assertPlacementCleared=()=>{
    assert.equal(g('BAG_UI.moving'),null);
    assert.equal(grid.querySelector('.bagMoving'),null);
    assert.equal(markers().length,0);
    assert.equal(p.el('bagPlacementHint').hidden,true);
    assert.equal(p.el('bagPlacementCancel').hidden,true);
  };
  const hold=(id,pointerType='touch',over=slot(id))=>{
    const target=slot(id);
    const image=target.querySelector('img'), quantity=target.querySelector('.bagCount').textContent;
    press(over,'pointerdown',45,pointerType);
    tick(37);
    assert.equal(g('BAG_UI.moving'),null);
    tick(1);
    assert.equal(g('BAG_UI.moving'),id);
    assert(target.classList.contains('bagMoving'));
    assert.equal(target.querySelector('.bagMoveLabel').textContent,'移動元');
    assert.equal(target.querySelector('img'),image);
    assert.equal(target.querySelector('.bagCount').textContent,quantity);
    assert.equal(grid.querySelectorAll('.bagMoving').length,1);
    assert.equal(p.el('bagPlacementStatus').textContent,target.title+'を移動中');
    assert.equal(p.el('bagPlacementHint').hidden,false);
    assert.equal(p.el('bagPlacementHint').textContent,'移動先の収納枠をタップしてください。');
    assert.equal(p.el('bagPlacementCancel').hidden,false);
    assert(!markers().includes(target));
    assert(markers().some(b=>b.classList.contains('bagVoid')));
    press(over,'pointerup',45,pointerType);
    target.onclick(); // Safari can send a click when the long press is released.
    assert.equal(g('BAG_UI.moving'),id);
  };
  const tap=target=>{press(target); press(target,'pointerup'); target.onclick();};
  const position=id=>Number(slot(id).dataset.slot);
  const order=()=>JSON.parse(g('JSON.stringify(prog.bag.order)'));

  await go(p,'btnNew','bag-stock');
  assert.equal(g('HB.defs.length'),10);
  const pose=camera();
  key('0',p.el('cv'));
  assert.equal(p.el('inv').hidden,false);
  assert.equal(g('S.mode'),'menu');
  assert.equal(camera(),pose);
  const t=g('S.time'); p.step(); assert.equal(g('S.time'),t);
  assert.deepEqual(new Set(slots()),new Set(JSON.parse(g('JSON.stringify([...bagCounts().keys()])'))));
  assert(p.el('invGrid').querySelector('.bagVoid'));
  assert.match(picture('preservedFood'),/preservedFood\.webp$/);
  assert.match(picture('seed'),/seed\.webp$/);
  // Isolate the grid handlers from the game's pre-existing window contextmenu listener.
  for(const type of ['contextmenu','dragstart']) grid.addEventListener(type,event=>event.stopPropagation());
  const verifyNativeGuards=()=>{
    for(const target of [slot('seed').querySelector('img'),slot('wood').querySelector('img'),slot('seed')]){
      if(target.localName==='img') assert.equal(target.getAttribute('draggable'),'false');
      assert(dispatch(target,'contextmenu').defaultPrevented);
      assert(dispatch(target,'dragstart').defaultPrevented);
    }
    assert.equal(dispatch(grid,'dragstart').defaultPrevented,false);
    assert.equal(dispatch(p.el('bagSearch'),'dragstart').defaultPrevented,false);
    assert.equal(dispatch(p.el('bagSearch'),'touchstart').defaultPrevented,false);
  };
  verifyNativeGuards();
  tap(slot('seed'));
  assert.match(p.el('bagDetail').textContent,/大根の種/);
  assert.equal(slot('seed').getAttribute('aria-pressed'),'true');
  assertPlacementCleared();
  assert.equal(slot('wood').querySelector('.bagCount').textContent,'420');
  const gameState=g('JSON.stringify([inv,prog.gear,prog.arms,prog.p3.e3.shop])');
  pocket('material');
  for(const id of ['seed','carrotSeed','cabbageSeed','fertilizer','supplies']) assert(slots().includes(id),id);
  assert(!slots().includes('forest_head'));
  pocket('food');
  for(const id of ['oldSnacks','preservedFood','spoiledFood']) assert(slots().includes(id),id);
  pocket('tool');
  assert(slots().includes('forest_head')&&slots().includes('axeStone'));
  pocket('key');
  assert.deepEqual(slots(),['hallKey']);
  click('hallKey');
  assert.match(p.el('bagDetail').textContent,/壁掛けの鍵置き場/);
  assert(!action('捨てる')&&!action('食べる'));
  pocket('all');
  field('bagSearch','食料');
  assert(slots().includes('food')&&slots().includes('oldSnacks')&&!slots().includes('wood'));
  key('j',p.el('bagSearch'));
  assert.equal(g('P.atk===null && !keys.has("j")'),true);
  field('bagSearch','昔ながら');
  assert.deepEqual(slots(),['oldSnacks']);
  field('bagSearch','該当なし');
  assert.equal(p.el('bagEmpty').hidden,false);
  field('bagSearch','');
  field('bagSort','count');
  assert.equal(slots()[0],'wood');
  field('bagSort','name');
  assert.deepEqual(slots(),[...slots()].sort((a,b)=>g(`bagNames.compare(bagInfo("${a}",1).name,bagInfo("${b}",1).name)`)));
  field('bagSort','kind');
  const ranks=g('Object.keys(BAG_KINDS)');
  const kindRanks=slots().map(id=>ranks.indexOf(g(`bagInfo("${id}",1).kind`)));
  assert.deepEqual(kindRanks,[...kindRanks].sort((a,b)=>a-b));
  field('bagSort','obtained');
  assert.deepEqual(slots(),JSON.parse(g('JSON.stringify(prog.bag.obtained)')));
  // In UI-2 an automatic-mode hold uses edible items; a material still does nothing.
  const held=animationPreview?'seed':'oldSnacks';
  press(slot(held)); tick(40); press(slot(held),'pointerup');
  assert.equal(g('BAG_UI.moving'),null);
  field('bagMode','manual');
  verifyNativeGuards();
  const persistentState=g('JSON.stringify([inv,prog.f7,prog.gear,prog.arms,HB.defs,prog.p3.e3.shop])');
  const first=slots().find(id=>id==='wood'), distant=slots().at(-2);
  const firstPosition=position(first), distantPosition=position(distant);
  assert(distantPosition>firstPosition+10);
  hold(first,'touch',slot(first).querySelector('img')); tap(slot(distant));
  assert.equal(position(first),distantPosition);
  assert.equal(position(distant),firstPosition);
  assertPlacementCleared();

  const blankIndex=Number([...grid.querySelectorAll('button.bagVoid')].at(-1).dataset.slot);
  hold(first,'mouse');
  const blank=grid.querySelector(`[data-slot="${blankIndex}"]`);
  assert.equal(blank.disabled,false);
  tap(blank);
  assertPlacementCleared();
  assert.equal(position(first),blankIndex);
  assert.equal(order()[distantPosition],null);
  assert.equal(g('JSON.stringify([inv,prog.f7,prog.gear,prog.arms,HB.defs,prog.p3.e3.shop])'),persistentState);

  hold(first); tap(slot(first)); assert.equal(g('BAG_UI.moving'),null);
  hold(first); p.el('bagPlacementCancel').onclick(); assertPlacementCleared();
  press(slot(first)); tick(20); press(slot(first),'pointerup'); tick(25);
  assert.equal(g('BAG_UI.moving'),null);
  press(slot(first)); tick(20); press(slot(first),'pointermove',57); tick(25);
  assert.equal(g('BAG_UI.moving'),null);
  press(slot(first)); tick(20); dispatch(grid,'scroll'); tick(25);
  assert.equal(g('BAG_UI.moving'),null);
  assert.equal(dispatch(slot(first).querySelector('img'),'touchmove').defaultPrevented,false);
  press(slot(first)); tick(20); dispatch(slot(first),'touchcancel'); tick(25);
  assert.equal(g('BAG_UI.moving'),null);
  hold(first); press(slot(first),'pointercancel'); assertPlacementCleared();
  hold(first); dispatch(slot(first),'touchcancel'); assertPlacementCleared();
  hold(first); g('window.innerWidth=844; window.innerHeight=390'); dispatch(grid,'resize');
  assertPlacementCleared();
  hold(first); tap(slot(first)); assert.equal(g('BAG_UI.moving'),null);
  g('window.innerWidth=390; window.innerHeight=844'); dispatch(grid,'resize');
  hold(first); dispatch(grid,'blur'); assert.equal(g('BAG_UI.moving'),null);
  hold(first); key('Escape'); assert.equal(g('BAG_UI.moving'),null); assert.equal(p.el('inv').hidden,false);
  hold(first); p.el('btnInvClose').onclick(); assertPlacementCleared(); g('openInv()'); assertPlacementCleared();
  hold(first); field('bagSearch',''); assert.equal(g('BAG_UI.moving'),null);

  const unfiltered=order();
  field('bagMode','auto'); field('bagSort','count'); assert.equal(slots()[0],'wood');
  field('bagMode','manual'); assert.deepEqual(order(),unfiltered);
  pocket('food'); field('bagSearch','食料');
  const foodPosition=position('food'), snackPosition=position('oldSnacks');
  assert.equal(grid.querySelector(`[data-slot="${unfiltered.indexOf('wood')}"]`),null);
  hold('oldSnacks'); assert(!action('食べる'));
  assert.deepEqual(markers().filter(b=>b.dataset.item).map(b=>b.dataset.item),slots().filter(id=>id!=='oldSnacks'));
  for(const b of markers().filter(b=>!b.dataset.item)) assert.equal(unfiltered[Number(b.dataset.slot)]??null,null);
  tap(slot('food'));
  assert.equal(position('food'),snackPosition);
  assert.equal(position('oldSnacks'),foodPosition);
  assert.deepEqual(order().filter((id,i)=>i!==foodPosition&&i!==snackPosition),
    unfiltered.filter((id,i)=>i!==foodPosition&&i!==snackPosition));
  field('bagSearch',''); pocket('all');
  assert.equal(g('JSON.stringify([inv,prog.gear,prog.arms,prog.p3.e3.shop])'),gameState);
  field('bagTextSize','large');
  assert.equal(saved.get(prefix+'bagText'),'large');
  console.log('PASS 全収納、4分類、鍵保護、数量・画像、検索、4整列、手動配置、ゲーム入力分離');

  click('oldSnacks');
  const [hp,st]=JSON.parse(g('JSON.stringify([P.hp,P.st])'));
  action('食べる').onclick();
  assert.equal(g('inv.oldSnacks'),5);
  assert.equal(g('P.hp'),hp+g('P.maxHp')*.1);
  assert.equal(g('P.st'),st+g('STAM.max')*.1);
  click('spoiledFood'); action('捨てる').onclick();
  assert.equal(g('prog.f7.spoiled[0]'),0);
  click('forest_head'); action('装備する').onclick();
  assert.equal(g('prog.gear.equip.head'),'forest_head');
  click('axeStone'); action('持つ').onclick();
  assert.equal(g('P.weapon'),'axeStone');
  const selectedView=p.el('bagViews').querySelector('[data-view=gear]');
  p.el('bagViews').onclick({target:selectedView});
  assert.equal(p.el('bagLayout').dataset.view,'gear');
  p.el('btnShopRecords').onclick();
  assert.equal(p.el('shopRecords').hidden,false);
  assert.match(p.el('shopRecordList').textContent,/家族写真/);
  p.el('btnShopRecordClose').onclick();
  assert.equal(p.el('bagLayout').dataset.view,'gear');
  assert.equal(g('BAG_UI.selected'),'axeStone');
  const poseAfter=camera();
  key('Escape');
  assert.equal(camera(),poseAfter);
  assert.equal(g('S.mode'),'playing');
  const bagShortcut=p.el('items').children[9];
  const pointer=(type,x)=>{
    const event=new bagShortcut.ownerDocument.defaultView.Event(type,{bubbles:true,cancelable:true});
    Object.assign(event,{pointerType:'touch',pointerId:1,clientX:x,clientY:44});
    bagShortcut.dispatchEvent(event);
  };
  pointer('pointerdown',10); pointer('pointercancel',10); pointer('pointerup',10);
  assert.equal(p.el('inv').hidden,true);
  pointer('pointerdown',10); pointer('pointerup',30);
  assert.equal(p.el('inv').hidden,true);
  pointer('pointerdown',10); pointer('pointerup',10);
  assert.equal(p.el('inv').hidden,false);
  p.el('btnInvClose').onclick();
  assert.equal(g('S.mode'),'playing');

  g('inv.naegi=2'); p.step();
  g('openInv()');
  assert(slot('naegi').classList.contains('bagFlash'));
  assert(slot('naegi').querySelector('.bagNew'));
  click('naegi'); assert(!slot('naegi').querySelector('.bagNew'));
  g("prog.bag.sort='name'"); // 並べ替えの設定も通常のセーブ・ロードで残ること（2026-12-01）
  assert.equal(g('saveGame()'),true);
  const savedBag=JSON.parse(saved.get(prefix+'save'));
  assert.equal(savedBag.v,1);
  assert.equal(savedBag.bag.mode,'manual');
  assert(!Object.hasOwn(savedBag.bag,'selected'));
  assert(!Object.hasOwn(savedBag.bag,'query'));
  assert.equal(savedBag.bag.order.includes('spoiledFood'),false);
  assert.equal(savedBag.bag.order[blankIndex],first);
  assert(savedBag.bag.order.includes(null));
  const loaded=openPage('check',checkHTML,saved);
  await go(loaded,'btnContinue');
  loaded.game('openInv()');
  assert.equal(loaded.game('prog.bag.mode'), 'manual');
  assert.equal(loaded.game('prog.bag.sort'),'name');
  assert.equal(loaded.game('prog.gear.equip.head'),'forest_head');
  assert.equal(loaded.game('inv.oldSnacks'),5);
  assert.equal(loaded.el('invGrid').querySelector('.bagNew'),null);
  assert.equal(loaded.el('bagTextSize').value,'large');
  assert.equal(loaded.game('HB.defs.length'),10);
  assert.deepEqual(JSON.parse(loaded.game('JSON.stringify(prog.bag.order)')),savedBag.bag.order);
  assert.equal(loaded.el('invGrid').querySelector(`[data-slot="${blankIndex}"]`).dataset.item,first);
  console.log('PASS 菓子、廃棄、武器と防具、調査記録、カメラ、タッチ経路と中断、保存と再開、新規印');

  await go(p,'btnNew','bag-legacy');
  g('openInv()');
  assert.equal(g('inv.wood'),420);
  assert.equal(g('prog.bag.sort'),'kind');
  assert.equal(g('p3eSearchDone("hallKey")'),true);
  assert.equal(p.el('invGrid').querySelector('.bagNew'),null);
  const legacyOrder=g('JSON.stringify(bagData({mode:"manual",order:["wood","stone","wood"]}).order)');
  assert.equal(legacyOrder,'["wood","stone",null]');
  await go(p,'btnNew','bag-discard');
  g('openInv()');
  pocket('food');
  assert.equal(g('prog.f7.spoiled[0]'),2);
  click('spoiledFood'); action('捨てる').onclick();
  assert.equal(g('prog.f7.spoiled[0]'),0);
  assert.equal(g('inv.preservedFood'),3);
  pocket('key'); click('hallKey');
  assert(!action('捨てる')&&!action('食べる'));
  await go(p,'btnNew','bag-empty');
  g('openInv()');
  assert.deepEqual(slots(),[]);
  assert.equal(p.el('invGrid').querySelectorAll('.bagVoid').length,12);
  assert.equal(p.el('bagEmpty').hidden,false);
  for(const name of protectedKeys) assert.equal(saved.get(name),'protected',name);
  console.log('PASS 旧形式、空の収納枠、本編と試遊版の保存・設定分離');
}
run().catch(error=>{console.error(error);process.exitCode=1;});
