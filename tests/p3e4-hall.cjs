// Run the distributed game with LinkeDOM and real Three.js geometry.
// The renderer and audio are mocked. No pixel, FPS or Safari claims follow from this test.
const assert = require('node:assert/strict');
const fs = require('node:fs');
process.env.SHOP_STARTUP_HALL = '1';
const {openPage, go, html} = require('./p3e3-shop-startup.cjs');

const labels = {
  board:'玄関の掲示板', bedding:'布団と毛布', message:'大広間の書き置き', table:'長机と生活用品',
  evacuees:'避難者名簿・移動記録', damage:'周辺地域の被害記録', stock:'備蓄物資の棚', firstAid:'救急用品の収納場所',
};
const hallGoal = '集会所で上志比の異変に関する手掛かりを探す';
const next = '住民の避難先を特定する';
const completed = '集会所の全調査地点を確認した（8/8）';
const gameKey = 'eiheiji_vs_beasts_v010';
const normalKey = 'eiheiji_p3e4hall_save';
const checkKey = 'eiheiji_p3e4hallcheck_save';
const storageKeys = [gameKey,'REWILDED_EIHEIJI_SETTINGS','eiheiji_equipQuality','eiheiji_p3e3ui6_save','eiheiji_p3e3ui6check_save','eiheiji_p3e3search_save'];
const saves = new Map(storageKeys.map(key => [key,'protected']));
const normalSetting = 'eiheiji_p3e4hall_bagFx', checkSetting = 'eiheiji_p3e4hallcheck_bagFx';

function controller(page){
  const {game:g, el} = page;
  const tick = n => { for(let i=0;i<n;i++) page.step(); };
  const json = expr => JSON.parse(g('JSON.stringify('+expr+')'));
  const hud = text => { page.step(); assert.equal(el('objText').textContent,text); };
  const notices = text => [...el('toasts').children].filter(el=>el.textContent===text).length;
  const nearby = label => g("curInter?.label")===label;
  async function through(label){
    tick(16);
    assert(nearby(label),'HUD 操作 '+label+' / '+g('curInter?.label'));
    g('interact()');
    for(let i=0;i<16;i++){ await Promise.resolve(); page.step(); }
    assert.equal(g('P3A.busy'),false);
  }
  function read(id, again=false){
    g(`(()=>{
      const p=window.hallInspectPoints[${JSON.stringify(id)}], spot=P3E_HALL_SEARCH.find(s=>s.id===${JSON.stringify(id)});
      P.x=P._px=p.x; P.z=P._pz=p.z;
      P.facing=Math.atan2(P3IN.hall.o.x+spot.x-P.x,P3IN.hall.o.z+spot.z-P.z);
    })()`);
    tick(16);
    const expected=labels[id]+(again?'を確認する':'を調べる');
    assert(nearby(expected),expected+' / '+g('curInter?.label'));
    g('interact()');
    assert.equal(g('S.mode'),'dialog');
  }
  function dialog(max=10){
    const lines=[];
    while(g("S.mode==='dialog'")&&lines.length<max){
      lines.push([el('dlgName').textContent,el('dlgText').textContent]);
      tick(12); g('advanceDialog()');
    }
    assert.equal(g('S.mode'),'playing');
    return lines;
  }
  function reachablePoints(){
    // Trace cardinal steps through the actual avatar collision predicate, then find an interaction approach for every mark.
    const points=json(`(()=>{
      const I=P3A.interior, size=0.25, {o,w,d}=I.def;
      const reached=new Set(), queue=[[Math.round((P.x-o.x)/size),Math.round((P.z-o.z)/size)]], result={};
      const nearest={};
      const original=[P.x,P.z,P.facing];
      for(let i=0;i<queue.length;i++){
        const [ix,iz]=queue[i], key=ix+','+iz;
        if(reached.has(key)) continue;
        reached.add(key);
        const x=o.x+ix*size, z=o.z+iz*size;
        if(x<o.x || x>o.x+w || z<o.z || z>o.z+d || !szWalkable(x,z) || !szFree(x,z,P.r)) continue;
        P.x=x; P.z=z;
        for(const mark of I.marks){
          if(!mark.hallSearch) continue;
          const dx=mark.x-x, dz=mark.z-z, distance=Math.hypot(dx,dz), id=mark.hallSearch.id;
          P.facing=Math.atan2(dx,dz);
          if(distance>0.75&&p3eHallScore(mark)<Infinity&&(!nearest[id]||distance<nearest[id])){
            nearest[id]=distance; result[id]={x,z};
          }
        }
        queue.push([ix+1,iz],[ix-1,iz],[ix,iz+1],[ix,iz-1]);
      }
      [P.x,P.z,P.facing]=original;
      window.hallInspectPoints=result;
      return result;
    })()`);
    assert.deepEqual(Object.keys(points).sort(),Object.keys(labels).sort());
  }
  return {g,el,json,tick,hud,through,read,dialog,reachablePoints,notices};
}

