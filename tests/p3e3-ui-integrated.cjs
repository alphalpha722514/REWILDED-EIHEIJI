const assert=require('node:assert/strict');
const fs=require('node:fs');
process.env.SHOP_STARTUP_INTEGRATED='1';
const {openPage,go,html,TestRenderer}=require('./p3e3-shop-startup.cjs');
const prefix='eiheiji_p3e3ui6check_', saveKey=prefix+'save';
const guards=[
  'eiheiji_vs_beasts_v010','REWILDED_EIHEIJI_SETTINGS','eiheiji_bagFx','eiheiji_equipQuality',
  'eiheiji_p3e3ui6_save','eiheiji_p3e3ui6_bagFx','eiheiji_p3e3ui3_save','eiheiji_p3e3ui3check_save',
  'eiheiji_p3e3ui2check_save','eiheiji_p3e3uicheck_save','eiheiji_p3e3search_save','eiheiji_p3e3check_save',
];
class Painter extends TestRenderer{
  constructor(options){super();this.canvas=options?.canvas;this.draws=0;}
  render(){this.draws++;}
}
const saved=new Map(guards.map(k=>[k,'protected']));
const settings=new Map(saved);
const check=html('check'),normal=html('normal');
const options={transitions:true,holdTimers:true,Renderer:Painter};
function controller(p){
  const {el,game:g}=p, doc=el('inv').ownerDocument;
  const tick=n=>{for(let i=0;i<n;i++)p.step();};
  const json=expr=>JSON.parse(g('JSON.stringify('+expr+')'));
  const event=(target,type,props={})=>{
    const e=new doc.defaultView.Event(type,{bubbles:true,cancelable:true});Object.assign(e,props);target.dispatchEvent(e);
    return e;
  };
  const tapKey=key=>event(el('journalCard'),'keydown',{key});
  const point=(target,type,x,y)=>event(target,type,{clientX:x,clientY:y,pointerId:1,pointerType:'touch',button:0,isPrimary:true});
  const search=text=>{el('journalSearch').value=text;el('journalSearch').oninput();};
  const ids=()=>[...el('journalPages').querySelectorAll('[data-record]')].map(node=>node.dataset.record);
  const goToc=id=>el('shopRecordList').querySelector('[data-record="'+id+'"]').onclick();
  return {el,g,doc,tick,json,event,tapKey,point,search,ids,goToc};
}
async function run(){
  assert(!normal.includes('uiIntegratedCheckStart'));
  assert(!fs.readFileSync('index.html','utf8').includes('uiIntegratedCheckStart'));
  const p=openPage('check',check,saved,options), c=controller(p),{el,g,doc,tick,json,point,ids,search,goToc,tapKey}=c;
  await go(p,'btnNew','ui6-journey');
  const camera=()=>g('JSON.stringify([camera.position,camera.quaternion])'), openingCamera=camera();
  g('openInv()');
  const snack=()=>el('invGrid').querySelector('[data-item=oldSnacks]');
  const action=label=>[...el('bagDetail').querySelectorAll('button')].find(b=>b.textContent===label);
  snack().onclick();
  const [hp,st,num]=json('[P.hp,P.st,inv.oldSnacks]');
  point(snack(),'pointerdown',20,20);tick(38);point(el('invGrid'),'pointerup',20,20);
  assert.equal(g('inv.oldSnacks'),num-1);
  assert(Math.abs(g('P.hp')-hp-g('P.maxHp')*.1)<1e-8);
  assert(Math.abs(g('P.st')-st-g('STAM.max')*.1)<1e-8);
  action('ベルトに登録').onclick();el('bagBeltSlots').querySelector('[data-belt="7"]').onclick();
  assert.equal(g('prog.bag.belt[7]'),'oldSnacks');
  assert.equal(g('hbDefs().length'),10);
  el('bagViews').onclick({target:el('bagViews').querySelector('[data-view=gear]')});tick(1);
  const chest=()=>el('equipSlots').querySelector('[data-equip-slot=chest]');
  chest().onclick();
  el('equipTry').onclick();
  const raw=[...el('equipCandidates').children].find(b=>b.textContent.startsWith('変異した鱗の胸部装甲'));
  doc.elementFromPoint=()=>chest();
  point(raw.lastElementChild,'pointerdown',10,10);
  point(chest(),'pointermove',111,75);point(chest(),'pointerup',111,75);tick(3);
  assert.equal(g('EQUIP_UI.trial.gear.equip.chest'),'raw_chest');
  assert.equal(g('prog.gear.equip.chest'),'work_chest');
  assert.equal(g('EQUIP_UI.failed'),false);
  assert.match(el('equipDiagnostic').textContent,/描画成功.*変異した鱗の胸部装甲/);
  el('equipCommit').onclick();
  assert.equal(g('readSave().prog.gear.equip.chest'),'raw_chest');
  const snapshot=()=>{const data=JSON.parse(saved.get(saveKey));delete data.journal;return data;};
  const gameBefore=snapshot(), gpu=g('renderer');
  g('BAG_FX.timing="standard"');
  el('btnShopRecords').onclick();
  assert.equal(g('JOURNAL.phase'),'opening');assert.equal(el('inv').hidden,true);
  assert.equal(g('EQUIP_UI.trial'),null);
  const baseDraws=gpu.draws;
  tick(37);assert.equal(g('JOURNAL.phase'),'opening');tick(1);assert.equal(g('JOURNAL.phase'),'open');
  assert.equal(gpu.draws,baseDraws);
  assert.equal(camera(),openingCamera);
  assert.match(el('journalProgress').textContent,/5\/12/);
  assert.deepEqual(ids(),['shop:notice']);
  assert.match(el('journalPages').textContent,/獣の出没が増加/);
  assert(!el('shopRecordList').querySelector('[data-record="shop:snacks"]'));
  const seal=()=>el('journalPages').querySelector('[data-mark]');
  seal().onclick();
  assert.deepEqual(json('prog.journal.marks'),['shop:notice']);
  el('journalContents').onclick();
  search('日記');
  assert.equal(el('shopRecordList').querySelectorAll('[data-record]').length,1);
  goToc('shop:diary');
  assert.equal(el('journalIndex').hidden,true);
  assert.match(el('journalPages').textContent,/落ち着いたら、またここで店を開けたい。/);
  assert.equal(el('journalSheet').hidden,false);
  tick(18);assert.equal(el('journalSheet').hidden,false);tick(1);assert.equal(el('journalSheet').hidden,true);
  seal().onclick();
  el('journalContents').onclick();search('今度帰ったときには');goToc('shop:letter');
  assert.match(el('journalPages').textContent,/今度帰ったときには、久しぶりにみんなでご飯を食べましょう。/);
  el('journalContents').onclick();search('家族写真');goToc('shop:photo');
  assert(el('journalPages').querySelector('img').src.endsWith('/assets/shop/family.webp'));
  const pages=el('journalPages');
  point(pages,'pointerdown',120,50);point(pages,'pointermove',118,122);point(pages,'pointerup',116,132);
  assert.deepEqual(ids(),['shop:photo']);
  point(pages,'pointerdown',120,50);point(pages,'pointerup',45,54);
  assert.deepEqual(ids(),['shop:diary']);
  tapKey('ArrowLeft');
  assert.deepEqual(ids(),['shop:photo']);
  point(el('journalPrev'),'pointerdown',60,20);tick(28);point(el('journalPrev'),'pointerup',60,20);el('journalPrev').onclick();
  assert.deepEqual(ids(),['shop:hallKey']);
  assert.deepEqual(json('prog.journal.marks'),['shop:notice','shop:diary']);
  assert.deepEqual(snapshot(),gameBefore,'reading only changes the optional journal field');
  assert.equal(g('keys.size'),0);
  assert.equal(camera(),openingCamera);
  el('btnShopRecordClose').onclick();tick(18);
  assert.equal(g('JOURNAL.phase'),'closing');tick(1);
  assert.equal(el('inv').hidden,false);assert.equal(g('BAG_UI.view'),'gear');
  assert.equal(g('JOURNAL.phase'),'closed');
  g('BAG_FX.timing="off";closeOverlay();openPause()');
  el('btnPauseJournal').onclick();
  assert.deepEqual(ids(),['shop:hallKey']);
  el('btnShopRecordClose').onclick();assert.equal(g('S.mode'),'paused');
  el('btnResume').onclick();assert.equal(g('S.mode'),'playing');
  assert.equal(g('readSave().v'),1);
  console.log('PASS バッグ使用→ベルト→ドラッグ試着→確定→野帳→本編、正本・カメラ・旧操作');

  g('openInv()');
  const art=g('EQUIP_UI.art'), renderer=g('uiPreviewRenderer');
  for(const quality of ['light','minimum','standard']){
    g(`uiSetQuality('${quality}')`);tick(1);
    assert.equal(g('EQUIP_UI.quality'),quality);
    assert.equal(g('uiPreviewRenderer'),renderer);
    assert.equal(g('EQUIP_UI.art'),art);
  }
  g("uiSetQuality('auto');UI_LOAD.changed=-10000");
  let time=0;
  const sample=(ms,n)=>{for(let i=0;i<n;i++) g(`uiSampleLoad(${ms},${time+=ms},true)`);};
  sample(45,9);sample(16,180);assert.equal(g('uiQuality()'),'standard');
  sample(42,118);assert.equal(g('uiQuality()'),'light');
  sample(45,45);assert.equal(g('uiQuality()'),'light','cooldown blocks immediate flapping');
  sample(45,155);assert.equal(g('uiQuality()'),'minimum');
  sample(16,500);assert.equal(g('uiQuality()'),'light','quality can recover after sustained fast frames');
  assert.equal(JSON.parse(saved.get(prefix+'bagFx')).quality,'auto');
  for(const key of guards) assert.equal(saved.get(key),'protected');
  console.log('PASS 統合設定、短い負荷と継続負荷の区別、ヒステリシス、レンダラー共用、保存分離');

  const loaded=openPage('check',check,saved,options), read=controller(loaded);
  await go(loaded,'btnContinue');
  read.g('openPause()');read.el('btnPauseJournal').onclick();
  assert.deepEqual(read.ids(),['shop:hallKey']);
  assert.deepEqual(read.json('prog.journal.marks'),['shop:notice','shop:diary']);
  read.g("window.matchMedia=query=>({matches:query==='(min-width: 701px)'})");
  read.event(read.doc,'resize');
  assert.deepEqual(read.ids(),['shop:hallKey','shop:photo']);
  read.point(read.el('journalNext'),'pointerdown',190,22);
  read.event(read.doc,'blur');read.tick(40);
  assert.deepEqual(read.ids(),['shop:hallKey','shop:photo']);
  assert.equal(read.g('JOURNAL.hold'),null);
  assert.equal(read.g('readSave().prog.gear.equip.chest'),'raw_chest');
  read.el('btnShopRecordClose').onclick();read.el('btnResume').onclick();
  assert.equal(read.g("p3eSearchFinish(P3E_SHOP_SEARCH.find(s=>s.id==='supplies'))"),true);
  read.g('openPause()');read.el('btnPauseJournal').onclick();
  assert.deepEqual(read.ids(),['shop:hallKey','shop:photo'],'adding an earlier record keeps the saved record ID');
  assert.equal(read.g("prog.journal.read.includes('shop:supplies')"),false);
  assert.deepEqual(read.json('prog.journal.marks'),['shop:notice','shop:diary']);
  const old=openPage('check',check,settings,options), legacy=controller(old);
  await go(old,'btnNew','ui4-legacy');
  assert.equal(legacy.g('readSave().v'),1);
  assert.equal(legacy.g('prog.journal.last'),null);
  assert.deepEqual(legacy.json('prog.journal.marks'),[]);
  assert.equal(legacy.g('p3eSearchCount()'),5);
  assert(legacy.g('Object.keys(prog.gear.owned).length>4'));
  assert.equal(legacy.g('readSave().inv.oldSnacks'),6);
  const np=openPage('normal',normal,new Map(),options);
  await go(np,'btnNew');assert.equal(np.game('p3eSearchCount()'),0);
  np.game('openPause()');np.el('btnPauseJournal').onclick();
  assert.match(np.el('journalPages').textContent,/折り畳まれた|折り畳んだ紙/);
  assert.equal(np.el('shopRecordList').querySelectorAll('[data-record]').length,1);
  np.el('btnShopRecordClose').onclick();
  np.game("freshState();S.mode='playing';openPause()");np.el('btnPauseJournal').onclick();
  assert.match(np.el('journalPages').textContent,/まだ調査記録はない/);
  console.log('PASS 発見済みだけの目次、本文検索、複数しおり、旧形式と続き、見開き、長押し中断、通常版の空欄');
}
run().catch(e=>{console.error(e);process.exitCode=1;});
