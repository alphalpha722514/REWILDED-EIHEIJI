// Generated pages, LinkeDOM, and Three.js scene math. The browser renderer and audio are mocked.
const assert=require('node:assert/strict');
const fs=require('node:fs');
process.env.SHOP_STARTUP_SURVIVORS='1';
const {openPage,go,html}=require('./p3e3-shop-startup.cjs');

const hallGoal='集会所で上志比の異変に関する手掛かりを探す';
const firstGoal='住民の避難先を特定する';
const homeSafety='民家の周囲の安全を確認する';
const normalKey='eiheiji_p3e5survivors_save', checkKey='eiheiji_p3e5survivorscheck_save';
const protectedKeys=['eiheiji_vs_beasts_v010','REWILDED_EIHEIJI_SETTINGS','eiheiji_bagFx',
  'eiheiji_p3e4hall_save','eiheiji_p3e4hallcheck_save','eiheiji_p3e3ui6_save','eiheiji_p3e3ui6check_save'];
const saves=new Map(protectedKeys.map(key=>[key,'protected']));
const start=(page,id,condition)=>go(page,id,condition,{startupFrames:32});
const options={transitions:true};

function controller(page){
  const {game:g,el}=page;
  const json=expr=>JSON.parse(g('JSON.stringify('+expr+')'));
  const tick=(n,ms=16)=>{ for(let i=0;i<n;i++) page.step(ms); };
  const hud=expected=>{page.step();assert.equal(el('objText').textContent,expected);};
  function use(label){
    tick(17);
    assert.equal(g('curInter?.label'),label);
    g('interact()');
  }
  function dialog(){
    const lines=[];
    for(let i=0;i<12&&g("S.mode==='dialog'");i++){
      lines.push([el('dlgName').textContent,el('dlgText').textContent]);
      tick(12); g('advanceDialog()');
    }
    assert.equal(g('S.mode'),'playing');
    return lines;
  }
  async function settle(){
    for(let i=0;i<18;i++){await Promise.resolve(); page.step();}
    assert.equal(g('P3A.busy'),false);
  }
  function place(expr){
    g(`(()=>{const at=${expr}; if(!at) throw Error('配置先がありません');
      P.x=P._px=at.x; P.z=P._pz=at.z; P.lvx48=P.lvz48=0;
      setCam(P.facing);
    })()`);
  }
  function mapLabels(){
    return json(`(()=>{
      const labels=[], c=new Proxy({},{get:(o,key)=>o[key]??(()=>{})});
      p3eOldMapDraw(REG.live,c,x=>x,z=>z,1,(name)=>labels.push(name));
      return labels;
    })()`);
  }
  async function enter(id){
    place('shopPreviewEntrance(p3e5Door('+JSON.stringify(id)+'))');
    use(id==='hideout'?'集落外れの民家に入る':'農業倉庫に入る');
    await settle();
    assert.equal(g('P3A.inside&&P3A.inId'),id);
    assert.equal(g('szWalkable(P.x,P.z)&&szFree(P.x,P.z,P.r)'),true);
  }
  async function exit(){
    const id=g('P3A.inId');
    place('({x:P3A.interior.marks[0].x,z:P3A.interior.marks[0].z-0.55})');
    use(id==='hideout'?'集落外れの民家から出る':'農業倉庫から出る');
    await settle();
    assert.equal(g('P3A.inside'),false);
  }
  function person(id,label){
    place(`(()=>{
      const mark=P3A.interior.marks.find(m=>m.person?.id===${JSON.stringify(id)});
      for(const [dx,dz] of [[0,0.96],[-0.88,0],[0.88,0],[0,-0.9]]){
        const x=mark.x+dx,z=mark.z+dz;
        if(szWalkable(x,z)&&szFree(x,z,P.r)) return {x,z};
      }
      return null;
    })()`);
    use(label);
  }
  function until(expr,{n=140,ms=125}={}){
    for(let i=0;i<n;i++){ if(g(expr)) return; tick(1,ms); }
    assert.fail('指定した状態に到達しなかった '+expr);
  }
  return {g,el,json,tick,hud,use,dialog,settle,place,mapLabels,enter,exit,person,until};
}
async function main(){
  const normal=html('normal'), check=html('check');
  assert(!normal.includes('function survivorsPreviewCheckStart'));
  assert(!fs.readFileSync('index.html','utf8').includes('survivorsPreviewStart'));
  const page=openPage('normal',normal,saves,options), n=controller(page);
  await start(page,'btnNew');
  assert.equal(n.g('SAVE_KEY'),normalKey);
  n.hud(firstGoal);
  assert(n.g("p3e5Ready()&&p3e5Journal().length===0&&objective()[1]===P3E5_TRAIL[0]"));
  assert(!n.mapLabels().includes('集落外れの民家'));
  assert(!n.mapLabels().includes('農業倉庫'));
  assert.deepEqual(n.json("Object.keys(P3E5_SHELTERS).map(id=>p3e5Door(id).idx)"),[255,49]);
  // Live collision grid: all clue positions and both doors connect within the existing landscape.
  const routes=n.json(`(()=>{
    const spots=[...P3E5_TRAIL,P3E5_HOME_CHECK,...Object.keys(P3E5_SHELTERS).map(id=>shopPreviewEntrance(p3e5Door(id)))];
    const step=1.5, ix0=Math.round(P.x/step), iz0=Math.round(P.z/step);
    const queue=[...[0,1,-1].flatMap(dx=>[0,1,-1].map(dz=>[ix0+dx,iz0+dz]))];
    const cells=new Set(), tried=new Set();
    for(let i=0;i<queue.length;i++){
      const [ix,iz]=queue[i], k=ix+','+iz, x=ix*step,z=iz*step;
      if(tried.has(k)||x<6000||x>6420||z<700||z>1040) continue;
      tried.add(k);
      if(!szWalkable(x,z)||!szFree(x,z,P.r)) continue;
      cells.add(k);
      queue.push([ix+1,iz],[ix-1,iz],[ix,iz+1],[ix,iz-1]);
    }
    return {cells:cells.size, unreachable:spots.filter(p=>!p||!szWalkable(p.x,p.z)||!szFree(p.x,p.z,P.r)||
      ![-1,0,1].some(dx=>[-1,0,1].some(dz=>cells.has((Math.round(p.x/step)+dx)+','+(Math.round(p.z/step)+dz)))))};
  })()`);
  assert.deepEqual(routes.unreachable,[],'既存地形に地続きの歩行経路がある '+JSON.stringify(routes));
  n.place("shopPreviewEntrance(p3e5Door('refuge'))");
  n.tick(18);
  assert.notEqual(n.g('curInter?.label'),'農業倉庫に入る');
  assert.equal(n.g('REG.live.survivorGroup'),undefined);

  const clues=n.json('P3E5_TRAIL.map(({id,title,goal})=>({id,title,goal}))');
  for(const [i,clue] of clues.entries()){
    n.hud(clue.goal);
    assert.equal(n.g('objective()[1]===P3E5_TRAIL['+i+']'),true);
    n.place('P3E5_TRAIL['+i+']');
    n.use(clue.title+'を確認する');
    assert(n.dialog()[0][1].length>15);
    assert.equal(n.g("p3e5Journal().some(record=>record.id==='survivor:"+clue.id+"')"),true);
  }
  assert(n.mapLabels().includes('集落外れの民家'));
  assert(!n.mapLabels().includes('農業倉庫'));
  n.hud('集落外れの民家を訪ねる');
  await n.enter('hideout');
  assert.equal(n.g("szHere()&&!P3E5_MODELS.hideout?.g.visible"),true);
  n.g("BAG_FX.timing='standard'");
  n.person('hideout','物音のした方を確かめる');
  const at=n.g('performance.now()');
  const view=n.json('[camera.position.toArray(),camera.quaternion.toArray(),camera.fov,prog.f10.tod,P.x,P.z]');
  assert(n.g("S.mode==='survivorCut'&&p3e5Cut.view!==camera&&p3e5Person('hideout')===0"));
  n.until('p3e5Cut?.reveal>0.6');
  assert(n.g('P3E5_MODELS.hideout.g.visible'));
  n.until('!!p3e5Cut?.calm');
  assert.deepEqual(n.json('[camera.position.toArray(),camera.quaternion.toArray(),camera.fov,prog.f10.tod,P.x,P.z]'),view);
  n.until("S.mode==='dialog'");
  const seconds=(n.g('performance.now()')-at)/1000;
  assert(seconds>=15&&seconds<=25);
  assert.deepEqual(n.json('[camera.position.toArray(),camera.quaternion.toArray(),camera.fov,prog.f10.tod,P.x,P.z]'),view);
  const conversation=n.dialog();
  assert(conversation.some(([speaker])=>speaker==='スズキ'));
  assert(conversation.some(([,text])=>text.includes('物資の残っている倉庫')));
  assert(n.g("p3e5Person('hideout')===1&&p3e5SafeCount()===0"));
  assert(n.mapLabels().includes('農業倉庫'));
  assert(n.g("journalRecords().some(r=>r.id==='survivor:testimony')&&journalRecords().some(r=>r.id==='hall:damage')"));
  n.person('hideout','民家の住民に話しかける'); n.dialog();
  assert.equal(n.g('p3e5SafeCount()'),0);
  await n.exit();
  n.hud(homeSafety);

  // An unrelated nearby animal blocks only the safety check, never entry or the warehouse counters.
  n.place('P3E5_HOME_CHECK');
  n.g("window.nearThreat=spawnEnemy('monkey',P.x+4,P.z,'field'); nearThreat.stfHold=true");
  n.use(homeSafety);
  assert.equal(n.g("p3e5Person('hideout')"),1);
  n.g('removeEnemy(window.nearThreat)');
  n.use(homeSafety);
  assert.equal(n.g("p3e5Person('hideout')"),2);
  await n.enter('hideout');
  n.person('hideout','民家の住民に話しかける'); n.dialog();
  assert.equal(n.g("p3e5Person('hideout')"),3);
  assert.equal(n.g("typeof P3E5_MODELS.hideout.safetyMove"),'number');
  n.tick(45);
  assert(n.g('Math.abs(P3E5_MODELS.hideout.g.position.x-P3E5_SHELTERS.hideout.o.x-P3E5_PEOPLE[0].safe[0])<0.01'));
  await n.exit();
  console.log('PASS 集会所からの経路、4つの手掛かり、地図、第一生存者の17.5秒演出、証言、屋外確認後の安全確保');

  await n.enter('refuge');
  n.person('refuge-door','倉庫の入口側の住民に話しかける'); n.dialog();
  assert(n.g("p3e5Person('refuge-door')===2&&p3e5SafeCount()===1&&!p3e5Clear()"));
  await n.exit();
  for(let i=0;i<24;i++){ await Promise.resolve(); page.step(); }
  assert.deepEqual(n.json("REG.live.survivorGroup.m.map(m=>m.e?.type)"),['monkey','monkey','mutant']);
  assert(n.g('REG.live.survivorGroup.m.every(m=>m.e.hp===ET[m.e.type].hp)'));
  const initialKills=n.g('stats.kills');
  n.g("window.firstGuard=REG.live.survivorGroup.m[0].e; window.normalSet=Storage.prototype.setItem; Storage.prototype.setItem=()=>{throw Error('quota')}; killEnemy(firstGuard)");
  assert(n.g("firstGuard.state!=='dead'&&p3e5GuardCount()===0&&firstGuard.hp===1"));
  assert.equal(n.g('stats.kills'),initialKills);
  n.g('Storage.prototype.setItem=window.normalSet; killEnemy(firstGuard); killEnemy(firstGuard)');
  assert(n.g("p3e5GuardCount()===1&&readSave().p3.e3.survivors.guards['refuge-west']===1"));
  assert.equal(n.g('stats.kills'),initialKills+1);
  n.g("playerDie('hit'); $('btnRetry').onclick()");
  assert(n.g("S.mode==='playing'&&!P.dead&&p3e5GuardCount()===1"));
  n.place("shopPreviewEntrance(p3e5Door('refuge'))");
  for(let i=0;i<26;i++){ await Promise.resolve(); page.step(); }
  assert(n.g("REG.live.survivorGroup.m[0].e?.state!=='idle'&&REG.live.survivorGroup.m.slice(1).every(m=>m.e&&!m.e.removed)"));
  n.g("for(const m of REG.live.survivorGroup.m.slice(1)) killEnemy(m.e)");
  assert(n.g('p3e5Clear()&&p3e5GuardCount()===3'));
  await n.enter('refuge');
  n.person('refuge-door','倉庫の入口側の住民に話しかける'); n.dialog();
  assert(n.g("p3e5Person('refuge-door')===3&&p3e5SafeCount()===2"));
  n.person('refuge-back','倉庫の奥の住民に話しかける'); n.dialog();
  assert(n.g("p3e5Person('refuge-back')===1&&p3e5SafeCount()===2"));
  n.person('refuge-back','倉庫の奥の住民に話しかける');
  assert(n.dialog().some(([,s])=>s.includes('暮らしていける場所')));
  assert.equal(n.g('p3e5SafeCount()'),3);
  n.hud('上志比復興：倉庫を直そう（0/3）');
  assert(n.g("journalRecords().filter(r=>r.id.startsWith('survivor:')).length===9"));
  n.g("BAG_FX.timing='off'; openInv(); journalOpen(); journalShowIndex(true); $('journalSearch').value='農業倉庫'; $('journalSearch').oninput()");
  assert(n.el('shopRecordList').querySelector('[data-record="survivor:refuge-location"]'));
  n.g("journalClose(); $('btnInvClose').onclick()");
  assert.equal(n.g('p3e5SafeCount()'),3);
  await n.exit();
  const resumed=openPage('normal',normal,new Map(saves),options), r=controller(resumed);
  await start(resumed,'btnContinue');
  assert(r.g('readSave().v===1 && p3e5SafeCount()===3&&p3e5GuardCount()===3'));
  r.place("shopPreviewEntrance(p3e5Door('refuge'))");
  r.tick(26);
  assert.equal(r.g('enemies.filter(e=>e.survivorGuard).length'),0);
  console.log('PASS 通常猿2・変異猿1、救出待ち、保存失敗、敗北後の再挑戦、救出3人、野帳、ロード後の再出現防止');

  const independent=openPage('check',check,saves,options), c=controller(independent);
  assert.equal(c.g('SAVE_KEY'),checkKey);
  await start(independent,'btnNew','hall-event');
  assert(c.g("P3A.inId==='hall'&&p3eSearchReady()&&!p3eHallReady()"));
  c.hud(hallGoal);
  c.g("BAG_FX.timing='standard'");
  c.use('周辺地域の被害記録を調べる');
  assert(c.g("hallDamageCut?.stage==='approach'&&!p3e5Cut"));
  c.el('hallDamageSkip').onclick(); c.hud(firstGoal);
  await start(independent,'btnNew','before-search');
  assert(c.g('P3A.inside&&p3e5Ready()'));
  await start(independent,'btnNew','trail');
  c.hud(clues[2].goal);
  await start(independent,'btnNew','hideout');
  c.g("p3e5State().clues={}; SZ.order='wait'; BAG_FX.timing='short'");
  c.person('hideout','物音のした方を確かめる');
  assert(c.g('p3e5Cut.tempo===0.55'));
  c.g("document.dispatchEvent(new document.defaultView.Event('pagehide'))");
  assert(c.g("!p3e5Cut&&p3e5Person('hideout')===0&&S.mode==='playing'"));
  c.person('hideout','物音のした方を確かめる');
  c.el('hallDamageSkip').onclick();
  assert(c.g("!p3e5Cut&&p3e5Person('hideout')===1&&S.mode==='playing'&&Object.keys(p3e5State().clues).length===0"));
  await start(independent,'btnNew','hideout');
  c.g("SZ.order='wait'; BAG_FX.timing='off'");
  // Start the scene through the interaction and immediately enter the text-only dialogue.
  c.place("({x:P3A.interior.marks[1].x,z:P3A.interior.marks[1].z+0.96})");
  c.use('物音のした方を確かめる');
  assert(!c.dialog().some(([person])=>person==='スズキ'));
  await start(independent,'btnNew','testimony');
  c.hud(homeSafety);
  await start(independent,'btnNew','combat');
  assert(c.g("!P3A.inside&&p3e5SafeCount()===1&&!p3e5Clear()"));
  await start(independent,'btnNew','clear');
  assert(c.g("P3A.inId==='refuge'&&p3e5Clear()&&p3e5SafeCount()===1"));
  await start(independent,'btnNew','rescued');
  assert(c.g("P3A.inId==='refuge'&&p3e5SafeCount()===3"));
  c.g("window.baseContinue=continueGame; continueGame=()=>{window.oldSurvivorSave=readSave();return window.baseContinue();}");
  await start(independent,'btnNew','legacy');
  assert(c.g("oldSurvivorSave.v===1&&!Object.hasOwn(oldSurvivorSave.p3.e3,'survivors')&&p3e5Ready()&&p3e5SafeCount()===0"));
  assert(saves.has(normalKey)&&saves.has(checkKey));
  c.g(`localStorage.removeItem('${normalKey}'); localStorage.clear()`);
  for(const key of protectedKeys) assert.equal(saves.get(key),'protected');
  assert(saves.has(normalKey)&&saves.has(checkKey));
  console.log('PASS 9つの独立検証状態、既存集会所イベント、偶然発見、短縮と中断／スキップ、スズキ不在、旧形式、保存分離');
}
main().catch(error=>{console.error(error);process.exitCode=1;});
