// Run the generated HTML with LinkeDOM and Three.js scene math, without a GPU.
const assert=require('node:assert/strict');
const fs=require('node:fs');
process.env.SHOP_STARTUP_BASE='1';
const {openPage,go,html}=require('./p3e3-shop-startup.cjs');

const normal=html('normal'), check=html('check');
const key='eiheiji_p3base_save', checkKey='eiheiji_p3basecheck_save';
const protectedKeys=['eiheiji_vs_beasts_v010','REWILDED_EIHEIJI_SETTINGS','eiheiji_bagFx',
  'eiheiji_p3e5survivors_save','eiheiji_p3e5survivorscheck_save','eiheiji_p3e3ui6_save','eiheiji_p3e4hallcheck_save'];
const saved=new Map(protectedKeys.map(id=>[id,'keep']));
const start=(page,id='btnNew',stage)=>go(page,id,stage,{startupFrames:56});
const open=(kind,data=saved)=>openPage(kind,kind==='check'?check:normal,data,{transitions:true});
const json=(g,expr)=>JSON.parse(g('JSON.stringify('+expr+')'));
const trio=['hideout','refuge-door','refuge-back'];

async function runAsync(page,call){
  let done=false;
  const result=Promise.resolve(page.game(call)).finally(()=>{done=true;});
  for(let i=0;i<60&&!done;i++){await Promise.resolve();page.step();}
  assert(done,'transition finished: '+call);
  return result;
}
function dialog(page){
  const lines=[];
  for(let i=0;i<22&&page.game("S.mode==='dialog'");i++){
    lines.push(page.el('dlgText').textContent);
    for(let j=0;j<15;j++) page.step();
    page.game('advanceDialog()');
  }
  assert.equal(page.game('S.mode'),'playing');
  return lines;
}
function rejectWrite(g){ g('window.savedStorageWrite=Storage.prototype.setItem; Storage.prototype.setItem=()=>{throw Error("quota");}'); }
function restoreWrites(g){ g('Storage.prototype.setItem=savedStorageWrite; storageOK=true;'); }

