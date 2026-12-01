// 本編のコードを抽出し、ブラウザーを使わずに調査・食料・保存の境界を検証する。
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const html = fs.readFileSync(path.join(__dirname, '../index.html'), 'utf8');
function source(start, end) {
  const a = html.indexOf(start), b = html.indexOf(end, a + start.length);
  assert(a >= 0 && b > a, start);
  return html.slice(a, b);
}
const ctx = vm.createContext({assert, console});
const run = code => vm.runInContext(code, ctx);
run(`
  let prog, inv, stored, cannotSave=false, storageOK=true, dlgLock, p3ShopActionAfter;
  const P={hp:60,maxHp:130,st:30,full:50}, STAM={max:100}, SZ={order:'follow',upT:0};
  const P3A={inside:false}, STF_HERO={name:'主人公'}, STF_SZW={name:'スズキ'};
  const notices=[], dialogs=[], p3bClock=()=>[6,52], sounds=[];
  const performance={now:()=>1000};
  const held={act:true};
  let nearby=true, pending=null;
  const toast=text=>notices.push(text), sfx=name=>sounds.push(name), p3cSzNear=()=>nearby;
  const queueDialog=(lines,onClose)=>{dialogs.push(lines.map(l=>l[1]));pending=onClose;};
  const finishDialog=()=>{ const close=pending; pending=null; close?.(); };
  const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
  const noop=()=>{}, bedFoodAge=noop, f31SaveProg=()=>({}), f5Save=f31SaveProg;
  const f4Save=f5Save,f8Save=f5Save,paddySave=f5Save,f9Save=f5Save,f10Save=f5Save,
    kamaSave=f5Save,kamiSave=f5Save,szSave=f5Save,p3cSave=f5Save,facSave=f5Save;
  const P3B={carry:{mats:['wood','iron','seed']}};
  const syncChapter2=noop, GAPS=[], traps=[], NODES=[], stats={kills:17};
  const SAVE_KEY='eiheiji_vs_beasts_v010', checkpointStage=()=> 'cleared', stfNoSave=()=>false;
  const localStorage={setItem(key,data){if(cannotSave) throw Error('quota'); stored={key,data};}};
  const saveTrap=noop;
  const healPlayer=n=>{P.hp=Math.min(P.hp+n,P.maxHp);};
`);
const ranges = [
  ['const SHOP_ITEMS=', '// ---- 作業台：手持ちと食料庫'],
  ['const F7N=', 'function f7Busy('],
  ['function f7ReserveValue(', '\n'],
  ['function num(v,def', '\n'],
  ['function eat(k){', 'function healPlayer('],
  ['function p3Fresh()', '// ---- 資材置き場'],
  ['const SHOP_STASH_ITEMS=', 'function stashHere('],
  ['function saveGame(){', 'function saveTrap('],
  ['const P3E_SHOP_SEARCH=', 'function p3eShopFloor('],
];
run(ranges.map(([a,b])=>source(a,b)).join('\n'));
run(`
  const RNAME={...Object.fromEntries(Object.entries(SHOP_ITEMS).map(([id,item])=>[id,item.name])),rope:'縄',iron:'屑鉄',oldParts:'古い機械部品'};
  const reset=()=>{
    inv=Object.fromEntries([...Object.keys(RNAME),'food','wood'].map(k=>[k,0]));
    prog={p3:p3Fresh(),f7:f7Fresh(),stash:stashFresh(),arms:{},chapter2:{progress:{}}};
    notices.length=dialogs.length=sounds.length=0; pending=null; cannotSave=false; storageOK=true; nearby=true;
  };
  const byId=id=>P3E_SHOP_SEARCH.find(spot=>spot.id===id);
  const counts=Object.fromEntries(Object.keys(RNAME).map(id=>[id,0]));
  assert.deepEqual(P3E_SHOP_SEARCH.map(s=>s.level),[1,1,1,1,1,1,1,1,2,2,2,2]);
  for(const [i,spot] of P3E_SHOP_SEARCH.entries()){
    const expected=[
      {supplies:6,rope:1},{preservedFood:6},{oldSnacks:6},
      {seed:2,carrotSeed:1,cabbageSeed:1,fertilizer:4,farmTools:3,iron:2},{},{},
      {preservedFood:4,supplies:2,carrotSeed:1,cabbageSeed:1,fertilizer:2,farmTools:1,oldParts:2,iron:1},
      {},{preservedFood:2,supplies:2},{},{},{}
    ][i];
    assert.deepEqual(spot.give||{},expected);
    for(const [id,n] of Object.entries(spot.give||{})) counts[id]+=n;
  }
  assert.equal(Object.keys(SHOP_ITEMS).length,8);
  assert.equal(Object.keys(SHOP_ITEMS).reduce((n,id)=>n+counts[id],0),44);
  assert.equal(Object.values(counts).reduce((a,b)=>a+b,0),50);
  assert.equal(P3E_SHOP_SEARCH.filter(x=>x.detail).length,5);
  assert.equal(p3eSearchMarks(1,{x:0,z:0}).length,8);
  assert.equal(p3eSearchMarks(2,{x:0,z:0}).length,4);

  reset(); inv.rope=9; inv.supplies=9999;
  p3eSearchOpen({shopSearch:byId('supplies')}); assert.equal(inv.rope,9);
  assert.equal(held.act,false);
  finishDialog(); assert(!p3eSearchDone('supplies')&&inv.rope===9);
  inv.supplies=0; cannotSave=true;
  assert(!p3eSearchFinish(byId('supplies'))&&inv.rope===9&&inv.supplies===0);
  assert(!p3eSearchFinish(byId('food'))&&f7Count('preservedFood')===0&&!p3eSearchDone('food'));
  assert.deepEqual(prog.chapter2.progress.e3shop,{});
  cannotSave=false; assert(p3eSearchFinish(byId('supplies'))&&inv.rope===10&&inv.supplies===6);
  assert.equal(JSON.parse(stored.data).v,1); assert.equal(stored.key,SAVE_KEY);
  assert.equal(JSON.parse(stored.data).inv.supplies,6);
  assert.equal(JSON.parse(stored.data).p3.e3.shop.supplies,412);
  held.act=true; p3eSearchOpen({shopSearch:byId('supplies')});
  assert.equal(held.act,false);
  assert.equal(dialogs.at(-1)[0],'使えそうな日用品はすでに回収した。');
  finishDialog(); assert.equal(inv.supplies,6);
  reset(); p3eSearchOpen({shopSearch:byId('notice')}); assert(!p3eSearchDone('notice'));
  assert(dialogs[0][1].endsWith('今後の情報共有および避難に関する連絡は、集会所を拠点として行います。'));
  reset(); assert(!p3eSearchDone('notice')); // 閉じずに読み直しても確定しない。
  for(const order of [['notice','hallKey'],['hallKey','notice']]){
    reset();
    assert(p3eSearchFinish(byId(order[0]))&&!p3eSearchReady());
    assert(p3eSearchFinish(byId(order[1]))&&p3eSearchReady());
    assert.equal(p3eSearchCount(),2);
    assert.equal(notices.filter(t=>t==='地図に集会所の位置が記録された').length,1);
    assert.equal(dialogs.flat().filter(t=>t.includes('次はそこを')).length,1);
    assert.equal(dialogs.flat().filter(t=>t.includes('何か手掛かり')).length,order[0]==='notice'?1:0);
    assert(!p3eSearchFinish(byId('notice')));
    assert(p3eSearchFinish(byId('fridge'))&&p3eSearchCount()===3);
    for(const spot of P3E_SHOP_SEARCH) p3eSearchFinish(spot);
    assert.equal(p3eSearchCount(),12);
    assert.equal(notices.filter(t=>t==='よろず屋の全調査地点を確認した（12/12）').length,1);
    const saved=JSON.parse(stored.data);
    prog.p3=p3Load(saved.p3);
    assert(p3eSearchReady()&&p3eSearchCount()===12&&!p3eSearchFinish(byId('hallKey')));
    assert.deepEqual(saved.chapter2.progress.e3shop,saved.p3.e3.shop);
    delete saved.p3.e3.shop;
    prog.p3=p3Load(saved.p3,saved.chapter2.progress);
    const before={...inv}, dialogCount=dialogs.length;
    assert.equal(p3eSearchCount(),12);
    assert(p3eSearchReady()&&!p3eSearchFinish(byId('supplies'))&&!p3eSearchFinish(byId('notice')));
    assert.deepEqual(inv,before); assert.equal(dialogs.length,dialogCount);
    prog.p3=p3Load(saved.p3); assert.equal(p3eSearchCount(),0);
  }
  const mixed=p3Load({v:1,e3:{shop:{notice:0,photo:10,hallKey:-1,diary:1440}}},
    {e3shop:{notice:100,hallKey:1439,letter:0,fridge:'0',diary:1.5,stock:false,kitchen:1440,bogus:10}}).e3.shop;
  assert.deepEqual(mixed,{notice:0,photo:10,hallKey:1439,letter:0});
  for(const bad of [null,[],false,'123',123]) assert.deepEqual(p3Load(null,{e3shop:bad}).e3.shop,{});
  reset(); prog.p3=p3Load(null,{e3shop:{notice:42}});
  assert(!p3eSearchDone('supplies')&&p3eSearchFinish(byId('supplies'))&&inv.supplies===6);
  reset(); nearby=false; p3eSearchFinish(byId('notice')); p3eSearchFinish(byId('hallKey'));
  assert(p3eSearchReady()&&!dialogs.flat().some(t=>t.includes('行ってみようぜ')));

  const stash=stashLoad({v:1,komyoji:{seed:1,carrotSeed:2,cabbageSeed:3,fertilizer:4,farmTools:5,supplies:6,iron:7,oldSnacks:8}});
  assert.deepEqual(stash.komyoji,{seed:1,carrotSeed:2,cabbageSeed:3,fertilizer:4,farmTools:5,supplies:6,iron:7});
  reset();
  foodAdd('food',1); foodAdd('preservedFood',2);
  P.hp=60; P.full=50; eat('food'); const ordinary=[P.hp,P.full];
  P.hp=60; P.full=50; eat('preservedFood');
  assert.deepEqual([P.hp,P.full],ordinary);
  assert.equal(inv.preservedFood,1);
  assert.equal(f7ReserveValue('preservedFood',1),2);
  assert.equal(f7ReserveValue('food',1),1);
  f7Age(100000); assert.equal(f7Count('preservedFood'),1);
  const moved=foodTake('preservedFood',1); foodAddB('preservedFood',moved,'store');
  assert.equal(inv.preservedFood,0); assert.equal(f7Count('preservedFood','store'),1);
  prog.f7=f7Load(f7Save()); assert.equal(f7Count('preservedFood','store'),1);
  inv.oldSnacks=4; P.hp=20; P.st=40; eat('oldSnacks');
  assert.deepEqual([P.hp,P.st,inv.oldSnacks],[33,50,3]);
  P.hp=130; P.st=99; eat('oldSnacks'); assert.deepEqual([P.hp,P.st,inv.oldSnacks],[130,100,2]);
  P.hp=129; eat('oldSnacks'); assert.deepEqual([P.hp,P.st,inv.oldSnacks],[130,100,1]);
  eat('oldSnacks'); assert.equal(inv.oldSnacks,1);
`);
const hotbar = source('function hbDefs(){', 'function hbBuild()') + source('function hotbarPick(', 'function hotbarWheel(');
run(`
  let HB={}; const ARMS_ORDER=Array.from({length:12},(_,i)=>'w'+i);
  const HB_EXTRA=['oldSnacks','preservedFood']; prog.arms=Object.fromEntries(ARMS_ORDER.map(id=>[id,1]));
` + hotbar + `
  HB.defs=hbDefs();
  assert.equal(HB.defs[8].id,'oldSnacks'); assert.equal(HB.defs[9].kind,'bp');
  P.st=45; hotbarPick(8); assert.equal(inv.oldSnacks,0);
`);
console.log('PASS: 地点別報酬・成功と失敗・保存と再開・両方の発見順・完了通知・食料と菓子・ホットバー');
