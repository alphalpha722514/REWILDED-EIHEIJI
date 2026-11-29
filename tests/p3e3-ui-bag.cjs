const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
process.env.SHOP_STARTUP_BAG='1';
const {openPage,go,html}=require('./p3e3-shop-startup.cjs');

const prefix='eiheiji_p3e3uicheck_';
const protectedKeys=['eiheiji_vs_beasts_v010','eiheiji_bagText','REWILDED_EIHEIJI_SETTINGS','eiheiji_p3e3shop_save',
  'eiheiji_p3e3search_save','eiheiji_p3e3check_save','eiheiji_p3e3search_detail','eiheiji_vs_beasts_p3e3farm',
  'eiheiji_p3e3uibag_save','eiheiji_p3e3uibag_bagText'];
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
  store.clear();
  for(const [key,val] of initial) assert.equal(values.get(key),val);
}
const mainSource=fs.readFileSync(require('node:path').join(__dirname,'../index.html'),'utf8');
assert.match(mainSource,/const SAVE_KEY='eiheiji_vs_beasts_v010'/);
assert(!mainSource.includes('function bagPreviewCheckStart'));
assert(!normalHTML.includes('function bagPreviewCheckStart'));
assert(checkHTML.includes('function bagPreviewCheckStart'));
verifyStorage(normalHTML,'eiheiji_p3e3uibag_');
verifyStorage(checkHTML,prefix);

async function run(){
  const p=openPage('check',checkHTML,saved);
  const g=p.game;
  const slots=()=>[...p.el('invGrid').querySelectorAll('button')].map(el=>el.dataset.item);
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
  field('bagMode','manual');
  const first=slots()[0], second=slots()[1];
  click(first); action('後ろへ').onclick();
  assert.deepEqual(slots().slice(0,2),[second,first]);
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
  assert.equal(g('saveGame()'),true);
  const savedBag=JSON.parse(saved.get(prefix+'save'));
  assert.equal(savedBag.v,1);
  assert.equal(savedBag.bag.mode,'manual');
  assert(!Object.hasOwn(savedBag.bag,'selected'));
  assert(!Object.hasOwn(savedBag.bag,'query'));
  assert.equal(savedBag.bag.order.includes('spoiledFood'),false);
  const loaded=openPage('check',checkHTML,saved);
  await go(loaded,'btnContinue');
  loaded.game('openInv()');
  assert.equal(loaded.game('prog.bag.mode'), 'manual');
  assert.equal(loaded.game('prog.gear.equip.head'),'forest_head');
  assert.equal(loaded.game('inv.oldSnacks'),5);
  assert.equal(loaded.el('invGrid').querySelector('.bagNew'),null);
  assert.equal(loaded.el('bagTextSize').value,'large');
  assert.equal(loaded.game('HB.defs.length'),10);
  console.log('PASS 菓子、廃棄、武器と防具、調査記録、カメラ、タッチ経路と中断、保存と再開、新規印');

  await go(p,'btnNew','bag-legacy');
  g('openInv()');
  assert.equal(g('inv.wood'),420);
  assert.equal(g('prog.bag.sort'),'kind');
  assert.equal(g('p3eSearchDone("hallKey")'),true);
  assert.equal(p.el('invGrid').querySelector('.bagNew'),null);
  await go(p,'btnNew','bag-empty');
  g('openInv()');
  assert.deepEqual(slots(),[]);
  assert.equal(p.el('invGrid').querySelectorAll('.bagVoid').length,12);
  assert.equal(p.el('bagEmpty').hidden,false);
  for(const name of protectedKeys) assert.equal(saved.get(name),'protected',name);
  console.log('PASS 旧形式、空の収納枠、本編と試遊版の保存・設定分離');
}
run().catch(error=>{console.error(error);process.exitCode=1;});