async function headquarters(){
  const page=open('normal'), g=page.game;
  await start(page);
  assert.equal(g('p3e5SafeCount()'),3);
  assert.equal(g('p3cOn()||P3A.inside'),false);
  assert.equal(g("P3A.HQ.i===1&&P3A.HQ.osm==='way/447692360'"),true);
  const [goal,target]=json(g,'objective()');
  assert.match(goal,/山王駅の東/);
  const door=json(g,"P3A.doors.find(d=>d.id==='hq')");
  assert.deepEqual(target,{x:door.x,z:door.z});
  assert.equal(g("szWalkable(P.x,P.z)&&szFree(P.x,P.z,P.r)&&dist(P.x,P.z,"+door.x+","+door.z+")<2.6"),true);
  assert.equal(g(`(()=>{const names=[];
      const c=new Proxy({},{get:(o,k)=>o[k]??(()=>{})});
      p3eOldMapDraw(REG.live,c,x=>x,z=>z,1,n=>names.push(n));
      return names.filter(n=>n==='拠点本部').length;})()`),1);
  assert.equal(g("p3bOpen()&&p3bState().hq.beasts"),1);
  await runAsync(page,`(()=>{const actions=[];p3bOutside(actions);return actions.find(x=>x.label===P3IN.hq.label()).act();})()`);
  assert.equal(g("P3A.inId==='hq'&&P3A.inside&&p3bSzInside()"),true);
  assert.equal(g("szWalkable(P.x,P.z)&&szFree(P.x,P.z,P.r)"),true);
  g("p3bSurvey(0);p3bSurvey(1);");
  await runAsync(page,'p3bFloor(true)');
  assert.equal(g('P.x>P3A_IN.x+44&&p3bSzInside()'),true);
  g('p3bSurvey(2)');
  assert(dialog(page).some(line=>line.length>10),'original founding conversation');
  assert.equal(g('p3cOn()&&p3bState().hq.sv.every(Boolean)'),true);
  assert.match(g('objective()[0]'),/倉庫.*0\/3/);
  await runAsync(page,'p3bFloor(false)');
  g("p3bFind('shelfKit');p3bFind('toolSet');p3bFind('gen')");
  const repairCosts=json(g,"['storage','workshop'].flatMap(id=>P3B.rep[id].spots.map(s=>s.cost))");
  for(const cost of repairCosts) g(`for(const [k,n] of Object.entries(${JSON.stringify(cost)})) inv[k]=(inv[k]||0)+n`);
  const before=json(g,'inv');
  rejectWrite(g);
  await runAsync(page,"p3bRepair('storage',0)");
  assert.deepEqual(json(g,'inv'),before);
  assert.equal(g('p3bState().rep.storage[0]'),0);
  restoreWrites(g);
  for(const id of ['storage','workshop']) for(let i=0;i<3;i++){
    await runAsync(page,`p3bRepair('${id}',${i})`);
  }
  assert.equal(g("p3bDone('storage')&&p3bDone('workshop')"),true);
  assert.match(g('objective()[0]'),/協力者/);

  await runAsync(page,'p3aExit()');
  assert.equal(g("!P3A.inside&&szHere()&&!cam.override"),true);
  assert.equal(g('szWalkable(P.x,P.z)'),true);
  g("p3cState().sumie.met=1; for(let i=0;i<P3C.hits;i++) p3cSumieHit()");
  assert(dialog(page).some(line=>line.includes('山下澄江')));
  assert.equal(g("p3cState().sumie.done===1&&p3cBuilders().includes('sumie')&&!p3cResidents().includes('sumie')"),true);
  assert.match(g('objective()[0]'),/共同住居/);

  const beforeRead=JSON.stringify(json(g,'[inv,p3cState(),p3e5State()]'));
  assert.equal(g("journalRecords().filter(r=>r.id==='base:established').length"),1);
  assert.equal(g("journalRecords().filter(r=>r.id.startsWith('survivor:')&&r.text.startsWith('救出済み')).length"),3);
  assert.equal(JSON.stringify(json(g,'[inv,p3cState(),p3e5State()]')),beforeRead);
  assert.equal(g('readSave().v'),1);
  const reboot=open('normal');
  await start(reboot,'btnContinue');
  assert.equal(reboot.game("p3cOn()&&p3cLevel()===1&&p3e5SafeCount()===3&&p3cState().sumie.done===1"),true);
  assert.equal(reboot.game("p3bDone('storage')&&p3bDone('workshop')"),true);
  console.log('PASS P3-B HQ map/entrance, Suzuki, three surveys, founding, repairs, named rescue, and continue');
}
async function housingAndQuests(){
  const page=open('check'), g=page.game;
  await start(page,'btnNew','materials');
  assert.deepEqual(json(g,'p3cWaiting()'),[...trio,'sumie','rio']);
  assert.deepEqual(json(g,'p3cResidents()'),[]);
  assert.equal(g("p3cSetJob('refuge-back','b:housing')"),false);
  assert.equal(g("p3cSetJob('sumie','w:haul')"),false);
  g("p3cOpenMgmt(); $('mgmtTab_res').onclick()");
  assert.equal(g('S.mode'),'menu');
  assert.match(page.el('mgmtCard_r_refuge-back').textContent,/救出済み・入居待ち/);
  assert.equal(page.el('mgmt_r_refuge-back'),null);
  assert.match(page.el('mgmtSub').textContent,/入居 0\/2.*救出 3\/3/);
  g("closeOverlay(); $('mgmtOv').hidden=true");

  g(`const bed=trk().bed.mats;
    const dr=P3A.doors.find(d=>d.id==='hq');
    trk().repaired=true; trk().region='kamishihi';
    TRUCK.x=dr.x+600; TRUCK.z=dr.z;
    bed.wood=20; inv.wood=2; prog.stash.kami.wood=3;`);
  assert.equal(g("p3cDeliver('garage')"),false);
  assert.equal(g("p3cDeliver('housing')"),true);
  assert.deepEqual(json(g,"[inv.wood,prog.stash.kami.wood??0,trk().bed.mats.wood,p3cFac().housing.dl.wood]"),[0,0,20,5]);
  g(`TRUCK.x=P3A.doors.find(d=>d.id==='hq').x+10; inv.wood=2; prog.stash.kami.wood=3;`);
  const materialState='[inv,prog.stash.kami,trk().bed.mats,p3cFac().housing,prog.bag.order]';
  const before=json(g,materialState);
  rejectWrite(g);
  assert.equal(g("p3cDeliver('housing')"),false);
  assert.deepEqual(json(g,materialState),before);
  restoreWrites(g);
  assert.equal(g("p3cDeliver('housing')"),true);
  assert.deepEqual(json(g,"[inv.wood,prog.stash.kami.wood??0,trk().bed.mats.wood,p3cFac().housing.dl.wood]"),[0,0,6,24]);
  assert.equal(g("p3cDeliver('housing')"),false);
  assert.equal(g("p3cSetJob('sumie','b:housing')"),true);
  g('prog.f10.tod=P3C.work[0]-1; p3cWorkTick(P3B.hour)');
  assert.equal(g('p3cFac().housing.h'),0);
  g("prog.f10.tod=P3C.work[0]; REG.cur='komyoji'; f10Clock(P3B.hour);REG.cur='kamishihi';saveGame()");
  assert.equal(g('p3cFac().housing.h'),1);

  const loaded=open('check');
  await start(loaded,'btnContinue');
  const h=loaded.game;
  assert(Math.abs(h('p3cFac().housing.h')-1)<0.05,'no simulated offline time');
  assert.equal(h("p3cState().job.sumie"),'b:housing');
  h("prog.f10.tod=P3C.work[0];p3cWorkTick(P3B.hour*3)");
  assert.equal(h("p3cFac().housing.done&&p3cState().job.sumie===''"),true);
  assert.deepEqual(json(h,'p3cResidents()'),trio.slice(0,2));
  assert.equal(h("p3e5Person('refuge-back')"),3);
  assert.deepEqual(json(h,"p3e5Marks('refuge').filter(m=>m.person).map(m=>m.person.id)"),['refuge-back']);
  assert.equal(h("p3e5Marks('hideout').filter(m=>m.person).length"),0);
  assert.equal(h('readSave().p3c.admissions.hideout'),1);
  await runAsync(loaded,"p3aEnter(P3A.doors.find(d=>d.id==='hq'))");
  assert.equal(h("P3CM.hideout.m===P3E5_MODELS.hideout&&P3CM.hideout.m.g.visible"),true);
  assert.equal(h("P3CM['refuge-door'].m===P3E5_MODELS['refuge-door']&&P3CM['refuge-door'].m.g.visible"),true);
  assert.equal(h("p3cCanAdmitNamed('sumie')"),false);
  h("prog.f10.tod=P3C.work[1]");
  assert.equal(h("p3cWhere('sumie').x<P3A_IN.x+36&&p3cWhere('hideout').x>P3A_IN.x+44"),true);
  h("prog.f10.tod=P3C.work[0]");
  assert.equal(h("p3cSetJob('hideout','b:defense')"),true);
  h("for(const [k,n] of Object.entries(P3C_FAC.defense.cost)) inv[k]=(inv[k]||0)+n");
  assert.equal(h("p3cDeliver('defense')"),true);
  h("p3cWorkTick(P3B.hour*3)");
  assert.equal(h("p3cFac().defense.done&&p3cReqState(P3C_REQ_BY.trace)==='open'"),true);
  await runAsync(loaded,'p3aExit()');

  h("p3cReqAccept('trace')");
  dialog(loaded);
  for(const i of [2,0,1]){
    h(`p3cReqDo('trace',${i})`);
    assert.equal(h(`p3cReq('trace').s[${i}]`),1);
  }
  h("inv.wood=4;inv.rope=2");
  rejectWrite(h);
  h("p3cReqDo('trace',3)");
  assert.equal(h("p3cReq('trace').s[3]||inv.wood!==4||inv.rope!==2"),false);
  restoreWrites(h);
  h("p3cReqDo('trace',3)");
  assert.equal(h("p3cReq('trace').s[3]"),1);
  const beforeReward=json(h,'[inv.hide,inv.iron]');
  rejectWrite(h);
  h("p3cReqReport('trace')");
  assert.equal(h("p3cReqDone('trace')"),false);
  assert.deepEqual(json(h,'[inv.hide,inv.iron]'),beforeReward);
  restoreWrites(h);
  h("p3cReqReport('trace')");
  dialog(loaded);
  const after=json(h,'[inv.hide||0,inv.iron||0]');
  assert.deepEqual(after,[(beforeReward[0]||0)+3,(beforeReward[1]||0)+2]);
  h("p3cReqReport('trace')");
  assert.deepEqual(json(h,'[inv.hide||0,inv.iron||0]'),after);
  assert.equal(h('p3cLvReady()'),true);
  assert.deepEqual(json(h,'P3C_REQ.filter(q=>q.key).map(q=>q.id)'),['trace','lift']);

  rejectWrite(h);
  h('p3cLevelUp()');
  assert.equal(h('p3cLevel()'),1);
  assert.deepEqual(json(h,'p3cResidents()'),trio.slice(0,2));
  restoreWrites(h);
  h('p3cLevelUp()');
  dialog(loaded);
  assert.equal(h('p3cLevel()'),2);
  assert.deepEqual(json(h,'p3cResidents()'),trio);
  assert.equal(h("p3cHqPlan().rooms.some(r=>r[0]==='home3')"),true);
  h("p3cState().soichi.coop=1;p3cState().soichi.found=1;p3cAdmitNamed('sumie');p3cAdmitNamed('rio')");
  assert.equal(h("p3cState().soichi.coop&&!p3cState().soichi.resident"),true);
  assert.deepEqual(json(h,'p3cResidents()'),['sumie',...trio]);
  assert.deepEqual(json(h,'p3cWaiting()'),['rio']);
  assert.equal(h("p3cResidents().length===P3C.cap[2]&&p3e5SafeCount()===3"),true);
  h(`(()=>{
    const site=p3cDeliverySite('garage');
    P.x=site.x;P.z=site.z;
    for(const key of Object.keys(P3C_FAC.garage.cost)){
      inv[key]=0; delete prog.stash.kami[key]; delete trk().bed.mats[key];
    }
    trk().bed.mats.wood=4;TRUCK.x=site.x+60;TRUCK.z=site.z;
  })()`);
  assert.equal(h("p3cDeliver('garage',true)"),false);
  h("TRUCK.x=P.x;TRUCK.z=P.z");
  assert.equal(h(`(()=>{
    const actions=[];p3cFac2Outside(actions);
    return actions.find(a=>a.label.includes('車両整備場へ納入')).act();
  })()`),true);
  assert.equal(h("p3cFac().garage.dl.wood"),4);

  // Interruptions left by an existing save resume the original dialogue.
  const interrupted=json(h,`(()=>{
    const established=p3cFresh();
    established.rio={shelf:1};
    prog.p3c=p3cLoad(established);
    const before=p3cFactoryMarks().some(m=>m.rioTalk);
    established.rio={fixed:1};
    established.req.soichi={r:1};
    prog.p3c=p3cLoad(established);
    const after=p3cFactoryMarks().some(m=>m.rioJoin);
    return [before,after,prog.p3c.soichi.coop,prog.p3c.soichi.joinDone];
  })()`);
  assert.deepEqual(interrupted,[true,true,1,1]);
  h("p3cFactoryInteract(p3cFactoryMarks().find(m=>m.rioJoin))");
  dialog(loaded);
  assert.equal(h("p3cState().rio.done"),1);
  console.log('PASS housing wait and admissions, material priority/rollback, Komyoji construction, mandatory quest and Lv.2 transition');
}
async function reviewCases(){
  const expected={
    before:"!p3cOn()&&p3e5SafeCount()===3",
    established:"p3cOn()&&!p3bDone('storage')&&p3e5SafeCount()===3",
    rescued:"!p3cOn()&&p3cWaiting().length===3",
    materials:"p3cOn()&&!p3cDone('housing')&&!p3cResidents().length",
    pair:"p3cResidents().length===2&&!p3cRescueResident('refuge-back')",
    building:"p3cFac().housing.h>=1.5&&p3cWorkers('housing')[0]==='sumie'",
    quest:"p3cReq('trace').a&&!p3cReqDone('trace')",
    near2:"p3cLevel()===1&&p3cReq('trace').s.filter(Boolean).length===3",
    expanded:"p3cLevel()===2&&p3cResidents().length===3",
    haul:"p3cLevel()===2&&p3cDone('haul')&&p3cState().job['refuge-back']==='w:haul'",
    legacy:"!p3cState().admissions&&p3cResidents().join(',')==='sumie,rio'&&p3e5SafeCount()===0",
    'hall-event':"P3A.inId==='hall'&&!p3eHallDone('damage')"
  };
  const page=open('check'), g=page.game;
  for(const [stage,test] of Object.entries(expected)){
    await start(page,'btnNew',stage);
    assert.equal(g(test),true,stage);
    assert.equal(g('readSave().v'),1,stage);
  }
  await start(page,'btnNew','haul');
  const stock=g('prog.stash.kami.wood||0');
  g('prog.f10.tod=P3C.work[1];p3cWorkTick(P3B.hour*2)');
  assert.equal(g('prog.stash.kami.wood||0'),stock);
  g('prog.f10.tod=P3C.work[1]-1;p3cWorkTick(P3B.hour*2);saveGame()');
  assert.equal(g('prog.stash.kami.wood||0'),stock+1);
  assert.equal(g('p3cState().got.wood'),1);
  const reopened=open('check');
  await start(reopened,'btnContinue');
  assert.equal(reopened.game('p3cState().got.wood'),1);
  const orig=json(reopened.game,"[P3C_FAC.storage.hours,P3C_FAC.workshop.hours,...P3C_BUILD.map(id=>P3C_FAC[id].hours),P3C_WORK.lv3]");
  assert.deepEqual(orig,[2,3,4,3,2,4,3,8,1.5]);
  const preserved=json(reopened.game,`(()=>{
    const q=p3cFresh();
    q.lv=3;q.sumie.done=1;q.rio.done=1;q.ev.res=1;q.soichi={found:1,coop:1,joinDone:1,resident:1};
    q.fac.works={done:1,dl:{spindle:1},h:8};q.job.soichi='w:haul';q.forge.w.nata2=1;
    const result=p3cLoad(q);
    return [result.lv,result.sumie.done,result.rio.done,result.ev.res,result.soichi.resident,result.fac.works.done,result.job.soichi,result.forge.w.nata2];
  })()`);
  assert.deepEqual(preserved,[3,1,1,1,1,1,'w:haul',1]);
  const aquatic=json(reopened.game,`(()=>{
    P3D.fish={st:'reel',rod:'basic',g:0,t:0,fishPick:FISH_BY.fAyu,x:P.x,z:P.z,y:0,place:'九頭竜川',area:'se'};
    p3dLanded(); P3D.fish=null;
    inv.wood=4;
    const meal=p3dDishCook('ayuShio');
    const specimen=p3dAquaIcon('aKawagera');
    return [p3dState().book.fAyu.n,meal,prog.kama.q.includes('ayuShio'),!!specimen];
  })()`);
  assert.deepEqual(aquatic,[1,'ayuShio',true,true]);
  assert.equal(reopened.game('hbDefs().length'),10);
  assert(saved.has(key)&&saved.has(checkKey)&&key!==checkKey);
  for(const id of protectedKeys) assert.equal(saved.get(id),'keep',id);
  const source=fs.readFileSync(require.resolve('../index.html'),'utf8');
  assert.match(source,/const SAVE_KEY='eiheiji_vs_beasts_v010'/);
  assert(!source.includes('baseRecoveryCheckStart')&&!normal.includes('baseRecoveryCheckStart'));
  console.log('PASS 12 selectable scenarios, duty hours/hauling, Lv.3 legacy equipment, settings and save namespaces');
}
async function main(){
  await headquarters();
  await housingAndQuests();
  await reviewCases();
}
main().catch(error=>{console.error(error);process.exitCode=1;});
