// 描画・地域読込を置き換え、生成物の開始ボタン、進行の正規化、波の再開を Node で通す。
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '..');
const suffixes = ['save','sound','weatherEffects','shadow','perf','aimMode','detail','camPitch','probe','bagText','bagFx','equipQuality'];
const cases = {
  main: "s.step==='main'&&p3fCanReport(s)&&at(P3F_SITE.tower)",
  legacy: "!s&&reloads===1&&p3fCanReport()&&at(P3F_SITE.tower)",
  small: "s.step==='small1'&&s.encounter==='none'&&p3fCanReport(s)&&at(P3F_SITE.tower)",
  prep: "s.step==='main'&&s.encounter==='prep'&&s.left===75&&!p3fBattle",
  wave1: "s.fight.wave===0&&s.fight.gate===120&&p3fBattle.offset===0&&spawned===0",
  wave3: "s.fight.wave===2&&s.fight.gate===96&&s.fight.kills.filter(Boolean).length===8&&spawned===8",
  retry: "s.encounter==='retry'&&S.mode==='dead'&&stats.deaths===1&&s.damage.left===50",
  postwar: "s.step==='postwar'&&at(P3F_SITE.tower)&&s.trap==='sprung'",
  council: "s.step==='council'&&P3A.inId==='hq'&&at(P3F_HALL)&&szHere()",
  counter: "s.step==='counter'&&p3fCanReport(s)&&at(P3F_SITE.tower)",
  steel: "s.step==='counter'&&prog.p3c.fac.works.done&&prog.p3c.req.spindle.r&&at(P3F_SITE.left)",
  absent: "s.step==='council'&&P3A.inId==='hq'&&at(P3F_HALL)&&SZ.region==='komyoji'&&!szHere()",
  duel1: "s.step==='main'&&s.encounter==='none'&&!p3fCanReport(s)&&enemies.filter(e=>e.mode==='duel'&&!e.removed&&e.type==='monkey'&&e.aggro).length===1&&!COMBAT_PROTO.on&&ATK_PROTO.on&&ATK_PROTO.snd==='C'&&SZ.region==='komyoji'",
  duel2: "s.step==='main'&&s.encounter==='none'&&!p3fCanReport(s)&&enemies.filter(e=>e.mode==='duel'&&!e.removed&&e.type==='monkey'&&e.aggro).length===2&&!COMBAT_PROTO.on&&ATK_PROTO.on&&ATK_PROTO.snd==='C'&&SZ.region==='komyoji'",
  mixed: "s.step==='main'&&s.encounter==='none'&&!p3fCanReport(s)&&s.damage.left>0&&enemies.filter(e=>e.mode==='duel'&&!e.removed&&e.type==='monkey'&&e.aggro).length===2&&SZ.region==='kamishihi'&&SZ.order==='follow'&&dist(SZ.x,SZ.z,P.x,P.z)<4&&dist(P.x,P.z,P3F_SITE.left.x,P3F_SITE.left.z)<5",
  complete: "s.step==='main'&&s.encounter==='none'&&s.trap==='armed'&&!s.reinforced.left&&!s.reinforced.right&&p3cLevel()===3&&['housing','defense','farm','garage','haul','works'].every(id=>prog.p3c.fac[id].done)&&!p3fCanReport(s)&&at(P3F_MAIN.entry,4)",
  'complete-steel': "s.step==='main'&&s.encounter==='none'&&s.trap==='armed'&&s.reinforced.left&&s.reinforced.right&&p3cLevel()===3&&['housing','defense','farm','garage','haul','works'].every(id=>prog.p3c.fac[id].done)&&!p3fCanReport(s)&&at(P3F_MAIN.entry,4)",
};

function section(src, begin, end){
  const start=src.indexOf(begin), stop=src.indexOf(end,start);
  assert(start>=0 && stop>start, begin);
  return src.slice(start,stop);
}

function testStorage(guard, prefix, stores){
  class Storage {
    constructor(data){this.data=data;}
    getItem(k){return this.data.get(k)??null;}
    setItem(k,v){this.data.set(k,String(v));}
    removeItem(k){this.data.delete(k);}
    clear(){this.data.clear();}
  }
  vm.runInNewContext(guard,{Storage});
  for(const data of stores){
    const storage=new Storage(data);
    for(const [k,v] of data){
      if(k.startsWith(prefix)) continue;
      assert.equal(storage.getItem(k),null);
      storage.setItem(k,'書換'); storage.removeItem(k); storage.clear();
      assert.equal(data.get(k),v);
    }
    for(const suffix of suffixes){
      const key=prefix+suffix;
      storage.setItem(key,'試遊'); assert.equal(storage.getItem(key),'試遊');
      storage.removeItem(key); assert(!data.has(key)); storage.setItem(key,'試遊');
    }
  }
}

