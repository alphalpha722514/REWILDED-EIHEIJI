// 本編の保存、前庭の実メッシュ、敵AIを LinkeDOM と three r128 で通す。
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {openPage}=require('./p3e3-shop-startup.cjs');
const html=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8');
const saved=new Map();
const page=openPage('normal',html,saved,{transitions:true});
const g=page.game;
// sessionStorage は同じタブの再読込をまたぎ、通常セーブの容量制限とは別。
const tab=new Map();
g('window').sessionStorage={getItem:key=>tab.get(key)??null,setItem:(key,value)=>tab.set(key,value),removeItem:key=>tab.delete(key)};
const json=expr=>JSON.parse(g('JSON.stringify('+expr+')'));
const at=id=>g(`P.x=P3F_SITE.${id}.x; P.z=P3F_SITE.${id}.z`);
const snapshot=()=>JSON.parse(saved.get('eiheiji_vs_beasts_v010'));
const reject=()=>g('window.write=Storage.prototype.setItem; Storage.prototype.setItem=()=>{throw Error("quota")}');
const restore=()=>g('Storage.prototype.setItem=window.write');
function boardAtTower(){
  at('tower');
  g("Object.assign(trk(),{repaired:true,fueled:true,region:REG.cur});TRUCK.x=P.x;TRUCK.z=P.z;truckBoard()");
  assert(g('TRUCK.drive'));
}
function heavySpeed(){
  return g("const wood=inv.wood;inv.wood=P3B.carry.cap+1;const speed=carrySpeedMul();inv.wood=wood;speed");
}
async function travel(id='kamishihi'){
  let done=false;
  const pending=g(`regionTravel('${id}',null,{force:true})`).finally(()=>{done=true;});
  for(let i=0;i<90&&!done;i++){await Promise.resolve();page.step();}
  assert(done); assert(await pending);
}
// 建物と地形を含む本編の衝突グリッド。門柱間の車線は両側4mまで通す。
function checkPerimeter(){
  // 遠景では庭木と塀の当たりがまだ無い。外周の隣接区画も近景まで生成する。
  g(`if(E1.busy)e1Cancel();
    for(const cell of E1.cells.values()){
      const near=P3C.defG.lines.some(l=>segDist(cell.cx,cell.cz,l.x,l.z,
        l.x+l.len*Math.cos(l.rot),l.z+l.len*Math.sin(l.rot))<E1.DC*0.71+12);
      if(!near||cell.o) continue;
      e1Start(cell);while(!cell.o)e1Step(100);
    }`);
  const failures=json(`(()=>{
    const failures=[],walls=P3F_RING;
    const report=(hit,i,t,px,pz)=>['外周',i,t,px,pz,hit?.tag??'当たりなし',
      hit?.x??(hit?.minX+hit?.maxX)/2,hit?.z??(hit?.minZ+hit?.maxZ)/2];
    for(let i=0;i<walls.length;i++){
      const [x,z,kind]=walls[i],[bx,bz]=walls[(i+1)%walls.length];
      const len=dist(x,z,bx,bz), dx=(bx-x)/len,dz=(bz-z)/len;
      if(kind==='gate'){
        for(const r of [P.r,0.45,SZA.r,TRUCK_CFG.r]) for(let j=-4;j<=4;j+=0.25){
          const px=(x+bx)/2-dz*j,pz=(z+bz)/2+dx*j;
          if(!szWalkable(px,pz)||!truckWalk(px,pz)||!szFree(px,pz,r)||resolve({x:px,z:pz,r},false)){
            failures.push(['門',i,r,j]);break;
          }
        }
        // 道路の方向にも門柱の手前から開いた扉の先まで車幅を通す。
        const mx=(x+bx)/2,mz=(z+bz)/2,road=Math.atan2(778.04-mz,6377.5-mx);
        for(let t=-6;t<=7;t+=0.25){
          const px=mx+t*Math.cos(road),pz=mz+t*Math.sin(road);
          const hit=resolve({x:px,z:pz,r:TRUCK_CFG.r},false);
          if(hit||!truckWalk(px,pz)){failures.push(report(hit,i,t,px,pz));break;}
        }
      }else{
        for(let j=0;j<=Math.ceil(len/0.2);j++){
          const t=Math.min(len,j*0.2);
          const px=x+t*dx,pz=z+t*dz;
          const hit=resolve({x:px,z:pz,r:0.05},true,true);
          if(hit?.tag!=='p3fFence'){failures.push(report(hit,i,t,px,pz));break;}
        }
      }
    }
    // resolve は最後の当たりを返す。柵が木・家・塀に重なっても登録順に依存せず検出する。
    const enabled=P3C.defG.lines.flatMap(l=>l.cols).filter(c=>c.active);
    try{
      for(const c of enabled) c.active=false;
      for(const [i,l] of P3C.defG.lines.entries()){
        for(const c of l.cols){
          const count=Math.ceil(c.hx*2/0.2);
          for(let j=0;j<=count;j++){
            const t=c.hx*(2*j/count-1), px=c.x+t*c.c,pz=c.z+t*c.s;
            const hit=resolve({x:px,z:pz,r:c.hz},true,true);
            if(hit){failures.push(report(hit,i,t,px,pz));break;}
          }
        }
      }
    }finally{for(const c of enabled) c.active=true;}
    const inside=(x,z)=>walls.reduce((odd,[ax,az],i)=>{
      const [bx,bz]=walls[(i+1)%walls.length];
      return (az>z)!==(bz>z)&&x<ax+(bx-ax)*(z-az)/(bz-az)?!odd:odd;
    },false);
    for(const [site,a,d,l,w] of [['本部',0,0,70.2,35.24],['整備場',28,25,8,7],
      ['農園',0,30,25,14],['収集運搬',4,-28,9,6],['加工場',-48,0,11,9],['痕跡',-28,27,12,2]]){
      for(const u of [-0.5,0.5]) for(const v of [-0.5,0.5]){
        const p=p3cHQLocal(a+u*l,d+v*w);
        if(!inside(p.x,p.z)) failures.push(['敷地外',site,u,v]);
      }
    }
    for(const side of ['left','right']){
      const path=P3F_ROUTE[side],r=ET.mutant.r;
      for(let i=1;i<path.length;i++){
        const [x,z]=path[i-1],[bx,bz]=path[i],n=Math.ceil(dist(x,z,bx,bz)/0.2);
        for(let j=0;j<=n;j++){
          const px=lerp(x,bx,j/n),pz=lerp(z,bz,j/n);
          if(resolve({x:px,z:pz,r},true,true)?.tag==='p3fFence'){failures.push(['接近路',side,i,j]);break;}
        }
      }
    }
    return failures;
  })()`);
  assert.deepEqual(failures,[]);
  assert.equal(g("P3F_RING.filter(p=>p[2]==='gate').length"),3);
  assert.equal(g("P3C.defG.lines.filter(l=>l.cols.some(c=>c.opening)).length"),2);
  const heights=json(`(()=>{
    const mesh=P3C.defG.done.getObjectByName('p3fPerimeter'),up=new THREE.Vector3(0,1,0);
    return P3C.defG.lines.filter(l=>l.kind==='gate').map(l=>{
      const x=l.x+Math.cos(l.rot)*l.len/2,z=l.z+Math.sin(l.rot)*l.len/2;
      const ray=new THREE.Raycaster(new THREE.Vector3(x,kamiH(x,z),z),up);
      return ray.intersectObject(mesh)[0]?.distance;
    });
  })()`);
  assert(heights.every(h=>h>3&&h<5),'3門の中央にある冠木の下面高 '+heights);
  const detail=json(`(()=>{
    const root=P3C.defG.done, wall=root.getObjectByName('p3fPerimeter'), boards=root.getObjectByName('p3fPerimeterBoards');
    const cap=[],eye=camera.position.clone();
    root.updateMatrixWorld(true);
    const l0=P3C.defG.lines[0];
    const visible=distance=>{
      camera.position.set(l0.x,kamiH(l0.x,l0.z)+5,l0.z-distance);p3fSight();
      return boards.visible;
    };
    const levels=[visible(5),visible(140)];camera.position.copy(eye);
    P3C.defG.batches.solid(-1);P3C.defG.batches.detail(-1);
    for(const l of P3C.defG.lines.filter(l=>!l.kind)){
      const width=l.len/Math.ceil(l.len/3.6), dx=Math.cos(l.rot),dz=Math.sin(l.rot);
      const x=l.x+dx*width/2,z=l.z+dz*width/2,y=(l.y+kamiH(l.x+dx*width,l.z+dz*width))/2;
      for(const offset of [-0.19,0.38]){
        const start=new THREE.Vector3(x-offset*dz,y+5,z+offset*dx);
        const hit=new THREE.Raycaster(start,new THREE.Vector3(0,-1,0)).intersectObject(wall)[0];
        cap.push(hit && hit.point.y-y>2 && hit.point.y-y<2.5);
      }
    }
    return {levels,cap};
  })()`);
  assert.deepEqual(detail.levels,[true,false],'近景だけ縦板の継ぎ目と控えを描く');
  assert(detail.cap.length>0&&detail.cap.every(Boolean),'各固定辺の遠景にも高さと奥行きのある笠木が残る');
}
function checkFacilitySites(){
  const result=json(`(()=>{
    const state=p3cState(), fac=p3cFac(), old=[P.x,P.z,state.lv,prog.p3.hq.talk];
    const keys=['housing','garage','farm','haul','works'];
    const saved=keys.map(id=>[fac[id].dl,fac[id].done]);
    const cols={},places={},marks={},phases=[];
    try{
      state.lv=3;prog.p3.hq.talk=1;
      for(const phase of ['wip','done']){
        for(const id of keys){fac[id].dl={wood:1};fac[id].done=Number(phase==='done');}
        p3cFac2Vis();
        phases.push(keys.every(id=>{const m=P3C.f2[id];return m[phase].visible&&
          !m[phase==='done'?'wip':'done'].visible&&m.cols.every(c=>c.active===(phase==='done'));}));
      }
      const H=P3A.HQ,round=n=>Math.round(n*100)/100;
      for(const id of keys) cols[id]=P3C.f2[id].cols.map(c=>{
        const x=c.x-H.x,z=c.z-H.z;
        return [x*c.c+z*c.s,-x*c.s+z*c.c,c.hx*2,c.hz*2,c.h-kamiH(c.x,c.z),Math.atan2(c.s,c.c)].map(round);
      });
      for(const [id,a,d,label] of [['garage',28,25,'車両整備場'],['farm',11,23.5,'農園の収穫'],['works',-49,0,'総合加工設備']]){
        Object.assign(P,p3cHQLocal(a,d));const L=[];p3cFac2Outside(L);
        places[id]=L.some(item=>item.label.startsWith(label))&&!resolve({x:P.x,z:P.z,r:P.r},false);
      }
      const haul=p3cDeliverySite('haul'), expected=p3cHQLocal(4,-28);
      places.haul=dist(haul.x,haul.z,expected.x,expected.z)<0.001;
      const rest=p3bMarks().find(m=>m.id==='rest');
      marks.rest=[rest.x-P3A_IN.x,rest.z-P3A_IN.z].map(round);
      const door=P3A.doors.find(m=>m.id==='hq'), entrance=p3cHQLocal(H.L/2+1.4,-8.5);
      places.housing=dist(door.x,door.z,entrance.x,entrance.z)<0.001 &&
        !resolve({x:door.x,z:door.z,r:P.r},false);
      return {cols,places,marks,phases};
    }finally{
      [P.x,P.z,state.lv,prog.p3.hq.talk]=old;
      keys.forEach((id,i)=>{[fac[id].dl,fac[id].done]=saved[i]});p3cFac2Vis();
    }
  })()`);
  assert.deepEqual(result.phases,[true,true]);
  const wall=(...v)=>[...v,-1.23];
  assert.deepEqual(result.cols,{housing:[],garage:[wall(24.4,25,0.3,6.2,3.2),wall(28.4,28.2,6,0.5,2.4)],
    farm:[],haul:[wall(4,-30.2,8,0.4,2.6),wall(0,-28,0.4,4.6,2.6),wall(8,-28,0.4,4.6,2.6),wall(2.55,-24.55,1.64,1.55,1.33),wall(5.45,-24.55,1.64,1.55,1.03)],
    works:[wall(-43.1,0,0.3,8,3.2),wall(-44.4,-2.6,1.6,1.6,1.8),wall(-47.5,2.6,3,0.9,1),wall(-50.8,-0.5,2.4,1.2,1.39)]});
  assert.deepEqual(result.places,{garage:true,farm:true,works:true,haul:true,housing:true});
  assert.deepEqual(result.marks.rest,[49,7.4]);
}
// WebAudio の出力端だけを代用。発音関数・発音時刻・左右・切断は本編を通す。
function checkRaidAudio(){
  assert.deepEqual(json(`(()=>{
    const original=[AC,AU.ok,AU.amb,master,S.muted,SND.amb], tones=[], timers=[];
    const timeout=setTimeout, interval=setInterval;
    const param=()=>({value:0,setValueAtTime(v){this.value=v},linearRampToValueAtTime(){},exponentialRampToValueAtTime(){}});
    const node=()=>{const n={gain:param(),frequency:param(),Q:param(),
      connect(dest){this.dest=dest},disconnect(){this.cut=true},start(){},stop(){}};
      return n;};
    try{
      window.setTimeout=window.setInterval=(...args)=>{timers.push(args);return timers.length;};
      AC={currentTime:1,createGain:node,createStereoPanner(){return Object.assign(node(),{pan:param()});},createBiquadFilter:node,
        createOscillator(){const n=node();tones.push(n);return n;}};
      master=node();AU.amb=node();AU.ok=true;SND.amb=false;S.muted=true;
      p3fCry('left',true);p3fCry('left');const silent=tones.length===0;
      SND.amb=true; p3fCry('left',true);p3fCry('right',true);
      const west=p3fFx.buses.get('ambleft'), ne=p3fFx.buses.get('ambright');
      const ambience=west.dest===AU.amb&&ne.dest===AU.amb&&west.pan.value!==ne.pan.value&&tones.length===6;
      S.muted=false;p3fCry('right');const se=p3fFx.buses.get('seright');
      const effect=se.dest===master&&tones.length===8;
      sfx('bell');const komyoji=tones.slice(8).map(n=>n.frequency.value);
      p3fWarn(p3fState());const yard=tones.slice(11).map(n=>n.frequency.value);
      p3fStopFx();
      return [silent,ambience,effect,west.cut&&ne.cut&&se.cut,komyoji,yard,timers.length];
    }finally{window.setTimeout=timeout;window.setInterval=interval;[AC,AU.ok,AU.amb,master,S.muted,SND.amb]=original;}
  })()`),[true,true,true,true,[392,784,392],[392,784],0]);
}
function checkFxStopped(){
  assert(g(`!p3fFx&&$('p3fWest').hidden&&$('p3fNE').hidden&&
    !parts.some(p=>p.owner)&&!puffs.some(p=>p.owner)&&
    (!P3C.defG||(!P3C.defG.ctx.p3fDoor.visible&&P3C.defG.bell.userData.swing.rotation.x===0))`));
}
async function run(){
  g("startNew(); dlgQueue.length=0; hideAllOv(); S.mode='playing'; prog.bossDefeated=true; prog.stage='cleared'");
  assert.equal(g("saveGame()&&Object.hasOwn(readSave().chapter2.progress,'p3f')"),false);
  const normal=json('p3fLoad(null)');
  for(const raw of [null,[],false,42,{step:['report']},{step:{toString:null}},{step:'?',encounter:'prep',left:0}]){
    assert.deepEqual(json(`p3fLoad(${JSON.stringify(raw)})`),normal);
  }
  assert.deepEqual(json("p3fLoad({step:'main',encounter:'prep',left:Infinity,damage:{right:-3,tower:101,left:25},reinforced:{right:1,left:true},trap:'bad'})"),
    {...normal,step:'main',encounter:'prep',left:150,damage:{left:25,right:0,tower:0},reinforced:{left:true,right:false}});
  g("prog.chapter2.progress.defenseComplete=true; prog.chapter2.progress.mutantMet=true; prog.p3.hq.plan=1; prog.p3.hq.beasts=1; p3cFac().defense.done=1; inv.wood=8; inv.rope=2; inv.trapKit=1");
  assert.equal(g('kamishihiOpen()'),true);
  await travel();
  checkPerimeter();
  checkFacilitySites();
  assert.deepEqual(json(`(()=>{
    const D=P3C.defG,t=P3F_SITE.tower, roof=D.bell.userData.roof;
    const test=(x,y,z,ex,ey,ez,mesh)=>{
      P.x=x;P.z=z;camera.position.set(ex,ey,ez);p3fSight();return mesh.visible;
    };
    const h=kamiH(t.x,t.z),x=t.x+2.05;
    const masks=[test(x,h,t.z+2,x,h+3.05,t.z-2,roof),
      test(x,h,t.z+2,x,h+3.05,t.z+5,roof),
      test(t.x,h,t.z+3,t.x,h+4,t.z-3,D.cover),
      test(t.x,h,t.z+3,t.x,h+4,t.z+6,D.cover)];
    const l=D.lines[0],c=l.cols[0],wall=D.done.getObjectByName('p3fPerimeter');
    P.x=c.x;P.z=c.z+2;camera.position.set(c.x,c.base+1.3,c.z-2);p3fSight();
    const clipped=wall.geometry.drawRange.count;
    camera.position.z=c.z+3;p3fSight();
    return [...masks,clipped<wall.geometry.drawRange.count];
  })()`),[false,true,false,true,true],'見張り台の外と半鐘の横でも視線を横切る屋根・固定柵だけ隠す');
  at('tower');
  g('updateCamera(0.05)');
  assert.equal(g('P3C.defG.done.visible&&!P3C.defG.cover.visible&&P3C.defG.sections.tower.visible'),true);
  assert.deepEqual(json('[P3C.defG.cover,P3C.defG.sections.tower].map(m=>m.geometry.index.count/3)'),[176,168]);
  at('left'); g('updateCamera(0.05)');
  assert.equal(g('P3C.defG.cover.visible'),true);
  at('tower');
  assert.equal(g('p3fReport()'),false);
  g("prog.p3c.lv=2");
  assert.equal(g('p3fReport()'),false);
  g("prog.p3c.req.trace={a:1,r:1,s:[1,1,1]};");
  assert.match(g('objective()[0]'),/見張り台/);
  assert(g('saveGame()'));
  assert.equal(Object.hasOwn(snapshot().chapter2.progress,'p3f'),false);
  g("applySave(readSave()); S.mode='playing'");
  assert.match(g('objective()[0]'),/最初の小襲撃/);
  at('tower');
  reject();
  assert.equal(g('p3fReport()'),false);
  assert.equal(g('p3fState()'),undefined);
  page.el('btnSave').onclick();
  assert.equal(page.el('toasts').lastElementChild.textContent,'今はセーブできない');
  restore();page.el('btnSave').onclick();
  assert.equal(page.el('toasts').lastElementChild.textContent,'セーブした');
  assert.equal(g('p3fReport()'),true);
  assert.equal(g('p3fState().left'),50);
  assert.equal(g('p3fReport()'),false);
  assert.match(g("journalRecords().find(r=>r.id==='base:defense').text"),/60分/);
  g("p3bAdvance(0.5); saveGame(); applySave(readSave()); S.mode='playing'");
  assert.equal(g('p3fState().left'),25);
  assert.equal(g('p3fWarn(p3fState())'),false);
  g("prog.p3c.req.bell={a:1,r:1,s:[1]}; p3cDefenseVis()");
  assert.equal(g('p3fWarn(p3fState())&&P3C.defG.bell.visible'),true);
  g("p3fState().damage.tower=100; p3cDefenseVis()");
  assert.equal(g('p3fWarn(p3fState())||P3C.defG.bell.visible'),false);
  at('tower');
  assert.equal(g("p3fRepair('tower')"),true);
  at('trap');
  assert.equal(g("p3fRepair('trap')"),true);
  assert.equal(g("inv.trapKit===0&&P3C.defG.trap.state==='armed'"),true);
  const visibleTrap=()=>json("Object.keys(P3C.defG.trap.models).filter(k=>P3C.defG.trap.models[k].visible)");
  assert.deepEqual(visibleTrap(),['armed']);
  g("prog.f10.tod=1199; P.x=0; f10Clock(25); p3fTick(1)");
  assert.equal(g("prog.f10.tod===24&&p3fState().left===0&&!p3fBattle"),true);
  boardAtTower();g('p3fTick(0)');
  assert.equal(g('p3fBattle'),null);
  g('truckExit(true)');
  assert.equal(heavySpeed(),g('P3B.carry.slow'));
  at('tower');g("p3fTick(0); window.outsider=spawnEnemy('monkey',P.x+4,P.z,'field')");
  assert.equal(g("p3fBattle.members.length"),1);
  g("saveGame(); applySave(readSave()); S.mode='playing'; p3fTick(0)");
  assert.equal(g("p3fBattle.members.length"),1);
  // 最初の見張りを先に倒しても、通常到着で残り2体が出る。
  g("window.raid=p3fBattle;killEnemy(raid.members[0])");
  boardAtTower();g("p3fTick(13);truckExit(true);p3fTick(2);p3fTick(50)");
  assert(g("p3fBattle===raid&&raid.kills.length===1&&raid.members[0].state==='dead'"));
  assert.equal(heavySpeed(),1);
  assert.equal(g("p3fBattle.members.length"),3);
  assert.equal(g("stats.kills"),0);
  assert.deepEqual(json(`(()=>{
    const e=outsider,c=P3C.defG.lines.find(l=>l.kind==='left').cols;
    const s=p3fState(),saved=s.damage.left;
    const hit=(column,damage,side)=>{
      s.damage.left=damage;p3cDefenseVis();
      e.x=column.x;e.z=column.z+side*(column.hz+e.r+0.01);
      damageEnemy(e,1,'heavy',side<0?0:Math.PI);
      return side*(e.z-column.z)>0;
    };
    const result=[hit(c[1],0,-1),hit(c[1],50,1),hit(c[1],100,-1),hit(c[0],100,-1),
      c[0].h-c[0].base<0.85];
    s.damage.left=saved;p3cDefenseVis();return result;
  })()`),[true,true,false,true,true],'強攻撃・両方向・全壊中央と残材');
  // 実際の道を走り、柵を登り切るまでに損傷するか。
  const crossing=g(`window.attacker=p3fBattle.members[1];let crossed=false;
    const site=P3F_SITE.left;
    for(let i=0;i<800&&!attacker.p3fEngaged;i++){
      const before=attacker.z;attacker.st+=0.05;p3fEnemy(attacker,0.05);
      if(before<site.z&&attacker.z>=site.z&&Math.abs(attacker.x-site.x)<4){
        if(!attacker.p3fVault||attacker.p3fVault.height<1.6||p3fState().damage.left<=0) throw Error('無傷の柵を地上で通過');
        crossed=true;
      }
    }
    crossed`);
  assert(crossing);
  assert.equal(g("p3fState().damage.left>0&&attacker.p3fEngaged"),true);
  assert(g("attacker.p3fPastFence&&attacker.z>P3F_SITE.left.z+attacker.r"));
  g("p3fBattle.members.slice(1).forEach(e=>killEnemy(e));");
  const before=json('[inv.hide,inv.meat,stats.kills,prog.exp,stats.hunt,prog.bag]');
  reject();g('p3fTick(0)');
  assert.deepEqual(json('[inv.hide,inv.meat,stats.kills,prog.exp,stats.hunt,prog.bag]'),before);
  assert.equal(g("p3fState().step"),'small1');
  restore();g("p3fBattle.blocked=false;p3fTick(0)");
  assert.equal(g("!p3fBattle&&!outsider.removed&&inv.hide===3&&stats.kills===3"),true);
  at('left');const stock=json('[inv.wood,p3fState()]');
  reject();assert.equal(g("p3fRepair('left')"),false);
  assert.deepEqual(json('[inv.wood,p3fState()]'),stock);
  restore();assert.equal(g("p3fRepair('left')"),true);
  assert.equal(g("p3fRepair('left')"),false);
  at('tower');g('prog.chapter2.progress.mutantMet=false');
  assert.equal(g('p3fReport()'),false);
  g('prog.chapter2.progress.mutantMet=true');
  assert(g('p3fReport()')); g('p3bAdvance(1); p3fTick(0);');
  await g('mutantLoad()');
  g("window.scout=p3fBattle.members[0]; for(let i=0;i<220&&!scout.p3fCalled;i++){scout.st+=0.05;p3fEnemy(scout,0.05);p3fTick(0.05)}");
  assert.equal(g("scout.p3fCalled&&p3fBattle.elapsed<12&&p3fBattle.members.length>=2"),true);
  g("for(let i=0;i<30;i++) p3fTick(1)");
  assert.deepEqual(json("p3fBattle.members.map(e=>e.p3fRole)"),['watch','monkey','monkey','mutant']);
  g("window.m=p3fBattle.members[3]; m.x=P3F_SITE.trap.x;m.z=P3F_SITE.trap.z;");
  reject(); g('p3fEnemy(m,0.05)');
  assert.equal(g("p3fState().trap==='armed'&&m.hp===m.maxHp&&p3fBattle.blocked"),true);
  restore(); g('p3fBattle.blocked=false;p3fEnemy(m,0.05)');
  assert.equal(g("m.state==='stun'&&p3fState().trap==='sprung'"),true);
  assert.deepEqual(visibleTrap(),['sprung']);
  assert(g(`const top=state=>{const geo=P3C.defG.trap.models[state].geometry;
    geo.computeBoundingBox();return geo.boundingBox.max.y;};top('sprung')>top('armed')+0.5`));
  g("playerDie('enemy')");
  assert.equal(snapshot().chapter2.progress.p3f.encounter,'retry');
  const penalty=g('P.full');
  g("applySave(readSave());S.mode='playing';p3fTick(0)");
  assert.equal(g("S.mode==='dead'&&stats.deaths===1"),true);
  reject();g('retryFromBase()');assert.equal(g('P.full'),penalty);
  restore();g('retryFromBase()');assert.equal(g('P.full'),Math.max(15,penalty-25));
  at('tower');g('p3bAdvance(1); p3fTick(0);for(let i=0;i<30;i++)p3fTick(1);p3fBattle.members.forEach(e=>killEnemy(e));p3fTick(0)');
  assert.equal(g('p3fState().step'),'main');
  assert.equal(g("p3fState().trap==='sprung'&&stats.kills===7"),true);
  assert(g('p3fReport()'));
  assert.equal(g('p3fState().left'),150);
  assert.equal(g('p3fReport()'),false);
  assert.equal(g("ev.kind='chapter2';p3fTick(200);!p3fBattle&&p3fState().left===150"),true);
  g('ev.kind=null');
  checkRaidAudio(); checkFxStopped();
  // 本編の時計を45秒・12秒の境界へ進め、通知は各段階の最初だけ、鳴き声は加速。
  g(`window.fxLog=[]; const cry=p3fCry, sound=sfx, notice=p3fBanner;
    p3fCry=(...a)=>{fxLog.push(['cry',...a]);return cry(...a)};
    sfx=(k,...a)=>{fxLog.push(['se',k]);return sound(k,...a)};
    p3fBanner=(...a)=>{fxLog.push(['banner',a[0]]);return notice(...a)};`);
  g('const s=p3fState();p3fAdvance(104);p3fTick(0)');
  assert.equal(g('p3fFx'),null);
  g('p3fAdvance(1);p3fTick(0);p3fAdvance(7);p3fTick(7)');
  assert.equal(g("fxLog.filter(a=>a[0]==='cry').length"),1);
  g('p3fAdvance(1);p3fTick(1);p3fAdvance(25);p3fTick(25);p3fAdvance(2.8);p3fTick(2.8)');
  assert.deepEqual(json("fxLog.filter(a=>a[0]==='cry').map(a=>a.slice(1))"),
    [['left',true],['right',true],['right',true],['left',true]]);
  assert.equal(g("fxLog.filter(a=>a[0]==='banner').length"),2);
  g("applySave(readSave());S.mode='playing'"); checkFxStopped(); at('tower');
  assert.equal(g('p3fState().left'),150);
  g("P.x=0;f10Clock(99); saveGame(); applySave(readSave());S.mode='playing';");
  assert.equal(g('p3fState().left'),51);
  g("p3bAdvance(2);p3fTick(1);");
  assert.equal(g("!p3fBattle&&p3fState().encounter==='prep'&&p3fState().left===0"),true);
  at('tower');g('P3A.inside=true;p3fTick(0);P3A.inside=false');
  assert.equal(g('p3fState().encounter'),'prep');
  g('p3fTick(0);p3fTick(1)');
  assert.equal(g('p3fState().encounter'),'ready');
  assert.match(g("$('banner').textContent"),/第1波/);
  assert.equal(g('f31Scene()'),'invasion');
  assert(g("p3fFx.strikes===0&&P3C.defG.bell.userData.swing.rotation.x!==0&&P3C.defG.ctx.p3fDoor.visible"));
  // 警報中に通常の移動・攻撃入力と敵の侵入AIを同じ時間だけ進める。
  assert(g(`(()=>{const x=P.x,z=P.z,yaw=cam.yaw,e=p3fBattle.members[0],ex=e.x,ez=e.z;
    keys.add('w');updatePlayer(.05);keys.delete('w');tryAttack('light');
    p3fEnemy(e,.05);
    const acted=!!P.atk&&dist(x,z,P.x,P.z)>0&&dist(ex,ez,e.x,e.z)>0&&cam.yaw===yaw&&S.mode==='playing';
    resetCombat();P.x=x;P.z=z;return acted;})()`));
  assert.equal(g('p3fReport()'),false);
  assert.equal(snapshot().chapter2.progress.p3f.encounter,'ready');
  const fieldCount=()=>g("enemies.filter(e=>e.mode==='p3f').length");
  const fill=()=>g("for(let i=0;i<24;i++) p3fTick(1)");
  const reload=()=>g("saveGame();applySave(readSave());S.mode='playing';p3fTick(0)");
  function resumeAtTower(){
    const label='迎撃を再開する';
    g("const actions=[];p3fActions(actions);actions.find(a=>a.label==='迎撃を再開する').act()");
    const choice=page.el('defenseChoice');
    if(choice) [...choice.querySelectorAll('button')].find(el=>el.textContent===label).onclick();
    assert.equal(g('p3fBattle.blocked'),false);
  }
  async function continueAtArrival(){
    g('continueGame()');
    for(let i=0;i<90&&g('REG.busy');i++){await Promise.resolve();page.step();}
    assert.equal(g("!REG.busy&&REG.cur==='kamishihi'"),true);
    g('p3fTick(0)');
  }
  const startRetry=()=>{
    g("retryFromBase();");
    assert.equal(g("p3fState().left"),150);
    const paid=json('[P.full,P.dur,stats.deaths]');
    g("retryFromBase()");
    assert.deepEqual(json('[P.full,P.dur,stats.deaths]'),paid);
    at('tower'); g("p3bAdvance(3);p3fTick(0)");
    assert.equal(g("p3fState().fight.gate"),120);
  };
  const first=p3f=>p3f.chapter2.progress.p3f;
  assert.equal(g("p3fState().fight.wave"),0);
  assert.equal(g("p3fBattle.members[0].hp===ET.monkey.hp"),true);
  // 両経路から実際のAIで入口を突破。先遣隊で消耗した罠もそのまま。
  g("for(let i=0;i<3000&&p3fState().fight;i++) updateEnemies(0.05)");
  assert.equal(first(snapshot()).encounter,'retry');
  assert.equal(fieldCount(),0);
  assert.match(g("$('deadReason').textContent"),/本部入口/);
  assert(g("fxLog.some(a=>a[1]==='本部入口が攻撃されている')&&fxLog.some(a=>/損傷|破損/.test(a[1]))"));
  checkFxStopped();
  const wear=json('p3fState().damage'), death=g('stats.deaths');
  assert(wear.left>0);
  await continueAtArrival();
  assert.equal(g('P.dead&&stats.deaths'),death);
  assert.deepEqual(json('p3fState().damage'),wear);
  startRetry();
  assert.deepEqual(json('p3fState().damage'),wear);
  // 主人公の被弾で体力0。保存失敗でも敵を残さず、再起の支払いは1回。
  g("szJoin();szOrder('wait')");
  assert.equal(g("szOrd()"),'follow');
  reject(); g("P.iframe=false;hurtPlayer(9999,P.x+1,P.z)");
  assert.equal(g("P.dead&&P.hp===0"),true);
  assert.equal(g("szOrd()"),'wait');
  assert.equal(fieldCount(),0);
  const failedDeaths=g('stats.deaths');
  const loss=g('WEAPONS[P.weapon].maxDur*0.25');
  assert.equal(first(snapshot()).encounter,'ready');
  assert.equal(g("readSave().chapter2.progress.p3f.encounter"),'retry');
  assert.equal(tab.size,1);
  const oldBackup=tab.get('eiheiji_vs_beasts_v010');
  await continueAtArrival(); // 通常の保存先は拒否したまま。
  assert(g("P.dead&&S.mode==='dead'&&!p3fBattle"));
  assert.equal(g('stats.deaths'),failedDeaths);
  const failedPay=json('[P.full,P.dur]');
  g("retryFromBase()");
  assert.deepEqual(json('[P.full,P.dur]'),failedPay);
  restore();page.step(2100);
  assert.equal(first(snapshot()).encounter,'retry');
  assert.equal(tab.size,0);
  await continueAtArrival();
  assert.equal(g('stats.deaths'),failedDeaths);
  const [full,dur]=json('[P.full,P.dur]');
  startRetry();
  assert.deepEqual(json('[P.full,P.dur]'),[Math.max(15,full-25),Math.max(0,dur-loss)]);
  assert.equal(g('P.hp'),g('Math.ceil(P.maxHp*0.5)'));
  tab.set('eiheiji_vs_beasts_v010',oldBackup);
  assert.equal(g('readSave().chapter2.progress.p3f.encounter'),'ready');
  assert.equal(tab.size,0);
  // 再建・修理で消費した素材と回復量を追う。
  at('left'); assert.equal(g("p3fRepair('left')"),true);
  at('tower');
  g("prog.p3c.sumie.done=1;prog.p3c.rio.done=1;prog.p3c.job.sumie='b:garage';prog.p3c.job.rio='w:farm';prog.f10.tod=300");
  g("p3cFac().garage.dl={...P3C_FAC.garage.cost};p3cFac().farm.done=1;p3cFac().farm.h=P3C_FAC.farm.hours;prog.p3c.admissions={sumie:1,rio:1}");
  const residentState=()=>json('[prog.p3c.admissions,prog.p3c.job,prog.p3c.fac,prog.p3c.out,prog.p3c.acc]');
  const residents=residentState();
  boardAtTower();
  g("window.mainRaid=p3fBattle;p3fTick(2);p3cResVis();p3cWorkTick(P3B.hour)");
  assert(g("p3fBattle===mainRaid&&p3fBattle.main"));
  g("truckExit(true);p3fTick(0)");
  assert.equal(heavySpeed(),1);
  assert.deepEqual(residentState(),residents);
  assert.equal(g("p3cWhere('sumie')"),null);
  assert.equal(g("p3cWhere('rio')"),null);
  assert.match(g("barkEls.get(P3F_SITE.tower).d.textContent"),/西と北東.*住民は本部の中へ/);
  assert.match(g("$('banner').textContent"),/第1波.*(半鐘|見張りの声)/);
  assert.doesNotMatch(g("$('banner').textContent"),/西と北東|本部の中へ/);
  assert.equal(g("szOrd()"),'follow');
  const guard=json('[szSave().wx,szSave().wz]');
  assert.equal(g("szSave().order"),'wait');
  g("SZ.region='komyoji'");
  assert.equal(g("szOrd()"),'wait');
  g("SZ.region=REG.cur");
  g("const scout=p3fBattle.members[0];scout.x=SZ.x;scout.z=SZ.z+1;SZ.rot=0;szCombat(0.05)");
  assert.equal(g("SZ.fight&&SZ.tgt===p3fBattle.members[0]"),true);
  g("szDown();");
  assert.equal(g("SZ.down&&SZ.order==='wait'"),true);
  fill();
  assert.deepEqual(json("p3fBattle.members.map(e=>e.p3fSide)"),['left','left','right']);
  // 同じ見張りへの追撃は蹴り1回につき1発。罠は消費せず、臭いは隙を作らない。
  assert.deepEqual(json(`(()=>{
    const e=p3fBattle.members[0], now=S.time, move={mv:{poise:0},kb:0};
    const hit=(d,kind,info)=>{const hp=e.hp; damageEnemy(e,d,kind,0,info); return hp-e.hp;};
    const kick=()=>hit(1,'light',{...move,sz:1,source:'sz'});
    const swing=()=>hit(5,'light',move);
    e.hp+=50;
    const hits=[swing(),kick(),hit(1,'heavy',{kb:0}),hit(5,'trap',{...move,source:'spike'}),swing(),swing()];
    kick(); hits.push(hit(1,'smell',{sz:1,dot:1}),swing());
    S.time+=0.1; kick(); S.time+=2.01;
    hits.push(hit(1,'smell',{sz:1,dot:1}),swing());
    S.time=now;
    return hits;
  })()`),[5,1,1,5,7,5,1,7,1,5]);
  g("killEnemy(p3fBattle.members[0]);p3fState().fight.gate-=6");
  const partial=json('p3fState().fight');
  boardAtTower();g("P.x=TRUCK.x+=100;p3fTick(0);truckExit(true)");
  assert.equal(g("p3fBattle"),null); checkFxStopped();
  assert.equal(heavySpeed(),g('P3B.carry.slow'));
  assert.equal(g('saveGame()'),true);
  await continueAtArrival();
  assert.equal(fieldCount(),0);
  // 到着地点では平常勤務。前庭に戻った瞬間の工期と生産の端数を基準にする。
  const resumedResidents=residentState();
  assert.deepEqual(resumedResidents.slice(0,2),residents.slice(0,2));
  at('tower');g('p3fTick(0)'); fill();
  assert.equal(snapshot().suzuki.order,'wait');
  assert.deepEqual(json('[szOrd(),SZ.order,SZ.region,SZ.down,SZ.wx,SZ.wz]'),['follow','wait','kamishihi',true,...guard]);
  assert.deepEqual(json('p3fState().fight'),partial);
  assert.deepEqual(json("p3fBattle.members.map(e=>e.p3fSlot)"),[1,2]);
  assert.equal(fieldCount(),2);
  assert.equal(g("stats.kills"),7);
  g("p3fBattle.members.forEach(e=>killEnemy(e));p3fTick(14)");
  assert.equal(g("p3fState().fight.wave"),0);
  assert.match(g("$('toasts').textContent"),/本部の住民から.*柵/);
  assert.match(g('p3fStatus()'),/次の波まで 1秒/);
  assert.equal(g("f31Scene()"),'night');
  g("p3fTick(1)");
  assert.equal(first(snapshot()).fight.wave,1);
  assert.match(g("$('banner').textContent"),/第2波/);
  assert.equal(g('p3fFx.bellGap'),0.68);
  // 模型待ちも1枠。同じ波を再開した後の古い非同期通知は個体を生成しない。
  g("window.assets=mutantAssets;window.loadModel=mutantLoad;window.pendingModels=[];mutantAssets=()=>null;mutantLoad=()=>new Promise(r=>pendingModels.push(r))");
  fill();
  assert.equal(g("pendingModels.length===1&&p3fBattle.loading&&raidAlive(p3fBattle.ids)===3"),true);
  reload(); fill();
  assert.equal(g("pendingModels.length===2&&p3fBattle.loading&&raidAlive(p3fBattle.ids)===3"),true);
  g("pendingModels[0](true)");
  await Promise.resolve(); await Promise.resolve();
  fill();
  assert.equal(g("p3fBattle.loading&&p3fBattle.members.length===3&&pendingModels.length===2"),true);
  g("pendingModels[1](false)");
  await Promise.resolve(); await Promise.resolve();
  assert.equal(g("p3fBattle.blocked&&!p3fBattle.loading"),true);
  g("mutantAssets=assets;mutantLoad=loadModel"); resumeAtTower();
  fill();
  assert.equal(g("p3fBattle.members.length"),4);
  assert.equal(g("new Set(p3fBattle.members.map(e=>e.p3fSlot)).size"),4);
  assert.equal(g("p3fBattle.members[3].hp"),g('ET.mutant.hp'));
  // 迎撃者が西にいる場合、北東の変異猿は柵から台を経て入口まで進める。
  at('left');
  const beforeTower=g('p3fState().damage.tower'), beforeGate=g('p3fState().fight.gate');
  g("const e=p3fBattle.members[3],gate=p3fState().fight.gate;for(let i=0;i<1400&&p3fState().fight.gate===gate;i++){e.st+=0.05;p3fEnemy(e,0.05)}");
  assert.equal(g('p3fState().damage.tower'),Math.min(100,beforeTower+32));
  assert.equal(g('p3fState().fight.gate'),beforeGate-17);
  // 本隊の罠で致死打。失敗で両方を戻し、成功の書込み1回だけで撃破も残す。
  at('trap');assert(g("p3fRepair('trap')"));
  g("window.snared=p3fBattle.members[3];Object.assign(snared,{hp:1,x:P.x,z:P.z,state:'idle'})");
  reject();g("p3fEnemy(snared,0.05)");
  assert(g("snared.hp===1&&snared.state==='idle'&&p3fState().trap==='armed'&&!p3fState().fight.kills[snared.p3fSlot]"));
  assert.equal(first(snapshot()).trap,'armed');
  restore();at('tower');resumeAtTower();
  g("window.trapWrites=[];const put=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===SAVE_KEY) trapWrites.push(JSON.parse(v).chapter2.progress.p3f);return put.call(this,k,v)};p3fEnemy(snared,0.05);Storage.prototype.setItem=put");
  assert(g("trapWrites.length===1&&trapWrites[0].trap==='sprung'&&trapWrites[0].fight.kills[snared.p3fSlot].type==='mutant'"));
  g("applySave(readSave());S.mode='playing';p3fTick(0)");fill();
  assert.deepEqual(json("p3fBattle.members.map(e=>e.p3fSlot)"),[3,4,5]);
  g("p3fBattle.called=true;p3fBattle.members.forEach(e=>killEnemy(e));p3fTick(6)");
  assert.equal(g('p3fState().fight.wave'),1);assert.match(g('p3fStatus()'),/次の波まで 1秒/);
  g("p3fTick(1)");
  assert.equal(first(snapshot()).fight.wave,2);
  assert.match(g("$('banner').textContent"),/最終・第3波.*変異猿2体/);
  assert(g("$('banner').classList.contains('p3fFinal')&&f31Scene()==='boss'&&p3fFx.bellGap===0.43"));
  g("window.preBellWear=p3fState().damage.tower;p3fState().damage.tower=0;p3cDefenseVis();fxLog.length=0;p3fWarn(p3fState());p3fTick(0.42)");
  assert.equal(g("fxLog.filter(a=>a[1]==='bell').length"),1);
  g("p3fTick(0.02);p3fTick(0.44);p3fTick(0.44)");
  assert.equal(g("fxLog.filter(a=>a[1]==='bell').length"),4);
  g('p3fState().damage.tower=preBellWear;p3cDefenseVis()');
  fill(); assert.equal(fieldCount(),4);
  assert.deepEqual(json('p3fBattle.members.map(e=>[e.p3fRole,e.p3fSide])'),
    [['watch','right'],['monkey','left'],['mutant','right'],['mutant','left']]);
  // 77回目の終盤セーブ。撃破済みの通常猿を再生成せず、毛皮・肉と経験値を元の種類で扱う。
  const legacy=json("({...p3fState(),fight:{...p3fState().fight,kills:p3fState().fight.kills.slice()}})");
  legacy.fight.kills[9]={type:'monkey',hide:2,meat:true,scales:0};
  const current=json('p3fState()');
  g(`p3fCleanup();prog.chapter2.progress.p3f=p3fLoad(${JSON.stringify(legacy)});p3fTick(0)`);
  fill();
  assert.match(g("$('banner').textContent"),/変異猿1体/);
  assert.match(g("barkEls.get(P3F_SITE.tower).d.textContent"),/西と北東/);
  assert.doesNotMatch(g("barkEls.get(P3F_SITE.tower).d.textContent"),/本部の中へ/);
  assert.deepEqual(json('p3fState().fight.kills[9]'),legacy.fight.kills[9]);
  assert.deepEqual(json('p3fBattle.members.map(e=>e.p3fSlot)'),[7,8,10]);
  g(`p3fCleanup();prog.chapter2.progress.p3f=p3fLoad(${JSON.stringify(current)});p3fTick(0)`);
  fill();
  const damage=json('p3fState().damage');
  const rewards=json('[inv.hide,inv.mutScale,inv.meat,stats.kills,prog.exp]');
  g("window.finalBattle=p3fBattle; p3fBattle.members.forEach(e=>killEnemy(e))");
  const meat=g('p3fState().fight.kills.filter(k=>k.meat).length');
  const exp=g('Math.min(XP.lv[XP.max-1],prog.exp+8*XP.kill.monkey+3*XP.kill.mutant)');
  reject();g("p3fTick(0)");
  assert.deepEqual(json('[inv.hide,inv.mutScale,inv.meat,stats.kills,prog.exp]'),rewards);
  assert.equal(g("p3fState().step"),'main');
  restore();resumeAtTower();g("p3fTick(0)");
  assert.equal(first(snapshot()).step,'postwar');
  assert.equal(g("p3fVictory(finalBattle)"),false);
  assert(g("fxLog.some(a=>a[0]==='cry'&&a[3]===true)&&fxLog.some(a=>a[1]==='win')"));
  assert.match(g("$('banner').textContent"),/撤退.*防衛成功/);
  assert(g("p3fFx.strikes===0&&f31Scene()==='clear'&&!!p3fResidentWalk('sumie')"));
  g("window.runner=p3fFx.runner.g;window.rx=runner.position.x;p3fTick(0.3)");
  assert(g("runner.position.x<rx&&S.mode==='playing'&&!p3fBattle"));
  g("p3fTick(3)"); checkFxStopped();
  assert.equal(g("runner.parent"),null);
  assert(g("$('banner').classList.contains('p3fNotice')&&!$('banner').classList.contains('show')"));
  const notice=html.match(/#banner\.p3fNotice\{([^}]+)\}/)[1];
  for(const prop of ['safe-area-inset-left','safe-area-inset-right','max-width:calc','white-space:normal','overflow-wrap:anywhere']) assert(notice.includes(prop));

  assert.equal(fieldCount(),0);
  assert.equal(g("stats.kills"),18);
  assert.equal(g("inv.hide"),rewards[0]+17);
  assert.equal(g("inv.mutScale"),rewards[1]+3*g("MUT.killDrop"));
  assert.equal(g("inv.meat"),rewards[2]+meat);
  assert.equal(g("prog.exp"),exp);
  assert.deepEqual(json('p3fState().damage'),damage);
  assert.equal(g("p3fState().trap"),'sprung');
  assert.equal(g("szOrd()"),'wait');
  assert.equal(g("SZ.down"),true);
  assert.deepEqual(residentState(),resumedResidents);
  assert.equal(g("!!p3cWhere('sumie')&&!!p3cWhere('rio')"),true);
  g("p3cWorkTick(P3B.hour)");
  assert.equal(g("p3cFac().garage.h"),resumedResidents[2].garage.h+1);
  assert.equal(g("prog.p3c.acc.farm"),resumedResidents[4].farm+g('P3C_WORK.farm.veg'));
  const won=json('[inv.hide,inv.mutScale,inv.meat,stats.kills,prog.exp]');
  assert.equal(g("saveGame()"),true); await continueAtArrival();
  at('tower');fill();
  assert.equal(fieldCount(),0);
  assert.equal(g("p3fState().step"),'postwar');
  assert.deepEqual(json('[szOrd(),SZ.region,SZ.down,SZ.wx,SZ.wz]'),['wait','kamishihi',true,...guard]);
  assert.deepEqual(json('[inv.hide,inv.mutScale,inv.meat,stats.kills,prog.exp]'),won);
  for(const fight of [null,{wave:Infinity,gate:-2,kills:'?'},{wave:2,gate:130,kills:[{hide:10000,meat:1}]}]){
    assert.deepEqual(json(`p3fLoad({step:'main',encounter:'ready',fight:${JSON.stringify(fight)}}).fight`),
      {wave:0,gate:120,kills:Array(11).fill(null)});
  }
  assert.equal(g("p3fLoad({step:'postwar',encounter:'ready',fight:{wave:2}}).encounter"),'none');
  // 工程4の勝利データ。Lv2・未強化のまま撤退後の各段階を進める。
  const counterPages=()=>json("journalRecords().filter(r=>r.title==='反撃の準備')");
  const stage=()=>first(snapshot()).step;
  const readLine=()=>g("nextDialog()");
  const display=()=>json("[$('dlgName').textContent,$('dlgText').textContent]");
  async function enterReportHall(){
    await g("const d=P3A.doors.find(d=>d.id==='hq'); P.x=d.x;P.z=d.z; const l=[];p3bOutside(l); l.find(a=>a.label==='拠点本部に入る').act()");
    assert.equal(g("P3A.inside&&P3A.inId==='hq'"),true);
    g('P.x=P3F_HALL.x; P.z=P3F_HALL.z');
  }
  function checkGuide(pattern){
    assert.match(g('objective()[0]'),pattern);
    assert.equal(g("journalRecords().find(r=>r.id==='base:defense').text"),g('p3fStatus()'));
    g("openMap();sizeMap();drawMap()");
    assert.equal(page.el('mapObj').textContent,g('objective()[0]'));
    g("closeOverlay()");
  }
  assert.equal(g("p3cLevel()"),2);
  assert.deepEqual(json("p3fState().reinforced"),{left:false,right:false});
  checkGuide(/見張り台.*無事/);
  assert.deepEqual(counterPages(),[]);
  assert.equal(g('p3fReport()'),false);
  assert(g('p3fAfterTalk()'));
  assert.match(display()[1],/みんな無事.*柵や台/);
  reject();readLine();
  assert.equal(stage(),'postwar');
  assert.equal(g('p3fState().step'),'postwar');
  restore();assert(g('p3fAfterTalk()'));readLine();
  assert.equal(stage(),'report');
  checkGuide(/本部入口ホール.*報告/);
  assert.equal(g("objective()[1]===P3A.doors.find(d=>d.id==='hq')"),true);
  assert.equal(g('p3fCanReport(p3fState())||p3fAfterTalk()'),false);
  await enterReportHall();
  assert.match(g('interactables().label'),/戦後の報告/);
  assert(g('interactables().act()'));
  assert.match(display()[1],/西も北東も/);
  readLine();assert.equal(stage(),'council');
  assert.equal(display()[0],'澄江'); // 転倒したスズキの指示と位置は変えない。
  const midway=saved.get('eiheiji_vs_beasts_v010');
  for(const [setup,name] of [["SZ.joined=false",'澄江'],["SZ.region='komyoji'",'澄江'],["szJoin();SZ.x=P.x;SZ.z=P.z",'スズキ']]){
    saved.set('eiheiji_vs_beasts_v010',midway);
    await continueAtArrival();
    g(setup); await enterReportHall();
    assert.equal(g('p3fState().step'),'council');
    assert.match(g('interactables().label'),/話を続ける/);
    assert(g('interactables().act()'));assert.equal(display()[0],name);
    readLine();assert.equal(stage(),'pledge');
    assert.deepEqual(counterPages(),[]);
    assert.equal(display()[0],'主人公');
  }
  await continueAtArrival();await enterReportHall();
  assert(g('p3fAfterTalk()'));assert.match(display()[1],/次は反撃/);
  reject();readLine();assert.deepEqual(counterPages(),[]);assert.equal(stage(),'pledge');
  restore();assert(g('p3fAfterTalk()'));readLine();
  assert.equal(stage(),'counter');assert.equal(counterPages().length,1);
  assert.equal(g('p3fAfterTalk()'),false);
  await continueAtArrival();
  assert.equal(counterPages().length,1);checkGuide(/反撃の準備/);
  assert.deepEqual(json('[inv.hide,inv.mutScale,inv.meat,stats.kills,prog.exp]'),won);
  assert.deepEqual(json('p3fState().damage'),damage);
  assert.equal(g("p3fState().trap"),'sprung');

  // 左柵だけを強化。納入元をまたぐ書込失敗と二重押しも調べる。
  at('left');
  g("prog.p3.rep.storage=[1,1,1];inv.wood=1;inv.steel=0;prog.stash.kami.wood=1;TRUCK.x=P.x;TRUCK.z=P.z;trk().region=REG.cur;trk().repaired=true;trk().bed.mats.steel=1");
  const steel=()=>g("p3fRepair('left',false,true)");
  g("p3cFac().works.done=1");assert.equal(steel(),false);
  g("prog.p3c.lv=3;p3cFac().works.done=0");assert.equal(steel(),false);
  g("p3cFac().works.done=1;TRUCK.x+=13");assert.equal(steel(),false);
  const stockState=()=>json('[inv.wood,prog.stash.kami,trk().bed.mats,p3fState()]');
  g("TRUCK.x=P.x;delete prog.stash.kami.wood");
  const short=stockState();assert.equal(steel(),false);assert.deepEqual(stockState(),short);
  g("prog.stash.kami.wood=1");const unspent=stockState(), stored=saved.get('eiheiji_vs_beasts_v010');
  reject();assert.equal(steel(),false);assert.deepEqual(stockState(),unspent);assert.equal(saved.get('eiheiji_vs_beasts_v010'),stored);
  restore();assert(steel());assert.equal(steel(),false);
  assert.deepEqual(json('[inv.wood,prog.stash.kami.wood||0,trk().bed.mats.steel||0]'),[0,0,0]);
  assert.deepEqual(json('p3fState().damage'),damage);
  assert.deepEqual(first(snapshot()).reinforced,{left:true,right:false});
  g("p3fState().damage={left:0,right:0,tower:0};p3fHurtSite('left');p3fHurtSite('right');p3fHurtSite('tower')");
  await continueAtArrival();
  assert.deepEqual(json('p3fState().damage'),{left:18.75,right:25,tower:25});
  assert.deepEqual(json('p3fState().reinforced'),{left:true,right:false});
  assert(g("p3fHurtSite('left')"));assert.equal(g('p3fState().damage.left'),37.5);
  at('tower');assert.equal(g("p3fRepair('tower',false,true)"),false);
  await enterReportHall();
  g("inv.wood=2;inv.steel=1;p3cOpenMgmt();MG.tab='fac';MG.sel='defense';MG.det=true;p3cRenderMgmt()");
  const managementButton=[...page.el('mgmtDet').querySelectorAll('button')].find(btn=>btn.textContent.includes('右柵')&&btn.textContent.includes('鋼材で強化'));
  assert(managementButton);
  managementButton.onclick();
  assert.deepEqual(first(snapshot()).reinforced,{left:true,right:true});
  assert.deepEqual(json('[inv.wood,inv.steel]'),[0,0]);
  g("closeOverlay()");await g("p3aExit()");at('tower');
  for(const step of ['postwar','report','council','pledge','counter']) assert.equal(json(`p3fLoad({step:'${step}'})`).step,step);
  for(const invalid of [0,-1,1.5,'2',Number.MAX_SAFE_INTEGER+1]){
    assert.deepEqual(json(`p3fLoad({step:'?',repeats:${JSON.stringify(invalid)}})`),normal);
  }
  assert.equal(g("p3fLoad({step:'?',repeats:3,encounter:'retry'}).encounter"),'retry');
  g("const d=readSave();Object.assign(d.chapter2.progress.p3f,{step:'?',repeats:3});applySave(d);S.mode='playing'");
  assert.equal(g('p3fState().step'),'counter');
  assert.equal(counterPages().length,1);
  assert.equal(g('p3fReport()'),true);
  // 通常の5候補を停車車両と獣で塞ぐ。道全体の閉塞中は毎フレーム検索しない。
  g(`const [[ax,az],[bx,bz]]=P3F_ROUTE.right, len=dist(ax,az,bx,bz);
    const along=d=>[ax+d*(bx-ax)/len,az+d*(bz-az)/len];
    [TRUCK.x,TRUCK.z]=along(2);trk().repaired=true;trk().region='kamishihi';
    window.blockers=[5,7,9].map(d=>spawnEnemy('boar',...along(d),'field'));
    window.walk=szWalkable;window.probes=0;szWalkable=()=>{probes++;return false};
    p3bAdvance(1);p3fTick(0)`);
  const probes=g('probes');
  assert(probes>0);assert.equal(g('p3fBattle.cursor'),0);
  g("for(let i=0;i<10;i++)p3fTick(0.05)");
  assert.equal(g('probes'),probes);
  g("szWalkable=walk;p3fTick(KFA.reinfGap)");
  assert(g("p3fBattle.cursor===1&&p3fBattle.members[0].z<P3F_ROUTE.right[0][1]"));
  g("for(let i=0;i<40;i++)p3fTick(1);p3fBattle.members.forEach(e=>killEnemy(e));p3fTick(0)");
  assert.equal(snapshot().chapter2.progress.p3f.repeats,4);
  assert.equal(g('p3fState().step'),'counter');
  assert.equal(counterPages().length,1);
  g("window.oldDefense=P3C.defG");
  await travel('komyoji');
  assert.equal(g("P3C.defG"),null);
  g("p3cDefenseVis();updateCamera(0.05)");
  await travel();assert(g("P3C.defG&&P3C.defG!==oldDefense"));
  at('tower');g('updateCamera(0.05)');assert.equal(g('P3C.defG.cover.visible'),false);
  // 幅8mの同一区画。実ジオメトリの板数・色・開口を操作の前後と再開後で照合する。
  g("const s=p3fState();s.damage.left=0;s.reinforced.left=false;delete s.patched;p3cDefenseVis();inv.wood=10;inv.rope=2;inv.steel=1");
  const look=()=>json("(()=>{const m=P3C.defG.sections.left;return [m.userData.look,m.geometry.index.count/3,Array.from(m.geometry.attributes.color.array)]})()");
  const sound=look();assert.equal(sound[1],314);
  at('left');assert(g("p3fHurtSite('left')"));assert.equal(look()[1],284);
  const blocked=()=>g("const {x,z}=P3F_SITE.left;resolve({x,z,r:ET.monkey.r},true,true)?.tag==='p3fFence'");
  assert(blocked());
  for(let i=0;i<3;i++) assert(g("p3fHurtSite('left')"));
  assert.equal(look()[1],92);assert.equal(blocked(),false);
  assert(g("fxLog.at(-1)[1]==='break'&&parts.filter(p=>p.owner===p3fFx&&p.life>0).length>=9"));
  g('p3fTick(0.05)');assert.notEqual(g('P3C.defG.sections.left.position.x'),0);
  assert(g("p3fRepair('left')"));const fresh=look();assert(blocked());
  assert.equal(fresh[1],sound[1]);assert.notDeepEqual(fresh[2],sound[2]);
  await continueAtArrival();assert.deepEqual(look(),fresh);
  at('left');assert(g("p3fRepair('left',false,true)"));const steelLook=look();
  assert.equal(steelLook[1],744);assert(g("p3fHurtSite('left')"));
  const wornSteel=look();assert.equal(wornSteel[1],714);
  await continueAtArrival();assert.deepEqual(look(),wornSteel);assert(blocked());
  at('tower');g("p3fApproach('left',P.x,P.z);p3fWarn(p3fState())");
  await travel('komyoji');checkFxStopped();
  await travel();at('tower');
  g("p3fWarn(p3fState());p3fImpact('left',5,false);window.fx83=p3fFx;window.enter83=p3aEnter(P3A.doors.find(d=>d.id==='hq'))");
  assert(g("P3A.busy&&!P3A.inside&&fx83.strikes>0"));checkFxStopped();
  await g('enter83');assert(g('P3A.inside'));
  const quiet=g('fxLog.length');g('p3fTick(20)');
  assert.equal(g('fxLog.length'),quiet);
  console.log('合格　準備末期の鳴き声・方向・半鐘の間隔・各波の音と通知・操作と戦闘・破損・入口警告・撤退・後始末・工程6の7件・鋼材強化・戦後報告・反撃の記録帳・小襲撃・本隊2経路3波・生成待ちを含む上限4・2種類の敗北と再起・損傷・途中再開・一度の報酬と後始末');
}
run().catch(err=>{console.error(err);process.exitCode=1;});
