// LinkeDOM and Three.js geometry with a test renderer. No GPU, browser, or audio device.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
process.env.SHOP_STARTUP_WORLD='1';
const {openPage,go,html}=require('./p3e3-shop-startup.cjs');
const normal=html('normal'), check=html('check');
const keys=['eiheiji_vs_beasts_v010','REWILDED_EIHEIJI_SETTINGS','eiheiji_p3base_save','eiheiji_p3basecheck_save'];
const saved=new Map(keys.map(k=>[k,'keep']));
const open=kind=>openPage(kind,kind==='normal'?normal:check,saved,{transitions:true});
const start=(p,stage,id='btnNew')=>go(p,id,stage,{startupFrames:52,region:['cooking','truck'].includes(stage)?'komyoji':'kamishihi'});
const get=(g,expr)=>JSON.parse(g('JSON.stringify('+expr+')'));
const q=id=>JSON.stringify(id);
function dialog(p){
  const g=p.game;
  for(let i=0;i<30&&g("S.mode==='dialog'");i++){
    for(let j=0;j<15;j++) p.step();
    g('advanceDialog()');
  }
  assert.equal(g('S.mode'),'playing');
}
async function transition(p,code){
  let finished=false;
  const result=Promise.resolve(p.game(code)).finally(()=>{finished=true;});
  for(let i=0;i<44&&!finished;i++){await Promise.resolve();p.step();}
  assert(finished,code);
  return result;
}
function capture(g){
  return get(g,`(()=>{
    const {level,panes,yard,field}=REG.live.recovery;
    return [level,panes.visible,yard.visible,field.visible];
  })()`);
}
function cell(g,id){
  return get(g,`(()=>{
    const b=KAMI.D.bld[${id}],c=E1.cells.get(e1Key(b[0],b[1]));
    if(E1.busy) e1Cancel();
    if(!c.o){e1Start(c); for(let i=0;i<5&&!c.o;i++) e1Step(5);}
    return {level:c.o.level,tri:c.o.meshes[0].geometry.index.count/3,cols:c.o.cols.map(v=>[v.x,v.z,v.h])};
  })()`);
}
async function landscapes(){
  const p=open('check'),g=p.game;
  await start(p,'before');
  const sceneState=`(()=>{
    lightK.day=0;lightK.dusk=0;lightK.night=1;
    e4Update(REG.live,P3A.HQ.x,P3A.HQ.z);
  })()`;
  g(sceneState);
  assert.deepEqual(capture(g),[0,false,true,false]);
  const ids=get(g,'[...E4_HOUSES]');
  assert.deepEqual(ids,[276,294,87]);
  assert.equal(g("P3E5_SHELTERS.refuge.building===49&&!E4_HOUSES.has(49)&&!E4_HOUSES.has(255)"),true);
  assert.equal(g(`E4_HOUSES.size===[...E1.cells.values()].flatMap(c=>c.bld).filter(id=>E4_HOUSES.has(id)).length`),true);
  const before=ids.map(id=>cell(g,id));
  const beside=cell(g,154);
  const countBefore=g('REG.live.recovery.field.geometry.index.count/3');
  g(`window.disposals=0;
    E1.cells.get(e1Key(...KAMI.D.bld[276].slice(0,2))).o.meshes[0].geometry.addEventListener('dispose',()=>disposals++);
    worldPreviewLevel(p3bState(),p3cState(),1);`+sceneState);
  assert.deepEqual(capture(g),[1,true,false,false]);
  g('lightK.night=0;lightK.day=1;e4Update(REG.live,P3A.HQ.x,P3A.HQ.z)');
  assert.equal(g('REG.live.recovery.panes.visible'),false);
  g("worldPreviewLevel(p3bState(),p3cState(),2);"+sceneState);
  assert.deepEqual(capture(g),[2,true,false,true]);
  assert.equal(g('disposals'),1);
  const restored=ids.map(id=>cell(g,id));
  restored.forEach((mesh,i)=>{
    assert.equal(mesh.level,2);
    assert.notEqual(mesh.tri,before[i].tri,'restoration rebuilds selected house geometry');
    assert.deepEqual(mesh.cols,before[i].cols,'yard/canopy colliders retain their authored positions');
  });
  assert.equal(g("p3cDone('farm')"),false,'decorative field does not unlock farming');
  assert.equal(g("REG.live.recovery.field.geometry.attributes.normal.array.every((n,i)=>i%3!==1||n>0)"),true);
  g("worldPreviewLevel(p3bState(),p3cState(),3);"+sceneState);
  assert.deepEqual(capture(g),[3,true,false,true]);
  assert.equal(g("p3cLvConds().length"),0);
  const swept=cell(g,154);
  assert.equal(swept.level,3);
  assert(swept.tri<beside.tri);
  assert.deepEqual(swept.cols,beside.cols);
  assert.equal(g(`(()=>{const c=[...E1.cells.values()].find(c=>c.poles.some(p=>p.lamp));
    if(E1.busy) e1Cancel();
    if(!c.o){e1Start(c);for(let i=0;i<5&&!c.o;i++) e1Step(5);}
    e1Update(c.cx,c.cz);
    return !!c.o?.lamps?.visible;})()`),true);
  assert.equal(g(`E4_WALK.every(([a,b])=>Array.from({length:21},(_,i)=>i/20).every(t=>{
    const x=lerp(a[0],b[0],t),z=lerp(a[1],b[1],t);
    return kamiReach(x,z)&&kamiCls(x,z)!==2&&szFree(x,z,0.32);
  }))`),true);
  g('P.x=P._px=6365;P.z=P._pz=776;prog.f10.tod=230;stats.time=1;p3cResVis()');
  const walkers=get(g,"Object.keys(P3CM).filter(id=>P3CM[id].walk&&P3CM[id].m.g.visible)");
  assert.equal(walkers.length,2);
  assert.equal(g(`(${JSON.stringify(walkers)}).every(id=>p3cResidents().includes(id)&&!p3cState().job[id])`),true);
  assert.equal(g("P3CM.hideout.m===P3E5_MODELS.hideout"),true);
  const old=g('P3CM.hideout.x');
  g('stats.time+=2;p3cUpdate(.16)');
  assert.notEqual(g('P3CM.hideout.x'),old);
  g("p3cSetJob('hideout','w:farm');p3cResVis()");
  assert.equal(g("!P3CM.hideout.walk&&p3cWhere('hideout').x>6380"),true);

  g(`window.salvage=REG.live.kw.nodes.find(n=>n.k==='scrap'&&n.cleaned&&n.key===19);
    P.x=salvage.x;P.z=salvage.z;kamiNodesUpdate(REG.live,stats.time);`);
  assert.equal(g("salvage.cleaned.visible&&!salvage.m.visible"),true);
  const iron=g('inv.iron||0');
  g('kamiSearch(salvage);kamiSearch(salvage)');
  assert(g('inv.iron')>=iron+1&&g('inv.iron')<=iron+2);
  assert.equal(g("!salvage.cleaned.visible&&readSave().kami.sc.includes(salvage.key)"),true);

  const assetsBefore=g('REG.live.recovery.field.uuid');
  await transition(p,"p3aEnter(P3A.doors.find(d=>d.id==='hq'))");
  g(sceneState);
  assert.deepEqual(capture(g),[3,false,false,false]);
  await transition(p,'p3aExit()'); g(sceneState);
  assert.deepEqual(capture(g),[3,true,false,true]);
  assert.equal(g('REG.live.recovery.field.uuid'),assetsBefore);
  await transition(p,"regionTravel('komyoji',null,{force:true})");
  assert.equal(g('REG.cur'),'komyoji');
  await transition(p,"regionTravel('kamishihi',null,{force:true})");
  g(sceneState);
  assert.deepEqual(capture(g),[3,true,false,true]);
  assert.notEqual(g('REG.live.recovery.field.uuid'),assetsBefore);
  assert.equal(g("REG.live.kw.nodes.filter(n=>n.k==='scrap'&&n.key===19).length"),1);
  assert.equal(g("prog.kami.sc.includes(19)"),true);
  g('saveGame()');
  const reload=open('check'); await start(reload,null,'btnContinue'); reload.game(sceneState);
  assert.deepEqual(capture(reload.game),[3,true,false,true]);
  assert.equal(reload.game("!Object.hasOwn(readSave().p3c,'recovery')&&readSave().v===1"),true);
  console.log('PASS Lv.0〜3、限定区画・衝突・昼夜・清掃・住民・室内外・地域移動・ロード', {fieldTriangles:countBefore,roofCellTriangles:restored.map(s=>s.tri)});
}
async function life(){
  const p=open('check'),g=p.game;
  await start(p,'farm');
  assert.equal(g("p3cDone('farm')&&p3cDone('haul')&&p3cResidents().length===3"),true);
  const gathered=get(g,`(()=>{
    let s=p3cState();const out=[];
    for(const lv of [2,3]){
      s.lv=lv;s.acc={farm:0,haul:{}};s.out.veg=0;s.got={};prog.f10.tod=230;
      p3cWorkTick(P3B.hour*10);
      out.push([s.got.wood,s.out.veg]);
      prog.f10.tod=P3C.work[1];p3cWorkTick(P3B.hour*10);
      out.push([s.got.wood,s.out.veg]);
    }return out;
  })()`);
  assert.deepEqual(gathered,[[6,3],[6,3],[9,3],[9,3]]);
  await start(p,'fishing');
  assert.equal(g("p3dRod()==='basic'&&!!p3dShore()&&inv.kawamushi===3"),true);
  g("p3dStart();p3dPress();P3D.fish.g=0.2;p3dCast()");
  assert.equal(g("P3D.fish.st==='fly'&&P3D.fish.bait===1&&inv.kawamushi===2"),true);
  g("P3D.fish.fishPick=FISH_BY.fAyu;p3dLanded();p3dMeet()");
  assert.equal(g("p3dState().book.fAyu.n===1&&p3cState().soichi.found===1&&!p3cReq('soichi')"),true);
  g('saveGame()');
  const reload=open('check'); await start(reload,null,'btnContinue');
  const h=reload.game;
  h('p3dSoichiTalk()'); dialog(reload);
  assert.equal(h("p3cReq('soichi').a&&p3cResidents().length===2"),true);
  h(`p3cReq('soichi').s.fill(1);p3dSoichiTalk()`); dialog(reload);
  assert.equal(h("p3cState().soichi.coop===1&&p3cState().soichi.resident===0"),true);
  h("p3dSoichiTalk()");
  assert(!reload.el('defenseChoice').textContent.includes('本部の空き部屋'));
  [...reload.el('defenseChoice').querySelectorAll('button')].find(b=>b.textContent==='戻る').onclick();
  h("p3cState().lv=2;p3cApplyAdmissions();p3dSoichiTalk()");
  assert.match(reload.el('defenseChoice').textContent,/空き部屋/);
  const choices=[...reload.el('defenseChoice').querySelectorAll('button')];
  choices.find(b=>b.textContent.includes('空き部屋')).onclick();
  dialog(reload);
  assert.equal(h("p3cState().soichi.resident===1&&p3cResidents().length===4"),true);
  assert.equal(h("p3cResidents().includes('refuge-back')&&new Set(p3cResidents()).size===4"),true);
  assert.deepEqual(get(h,`(()=>{const r=p3dState().rod; r.pro=1;const pro=p3dRod();r.guard=1;return [pro,p3dRod()];})()`),['pro','guard']);
  assert.deepEqual(get(h,"[FISH.length,ARAGAKO.id,AQUA.length,Object.keys(FISH_DISH).length,new Set(KAMI.D.streams.map(s=>s.n).filter(Boolean)).size,KAMI.D.streams.filter(s=>!s.n).length]"),[11,'ara',7,10,6,20]);
  assert.equal(h("!p3cLvReady()"),true);
  h("for(const id of ['farm','garage','haul']) p3cState().fac[id]=worldPreviewCompleted(id);p3cState().req.lift=worldPreviewReport('lift')");
  assert.equal(h("p3cLvReady()"),true);
  h('p3cLevelUp()');dialog(reload);
  assert.equal(h("e4Level()===3&&readSave().p3c.lv===3"),true);
  await start(p,'cooking');
  assert.equal(g("!!prog.kama.built"),true);
  const dishes=get(g,'Object.keys(FISH_DISH)');
  const foodAssets=path.resolve(__dirname,'../assets/food');
  for(const dish of dishes){
    assert.equal(g(`p3dDishCook(${q(dish)})`),dish);
    g('kamaUpdate(FAC.kama.cook.time);kamaTake()');
    assert.equal(g(`inv[${q(dish)}]`),1,dish);
    assert.equal(g(`KAMA_DISH[${q(dish)}].heal===FISH_DISH[${q(dish)}].heal`),true,dish);
    assert.equal(g(`FOOD_ART.includes(${q(dish)})`),true,dish);
    assert(fs.existsSync(path.join(foodAssets,dish+'.webp')),dish);
  }
  assert.equal(fs.readdirSync(foodAssets).filter(name=>name.endsWith('.webp')).length,19);
  console.log('PASS 農園・勤務時間・1.5倍、釣り・餌・図鑑・宗一の中断と入居、料理');
}
async function vehicleAndWorks(){
  const p=open('check'),g=p.game;
  await start(p,'truck');
  g("truckFind()");dialog(p);
  assert.equal(g("trk().found&&!trk().repaired&&stfStage()==='truck'"),true);
  g("trk().parts=truckSpots().parts.map(x=>x.id);truckRepair()");
  assert.equal(g('trk().repaired'),true);
  const repaired=get(g,'Object.keys(TRUCK_CFG.mats).map(id=>inv[id])');
  assert(repaired.every(n=>n===0));
  g(`Object.assign(trk(),{x:F4.yard.x-6,z:F4.yard.z,region:'komyoji',fueled:true});
    truckLoadPos(); bedLogPush(trk(),'m',3); trk().bed.mats.iron=4; haulStart();`);
  dialog(p);
  assert.equal(g('HAUL.on'),true);
  g('HAUL.t=.01;haulUpdate(.02);saveGame()');
  assert.equal(g("HAUL.st==='toYard'&&HAUL.load.log==='m'&&trk().bed.logs.length===1"),true);
  assert.equal(g("readSave().logAttr.bed.a[0]"),3);
  const reload=open('check');await start(reload,'truck','btnContinue');
  const h=reload.game;
  assert.equal(h("!HAUL.on&&trk().bed.logs[0]==='m'&&bedLogAttrs(trk())[0]===3&&trk().bed.mats.iron===4"),true);
  h('haulStart()');dialog(reload);
  h('HAUL.t=.01;haulUpdate(.02)');
  const before=get(h,'[inv.wood,prog.f4.delivered,prog.f4.yard,trk().bed.logs,bedLogAttrs(trk())]');
  h('window.storageWrite=Storage.prototype.setItem;Storage.prototype.setItem=()=>{throw Error("quota");};HAUL.t=.01;haulUpdate(.02)');
  assert.deepEqual(get(h,'[inv.wood,prog.f4.delivered,prog.f4.yard,trk().bed.logs,bedLogAttrs(trk())]'),before);
  assert.equal(h('HAUL.on'),false);
  h('Storage.prototype.setItem=storageWrite;storageOK=true;haulStart()');dialog(reload);
  h('HAUL.t=.01;haulUpdate(.02);HAUL.t=.01;haulUpdate(.02)');
  assert.equal(h('trk().bed.logs.length'),0);
  assert.equal(h('prog.f4.delivered'),before[1]+1);
  const iron=h('inv.iron||0');
  h('HAUL.t=.01;haulUpdate(.02);saveGame()');
  assert.equal(h('trk().bed.mats.iron'),4);
  h('HAUL.t=.01;haulUpdate(.02)');
  assert.equal(h('trk().bed.mats.iron||0'),0);
  assert.equal(h('inv.iron'),iron+4);
  h('haulStop(true)');
  console.log('PASS 源さんの荷台、運搬途中ロード・保存失敗・丸太属性・複製防止');
  await start(p,'cargo');
  const gas=g('trk().gas');
  g('truckRefuel(1)');assert.equal(g('trk().gas'),gas+25);
  const old=g('trk().bed.mats.wood+inv.wood');
  g('bedLoadMats();bedUnloadMats()');
  assert.equal(g('inv.wood+(trk().bed.mats.wood||0)'),old);
  const lv=g('trk().lv');
  g("const cost=TRUCK_SYS.lv[trk().lv+1].cost;for(const k in cost) inv[k]=(inv[k]||0)+cost[k];truckUpgrade()");
  assert.equal(g('trk().lv'),lv+1);
  assert.equal(g('TRUCK_SYS.lv.length'),6);

  await start(p,'works');
  assert.equal(g("p3cDone('works')&&p3cReqDone('spindle')"),true);
  const steel=g('inv.steel');
  g("openCraft('works');craft('wk_steel')");
  assert.equal(g('inv.steel'),steel+1);
  g("craft('wf_nata2');craft('af_forest_chest');craft('vu_tank')");
  assert.equal(g("p3cForgeW('nata2')===1&&p3cForgeA('forest_chest')&&p3cState().vup.tank===1"),true);
  assert.equal(g("Math.abs(weaponDmg('light','nata2',12)-WEAPONS.nata2.light*1.15)<1e-6"),true);
  assert.equal(g("equipNumbers({...equipLive(),weapon:'nata2'}).find(r=>r[0]==='通常攻撃')[1]===weaponDmg('light','nata2',armDur('nata2'))"),true);
  g("craft('af_forest_chest');craft('vu_tank');saveGame()");
  assert.equal(g("readSave().p3c.forge.a.forest_chest===1&&readSave().p3c.vup.tank===1"),true);
  console.log('PASS 発見・修理・給油・積み下ろし・段階5、総合加工と装備UI');
}
async function previewStarts(){
  const a=open('normal'), b=open('check');
  await start(a);
  assert.equal(a.game('e4Level()'),2);
  assert.equal(a.game("p3e5SafeCount()===3&&!p3cDone('works')"),true);
  for(const [stage,level] of [['lv1',1],['lv2',2],['lv3',3],['legacy',2]]){
    await start(b,stage);
    assert.equal(b.game('e4Level()'),level,stage);
  }
  assert.equal(b.game("!p3cState().admissions&&p3cResidents().join(',')==='sumie,rio'&&readSave().v===1"),true);
  assert(saved.has('eiheiji_p3world_save')&&saved.has('eiheiji_p3worldcheck_save'));
  for(const k of keys) assert.equal(saved.get(k),'keep',k);
  assert(!normal.includes('worldPreviewCheckStart')&&!fs.readFileSync(require.resolve('../index.html'),'utf8').includes('worldPreviewCheckStart'));
  console.log('PASS 11の独立起動状態、通常版、旧セーブ、保存分離');
}
async function main(){
  const groups={landscapes,life,vehicleAndWorks,previewStarts};
  for(const [name,test] of Object.entries(groups)) if(!process.argv[2]||process.argv[2]===name) await test();
}
main().catch(error=>{console.error(error);process.exitCode=1;});