async function testStart(html,stage){
  const ctx=vm.createContext({assert,stage});
  const run=code=>vm.runInContext(code,ctx);
  // 83回目から防衛の節に three.js の Ray などの定数がある。本編と同じ r128 を読み込む。
  run(fs.readFileSync(process.env.THREE_JS||require.resolve('three/build/three.min.js'),'utf8'));
  // UI と地域の境界。防衛状態と試遊開始関数は生成されたページから読み込む。
  run(`
    const noop=()=>{}, cv={focus:noop}, ui={}, $=id=>ui[id]??=({});
    if(stage!=='main') $('shopCheckCase').value=stage;
    const S={}, REG={}, SZ={}, P={}, TRUCK={}, stats={}, PSPAWN={x:1,z:1};
    const P3B={hour:50}, P3C={work:[0]}, P3A_IN={x:9000,z:9000}, MUT={killDrop:2};
    const P3A={doors:[{id:'house110',inId:'shop',x:1,z:1,facing:0},{id:'hall16',x:100,z:100,facing:0},{id:'hq',x:500,z:500,facing:0}]};
    const WEAPONS={nata2:{maxDur:90}}, F10C={}, prog={}, inv={steel:0,onigiri:1,preservedFood:0};
    const P3E5_TRAIL=[], P3E5_GUARDS=[], P3E5_PEOPLE=['hideout','refuge-door','refuge-back'].map(id=>({id}));
    const P3C_FAC=Object.fromEntries(['housing','defense','farm','garage','haul','works'].map(k=>[k,{hours:5,cost:{wood:1}}]));
    const P3C_REQ_BY={trace:{steps:[1,2,3,4]},spindle:{steps:[1]},lift:{steps:[1]}};
    const audioInit=noop, regionResetHome=noop, resetWorld=noop, hideAllOv=noop, setCam=noop, resetWeather=noop;
    const p3cDefenseVis=noop, p3cFac2Vis=noop, p3cResVis=noop, p3aSzFollow=noop, f10LightNow=noop;
    const stfHoldBeasts=noop, stfRelease=noop, p3cApplyAdmissions=noop, szWalkable=()=>true, f4Free=()=>true;
    const toast=(msg,err)=>{if(err)throw Error(msg);};
    const chapter2State=()=>({progress:{}}), trk=()=>TRUCK, p3bState=()=>prog.p3, p3bClock=()=>[12,0];
    const p3cFresh=()=>({lv:1,req:{},fac:{}}), p3e5Load=()=>({clues:{},guards:{},people:{}});
    const freshState=()=>Object.assign(prog,{f10:{},arms:{},p3:p3Fresh()});
    const equipArm=id=>P.weapon=id, foodAdd=(id,n)=>inv[id]+=n;
    const szJoin=()=>Object.assign(SZ,{joined:true,region:'kamishihi'}), szHere=()=>SZ.region===REG.cur;
    const szApplyLoad=o=>Object.assign(SZ,o), regionTravel=async id=>{REG.cur=id;return true;};
    const p3aEnter=async d=>{P3A.inside=true;P3A.inId=d.id;}, dist=(x,z,a,b)=>Math.hypot(x-a,z-b);
    const at=(site,r=2.5)=>dist(P.x,P.z,site.x,site.z)<r, p3cLevel=()=>prog.p3c.lv;
    const p3cReqDone=id=>!!prog.p3c.req[id]?.r, kamiMutantOK=()=>prog.chapter2.progress.mutantMet;
    let stored,reloads=0,p3fBattle=null,p3fStartFailed=false,spawned=null;
    function saveGame(){stored=JSON.stringify({v:1,chapter2:prog.chapter2,inv});return true;}
    function continueGame(){prog.chapter2=JSON.parse(stored).chapter2;reloads++;}
    const ev={}, bossActive=false, STF={}, p3fWarn=noop, raidAlive=()=>0, playerDie=()=>S.mode='dead';
    const p3fCommit=s=>{prog.chapter2.progress.p3f=s;return saveGame();};
    const p3fSpawn=(b,i)=>{spawned=b.offset+i;}, say=noop, banner=noop;
    // 81〜83回目の襲撃の演出（音・粒子・帯）は描画側の境界として空にする。
    const p3fAnimateFx=noop;
    // 戦闘の比較（試遊版だけ）：サルを出す処理は数だけ確かめる。
    const COMBAT_PROTO={on:false,whiffs:0}, ATK_PROTO={on:false}, enemies=[];
    const stfSpot=(x,z)=>({x,z}), setState=(e,st)=>{e.state=st;}, removeEnemy=e=>{e.removed=true;};
    const spawnEnemy=(type,x,z,mode,extra)=>{const e={type,x,z,mode,...extra};enemies.push(e);return e;};
    const p3fPrepCue=noop;
    const p3fFx={}, p3fEffects=()=>p3fFx;
    const p3fMoveResidents=noop;
    const p3fCleanup=noop;
  `);
  run(section(html,'function p3Fresh()', '\n')+'\n'+section(html,'function p3cReqFresh(', '\n'));
  run(section(html,'const P3F_SITE=', 'function p3fStatus()'));
  run(section(html,'function p3fReport()', 'function p3fAfterTalk()'));
  run(section(html,'function p3fWave(s)', 'function p3fHurtSite('));
  run(section(html,'function p3fDeploy(b)', 'function p3cDefenseVis('));
  run(section(html,'const SHOP_PREVIEW =','// タイトル\nconst hasSave'));
  const handler=html.match(/\$\('btnNew'\)\.onclick=defensePreviewStart;/);
  assert(handler); run(handler[0]); await run("$('btnNew').onclick()");
  run(`const s=p3fState();assert(REG.cur==='kamishihi'&&p3fEligible()&&kamiMutantOK());
    assert(P.weapon==='nata2'&&inv.onigiri===3&&inv.preservedFood===4&&inv.wood===4&&inv.rope===2);
    assert(p3cLevel()===(['steel','complete','complete-steel'].includes(stage)?3:2)&&inv.steel===(stage==='steel'?2:0));
    assert.deepEqual(JSON.parse(stored).chapter2.progress,JSON.parse(JSON.stringify(prog.chapter2.progress)));
    assert(${cases[stage]},stage);`);
  if(stage==='main') run("assert(p3fReport()&&p3fState().left===150&&p3fState().encounter==='prep')");
}