const start=(page,id,scenario)=>go(page,id,scenario,{startupFrames:28});

async function run(){
  const normalHTML=html('normal'), checkHTML=html('check');
  assert(!normalHTML.includes('function hallPreviewCheckStart'));
  assert(!fs.readFileSync('index.html','utf8').includes('hallPreviewStart'));
  const options={transitions:true};
  const normal=openPage('normal',normalHTML,saves,options), n=controller(normal);
  await start(normal,'btnNew');
  assert.equal(n.g('SAVE_KEY'),normalKey);
  assert.equal(n.g('readSave().v'),1);
  assert.equal(n.g('p3eSearchReady() && !P3A.inside'),true);
  n.hud(hallGoal);
  assert.deepEqual(n.json('objective()[1]'),n.json('({x:p3cBld(16)[0],z:p3cBld(16)[1]})'));
  assert.equal(n.g("e1Style(p3cBld(16))==='public' && p3eShopAtDoor(p3eHallDoor())"),true);
  await n.through('集会所に入る');
  assert.equal(n.g("P3A.inside&&P3A.inId==='hall'&&szHere()&&SZ.order==='follow'"),true);
  assert.equal(n.g('szWalkable(P.x,P.z)&&szFree(P.x,P.z,P.r)&&!REG.live.group.visible'),true);
  assert.equal(n.g('p3eSearchDone("hallKey")'),true);
  assert.deepEqual(n.json('P3A.interior.rooms.map(r=>r.name)'),['玄関・廊下','大広間','事務室','物資倉庫']);
  n.reachablePoints();
  assert.equal(n.g(`(()=>{
    const {o}=P3IN.hall;
    return !szFree(o.x+11,o.z+3,P.r) && !szFree(o.x+7.65,o.z+7.72,P.r) &&
      szFree(o.x+11,o.z+6,P.r) && szFree(o.x+13.5,o.z+4.7,P.r);
  })()`),true);
  assert.deepEqual(n.json(`(()=>{
    const I=P3A.interior;
    const path=[P.x,P.z,camera.position.x,camera.position.z];
    P.x=I.def.o.x+10; P.z=I.def.o.z+4;
    camera.position.x=I.def.o.x+12; camera.position.z=P.z;
    p3bInteriorTick(0);
    const hidden=I.uppers.some(u=>!u.m.visible);
    camera.position.x=I.def.o.x+8;
    p3bInteriorTick(0);
    const restored=I.uppers.every(u=>u.m.visible);
    [P.x,P.z,camera.position.x,camera.position.z]=path;
    return [hidden,restored,I.windowLights.length];
  })()`),[true,true,3]);
  console.log('PASS 建物#16・正式入口・四室・8地点への歩行経路・壁と家具の当たり・カメラ側の壁の表示・スズキ同行');
  console.log('集会所の室内ジオメトリ',n.json(`(()=>{
    let meshes=0,triangles=0;
    P3A.interior.g.traverse(m=>{if(m.isMesh){meshes++; triangles+=(m.geometry.index?.count??m.geometry.attributes.position.count)/3;}});
    return {meshes,triangles};
  })()`));

  const initial=n.json('[inv.preservedFood,inv.supplies]');
  n.g('window.hallBeforeStock=P3A.interior');
  n.read('stock');
  assert.deepEqual(n.json('[inv.preservedFood,inv.supplies]'),initial);
  assert.equal(n.g('p3eHallCount()'),0);
  n.g("window.hallStorageSet=Storage.prototype.setItem; Storage.prototype.setItem=function(){throw Error('quota');}");
  n.dialog();
  assert.equal(n.g("P3A.interior===window.hallBeforeStock && p3eHallCount()===0 && !journalRecords().some(r=>r.id==='hall:stock')"),true);
  assert.deepEqual(n.json('[inv.preservedFood,inv.supplies]'),initial);
  assert.equal(n.notices('調査を保存できなかった。結果は確定していない。'),1);
  n.g('Storage.prototype.setItem=window.hallStorageSet; inv.supplies=9999');
  n.read('stock'); n.dialog();
  assert.equal(n.g('p3eHallCount()'),0);
  assert.equal(n.g('inv.preservedFood'),initial[0]);
  n.g('inv.supplies='+initial[1]);
  n.read('stock'); n.dialog();
  assert.equal(n.g('p3eHallCount()'),1);
  assert.equal(n.g('P3A.interior!==window.hallBeforeStock'),true);
  assert.deepEqual(n.json('[inv.preservedFood,inv.supplies]'),initial.map(n=>n+2));
  n.read('stock',true);
  assert.match(n.dialog()[0][1],/回収した/);
  assert.deepEqual(n.json('[inv.preservedFood,inv.supplies]'),initial.map(n=>n+2));
  console.log('PASS 保存失敗と容量超過の取り消し、棚の表示更新、取得後の再調査');

  n.read('evacuees');
  assert.match(n.dialog()[1][1],/残っている住民は別の場所へ移動/);
  n.hud(hallGoal);
  assert.equal(n.g("journalRecords().some(r=>r.id==='hall:damage')"),false);
  n.g("BAG_FX.timing='off'; openInv(); journalOpen()");
  assert.match(n.el('journalProgress').textContent,/集会所 2\/8/);
  n.g("journalShowIndex(true); $('journalSearch').value='集会所を出る'; $('journalSearch').oninput()");
  const evacEntry=n.el('shopRecordList').querySelector('[data-record="hall:evacuees"]');
  assert(evacEntry,'集会所の資料を本文検索で見つけられる');
  assert.equal(n.el('shopRecordList').querySelector('[data-record="hall:damage"]'),null);
  evacEntry.onclick();
  assert.match(n.el('journalPages').textContent,/外の様子を確認しながら/);
  n.g("journalMark('hall:evacuees'); journalClose(); $('btnInvClose').onclick()");
  assert.equal(n.g("journalState().marks.includes('hall:evacuees')"),true);
  assert.equal(n.g("p3eHallCount()===2 && !p3eHallReady()"),true);
  const midpoint=openPage('normal',normalHTML,new Map(saves),options), mid=controller(midpoint);
  await start(midpoint,'btnContinue');
  mid.hud(hallGoal);
  assert.equal(mid.g("p3eHallCount()===2&&p3eHallDone('evacuees')&&!p3eHallReady()"),true);
  assert.deepEqual(mid.json('[inv.preservedFood,inv.supplies]'),initial.map(n=>n+2));

  n.read('damage');
  n.g('szPut(P.x-1,P.z,P.facing)');
  const story=n.dialog();
  assert.match(story[1][1],/見張りをしているような個体/);
  assert.equal(story.length,6);
  assert.equal(story.filter(([speaker])=>speaker==='スズキ').length,2);
  n.hud(next);
  assert.equal(n.g('objective()[1]'),null);
  n.g(`(()=>{
    const p=P3A.interior.marks.find(m=>m.exit);
    P.x=P._px=p.x; P.z=P._pz=p.z-0.68;
    szPut(P.x-1.0,P.z,P.facing); SZ.order='wait';
  })()`);
  assert.equal(n.g('szHere()'),true);
  assert.equal(n.g('p3eHallContains(szSave().x,szSave().z)'),false);
  await n.through('集会所から出る');
  assert.equal(n.g("!P3A.inside&&REG.live.group.visible&&szHere()&&!p3eHallContains(SZ.x,SZ.z)&&SZ.order==='wait'"),true);
  n.hud(next);
  await n.through('集会所に入る');
  assert.equal(n.g('szHere()'),false);
  n.read('damage',true);
  assert.equal(n.dialog().length,2);
  for(const id of ['board','bedding','message','table','firstAid']){ n.read(id); n.dialog(); }
  assert.equal(n.g('p3eHallCount()'),8);
  assert.equal(n.notices(completed),1);
  n.read('firstAid',true); n.dialog();
  assert.equal(n.notices(completed),1);
  n.g("P.x=P._px=P3IN.hall.o.x+12.2; P.z=P._pz=P3IN.hall.o.z+13.6");
  await n.through('集会所から出る');
  await n.through('集会所に入る');
  assert.equal(n.g('p3eHallCount()'),8);
  n.read('stock',true); n.dialog();
  assert.deepEqual(n.json('[inv.preservedFood,inv.supplies]'),initial.map(n=>n+2));
  assert.equal(n.notices(completed),1);
  console.log('PASS 名簿先行・同行会話・HUDと方向案内・野帳の未発見非表示／検索／しおり・全8地点・終了後の再入室');

  const reloaded=openPage('normal',normalHTML,saves,options), r=controller(reloaded);
  await start(reloaded,'btnContinue');
  r.hud(next);
  assert.equal(r.g("p3eHallReady()&&p3eHallCount()===8 && journalState().marks.includes('hall:evacuees')"),true);
  assert.deepEqual(r.json('[inv.preservedFood,inv.supplies]'),initial.map(n=>n+2));
  assert.equal(r.g('p3eSearchDone("hallKey") && readSave().v===1'),true);
  assert.equal(r.notices(completed),0);

  const check=openPage('check',checkHTML,saves,options), c=controller(check);
  assert.equal(c.g('SAVE_KEY'),checkKey);
  for(const scenario of ['locked','noticeOnly','keyOnly']){
    await start(check,'btnNew',scenario);
    await c.through('集会所の入口を調べる');
    assert.equal(c.g('P3A.inside'),false);
    assert.equal(c.g('p3eSearchReady()'),false);
    assert.match(c.el('toasts').lastElementChild.textContent,/よろず屋/);
  }
  for(const first of ['notice','hallKey']){
    await start(check,'btnNew',first==='notice'?'keyOnly':'noticeOnly');
    c.g('p3eSearchFinish(P3E_SHOP_SEARCH.find(s=>s.id==='+JSON.stringify(first)+'))');
    c.dialog();
    assert.equal(c.g('p3eSearchReady()'),true);
    await c.through('集会所に入る');
  }
  console.log('PASS 未解放・文書のみ・鍵のみの入室制限、よろず屋の両取得順から入室');

  await start(check,'btnNew','unlocked');
  c.hud(hallGoal);
  assert.equal(c.g('!P3A.inside&&p3eHallCount()===0'),true);
  await start(check,'btnNew','first');
  assert.equal(c.g("P3A.inside&&p3eHallCount()===0"),true);
  c.reachablePoints();
  await start(check,'btnNew','damage');
  assert.equal(c.g("P3A.inside&&p3eHallDone('damage')&&p3eHallCount()===1&&!p3eHallReady()"),true);
  c.g("SZ.order='wait'");
  c.read('evacuees');
  assert.equal(c.dialog().length,4);
  c.hud(next);
  assert.equal(c.g('objective()[1]'),null);
  await start(check,'btnNew','evacuees');
  assert.equal(c.g("p3eHallDone('evacuees')&&p3eHallCount()===1&&!p3eHallReady()"),true);
  await start(check,'btnNew','complete');
  assert.equal(c.g('p3eHallReady()&&p3eHallCount()===8&&inv.preservedFood===2&&inv.supplies===2'),true);
  c.read('stock',true); c.dialog();
  assert.equal(c.notices(completed),0);
  c.g(`window.hallOriginalContinue=continueGame;
    continueGame=()=>{window.hallLegacyData=readSave(); return window.hallOriginalContinue();}`);
  await start(check,'btnNew','legacy');
  assert.equal(c.g("window.hallLegacyData.v===1&&!Object.hasOwn(window.hallLegacyData.p3.e3,'hall')"),true);
  c.g('continueGame=window.hallOriginalContinue');
  assert.equal(c.g('p3eHallCount()===0&&p3eSearchReady()&&p3bState().e3.s[7]===1&&SZ.joined'),true);
  assert.deepEqual(c.json('p3Load({v:1,e3:{hall:{stock:1439,firstAid:1440,bogus:2,board:"120"}}}).e3.hall'),{stock:1439});
  saves.set(normalSetting,'normal'); saves.set(checkSetting,'check');
  assert.equal(n.g("localStorage.getItem('"+checkSetting+"')"),null);
  assert.equal(c.g("localStorage.getItem('"+normalSetting+"')"),null);
  c.g(`localStorage.removeItem('${normalKey}'); localStorage.clear()`);
  assert(saves.has(normalKey)&&saves.has(checkKey));
  for(const key of storageKeys) assert.equal(saves.get(key),'protected');
  console.log('PASS 被害記録先行・同行なし、独立版全9状態、旧セーブ、再読込、試遊版と本編の保存・設定分離');
}
run().catch(error=>{ console.error(error); process.exitCode=1; });