async function main(){
  const temp=fs.mkdtempSync(path.join(root,'.p3f-preview-'));
  const protectedKeys=['eiheiji_vs_beasts_v010','REWILDED_EIHEIJI_SETTINGS','__t',
    ...suffixes.map(k=>'eiheiji_'+k), ...suffixes.map(k=>'eiheiji_p3world_'+k),
    ...suffixes.map(k=>'eiheiji_p3fdefense_'+k), ...suffixes.map(k=>'eiheiji_p3fdefensecheck_'+k)];
  const stores=[new Map(),new Map()];
  for(const store of stores) for(const key of protectedKeys) store.set(key,'元');
  try{
    for(const variant of ['defense','defense-check']){
      const out=path.join(temp,variant+'.html');
      execFileSync('python3',[path.join(root,'tools/build-p3e3-shop-preview.py'),'--variant',variant,'--out',out],{stdio:'inherit'});
      const bytes=fs.readFileSync(out);
      assert(bytes.equals(fs.readFileSync(path.join(root,'previews','p3f-'+variant,'index.html'))));
      const html=bytes.toString(), scripts=[...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)]
        .filter(([,attrs])=>!(/\b(?:src|type)\s*=/.test(attrs)));
      assert(html.endsWith('</body></html>')&&scripts.length>1);
      for(const [,,js] of scripts) new vm.Script(js);
      const check=variant==='defense-check', prefix=check?'eiheiji_p3fdefensecheck_':'eiheiji_p3fdefense_';
      assert(html.includes("const SAVE_KEY='"+prefix+"save'"));
      assert.deepEqual(JSON.parse(scripts[0][2].match(/new Set\((\[.*?\])\)/)[1]).sort(),suffixes.map(k=>prefix+k).sort());
      testStorage(scripts[0][2],prefix,stores);
      const stages=check?Object.keys(cases).filter(id=>id!=='main'):['main'];
      assert.equal(html.includes('id="shopCheckCase"'),check);
      if(check){
        const selector=section(html,'<select id="shopCheckCase"','</select>');
        assert.deepEqual([...selector.matchAll(/<option value="([^"]+)"/g)].map(m=>m[1]),stages);
      }
      for(const stage of stages) await testStart(html,stage);
    }
    console.log('合格　2版の再生成バイト一致・script構文・保存と設定の分離・通常開始と15状態の開始処理（戦闘の比較2・施設の確認2を含む）');
  }finally{fs.rmSync(temp,{recursive:true,force:true});}
}
main().catch(err=>{console.error(err);process.exitCode=1;});
