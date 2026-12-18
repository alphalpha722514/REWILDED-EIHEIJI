#!/usr/bin/env python3
"""PA-R Phase N2（2026-12-15）：第二段攻撃「返し」の研究の確かめ。画面のない Chromium（SwiftShader）。実機ではない。
使い方：source tools/qa/setup.sh; python3 tests/par-n2-browser.py
確かめること：
1. 本編（index.html）の既定は今の2段目のまま（PAR_N2 v:0・link 'A'）。研究の案は無断で採用していない。
2. 研究版 previews/par-n2/：既定は D 比較基準（v12）、主なボタンは D と L1。保存のキーと開発者用の比較も確認する。
3. 研究版の各案（v 1〜3）で、1段目→2段目を早押し・遅押しした時：鉈は体の右手のまま（KI-02 の N2 の範囲）・鞘が跳ばない・
   2段目の当たりの判定（swingPts）とダメージ・始まる時刻・終わる時刻が、今の2段目（v:0）と同じ（性能を変えていない）。
4. つなぎ B は 1段目の connect（0.20秒）まで待って2段目へ（予約は捨てない）。つなぎ C は今と同じ時刻。どれも1段目・2段目の命中は1回ずつ。
5. 20Hz でも同じ（右手のまま・命中1回ずつ）。2段目の後は PA-R の構えへ戻る（右手）。ページエラー 0。
2026-12-16（N2-W）：研究版の既定は C重量改良版（C-W1：v6・つなぎ B 0.18秒・fx 4・gh 2・snd 2・hol 1）。主なボタンは C重量原版／C重量改良版、
ほかは閉じた開発者用の比較。C 原版（P2_SET[3]）は総監督が選んだ時から1文字も変わっていない（下の C0_JSON）。鞘の逃がし（hol）は C-W1 だけ・攻撃の後に戻る。
"""
import asyncio, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'par101'))
from gamepage import ARGS, start, ev, router
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
results = []
# 2026-12-16（N2-W）：総監督が実機で選んだ C 重量（c237b61 の P2_SET[3]）の JSON。C 原版の保存の確かめ
SHJ_LIMIT = 0.02  # 2026-12-16（N2-W）：鞘の1コマの動きの上限（腰の局所 m）。b40554e の前は攻撃の終わりのコマで約 0.03
C0_JSON = '{"name":"C 重量","swingN":[0.5,-1,0],"plan":{"L":[{"t":[0.03,0.14],"dz":0.06,"dx":-0.04,"h":0.07}],"R":[{"t":[0.2,0.34],"dz":-0.1,"dx":0,"h":0.04}],"settle":[0.4,0.58]},"K":{"pelZ":[[0,0],[0.06,0.05],[0.14,0.26],[0.2,0.36],[0.3,0.4],[0.45,0.37],[0.62,0.35]],"pelX":[[0,0.03],[0.08,0.06],[0.14,0.04],[0.2,-0.04],[0.3,-0.06],[0.45,-0.02],[0.62,0]],"pelY":[[0,-0.12],[0.06,-0.06],[0.12,-0.04],[0.18,-0.16],[0.26,-0.18],[0.4,-0.1],[0.62,0]],"pelYaw":[[0,24],[0.08,40],[0.125,36],[0.17,-6],[0.22,-36],[0.32,-34],[0.46,-12],[0.62,0]],"pelPit":[[0,8],[0.1,2],[0.18,12],[0.3,10],[0.48,3],[0.62,0]],"pelRol":[[0,4],[0.1,6],[0.18,-6],[0.3,-6],[0.48,-2],[0.62,0]],"chYaw":[[0,22],[0.08,36],[0.12,34],[0.165,-4],[0.21,-38],[0.3,-32],[0.44,-12],[0.58,0]],"chPit":[[0,4],[0.1,-6],[0.17,10],[0.26,12],[0.46,3],[0.6,0]],"chRol":[[0,-10],[0.1,-12],[0.17,6],[0.26,12],[0.46,3],[0.6,0]],"frX":[[0,35],[0.1,30],[0.17,-15],[0.26,-24],[0.45,-8],[0.6,0]],"frZ":[[0,30],[0.1,26],[0.17,12],[0.26,18],[0.45,6],[0.6,0]],"frE":[[0,-30],[0.1,-28],[0.17,-32],[0.26,-40],[0.45,-14],[0.6,0]],"hand":[[0.05,[0.4,1.1,0]],[0.1,[0.36,1.32,0.02]],[0.125,[0.3,1.36,0.14]],[0.15,[0.16,1.2,0.42]],[0.1667,[-0.02,1.05,0.56]],[0.183,[-0.2,0.94,0.54]],[0.2,[-0.36,0.86,0.42]],[0.24,[-0.48,0.78,0.28]],[0.32,[-0.5,0.74,0.22]],[0.42,[-0.4,0.82,0.24]]],"bladeAz":[[0.05,165],[0.1,150],[0.125,130],[0.15,60],[0.1667,5],[0.183,-45],[0.2,-90],[0.24,-120],[0.32,-128],[0.42,-110]],"bladeEl":[[0.05,10],[0.1,35],[0.125,40],[0.15,14],[0.1667,-6],[0.183,-18],[0.2,-26],[0.24,-32],[0.32,-36],[0.42,-24]],"pole":[[0,[0,-0.8,0.5]],[0.1,[0.5,-0.4,-0.3]],[0.15,[0.1,-0.9,0.2]],[0.2,[-0.6,-0.6,0.2]],[0.32,[-0.8,-0.3,-0.3]],[0.6,[-0.7,-0.4,-0.55]]]}}'


def check(ok, msg):
    if not ok:
        raise AssertionError(msg)
    results.append(msg); print('ok', msg, flush=True)


RUN = r"""((c)=>{
  const dt=1/c.hz; F11.hold=true; S.hitstop=0; S.slowmo=0; PAR_N2.v=c.v; PAR_N2.link=c.link; PAR_N2.connect=c.connect||.18; PAR_N2.snd=c.snd||0; PAR_N2.fx=c.fx??2;
  const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead');
  for(const o of enemies) if(o!==e&&o.mode==='duel'&&!o.removed){ o.x=P.x-30; setState(o,'stun'); o.stunT=999; }
  e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999; e.pk=0; if(e.h36){ e.h36.x=0; e.h36.z=0; }
  P.atk=null; P.buffer=null; P.dodge=null; P.st=100; P.lastMv=null; P.lastMvEnd=-9; P.stagger=0; joy.id=null; joy.x=0; joy.y=0; if(P.weapon&&WEAPONS[P.weapon]&&WEAPONS[P.weapon].maxDur) P.dur=WEAPONS[P.weapon].maxDur; /* 2026-12-17：案が増えて攻撃の数が多くなり、途中で刃こぼれしてダメージが下がった（テストの作りの問題） */ if(!window.__P0) window.__P0=[P.x,P.z]; P.x=__P0[0]; P.z=__P0[1]; P.vx=P.vz=0; P.facing=-Math.PI/2; // 毎回同じ所・同じ向きから
  const place=()=>{ e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; };
  place(); for(let i=0;i<60;i++){ f11Sim(1/60); place(); }
  let T=0; const log=[], dmg=damageEnemy; damageEnemy=function(en,d,...r){ if(en===e) log.push({id:P.atk?P.atk.id:null,d:+(+d).toFixed(3),T:+T.toFixed(4)}); return dmg.call(this,en,d,...r); };
  const seq=[], hands=new Set(), sw=[]; let shJump=0, last=null;
  try{
    tryAttack('light',P.facing); let pressed=false;
    for(let i=0;i<Math.round(1.3*c.hz);i++){
      if(!pressed&&T>=c.press-1e-9){ pressed=true; tryAttack('light',P.facing); }
      f11Sim(dt); T+=dt; place();
      const id=P.atk?P.atk.id:null; if(!seq.length||seq[seq.length-1][0]!==id) seq.push([id,+T.toFixed(4)]);
      if(P.atk) hands.add(weaponPivot.parent===pm.armL.userData.hand?'R':'L');
      if(P.atk&&P.atk.id==='N2'){ const s=swingPts(P.atk,P.atk.t); sw.push([+P.atk.t.toFixed(4),...s[1].toArray(),...s[2].toArray()].map(v=>+v.toFixed(3))); }
      if(typeof HOL!=='undefined'&&HOL.hip&&HOL.hip.visible){ HOL.hip.updateMatrixWorld(true); const p=new THREE.Vector3(); HOL.hip.getWorldPosition(p); pm.body.worldToLocal(p); if(last) shJump=Math.max(shJump,p.distanceTo(last)); last=p; }
    }
  } finally { damageEnemy=dmg; }
  const n2=seq.find(s=>s[0]==='N2'), k=n2?seq.indexOf(n2):-1;
  return {seq,hands:[...hands],log,n2start:n2?n2[1]:null,n2end:k>=0&&seq[k+1]?seq[k+1][1]:null,shJump:+shJump.toFixed(3),sw,par93:!!pm.par93,handEnd:weaponPivot.parent===pm.armL.userData.hand?'R':'L'};
})"""


# §11. N2-L。毎回同じ条件で進め、候補の左腕だけを比較対象の骨から外す。
L1_CASES = [
    {'dts': [1 / hz], 'press': press, 'far': far, 'turn': far}
    for hz in (20, 30, 60, 120, 144, 240)
    for press, far in ((.10, False), (.30, True))
] + [
    {'dts': dts, 'press': .10, 'far': far, 'turn': False}
    for dts in ([1 / 144, 1 / 144, 1 / 50], [1 / 60, 1 / 25])
    for far in (False, True)
]

L1_TEST = r"""(()=>{
  F11.hold=true;
  const start=[P.x,P.z,P.facing], e=enemies.find(o=>o.mode==='duel'&&!o.removed);
  const names=['armR','foreR','handR'];
  const q=o=>o.getWorldQuaternion(new THREE.Quaternion()).toArray();
  const p=o=>o.getWorldPosition(new THREE.Vector3()).toArray();
  const left=()=>names.map(name=>pm.body.getObjectByName(name));
  const lp=()=>left().map(o=>[...p(o),...q(o)]);
  const reset=(v,opt={})=>{
    Object.assign(PAR_N2,{v,link:'B',connect:.18,fx:4,gh:2,snd:2,hol:1});
    PAR.on=opt.on??true; P.weapon=opt.weapon??'nata2'; refreshWeaponMesh();
    if(pm.par93) parLeave(pm.par93);
    resetCombat(); P.stagger=0; P.dodgeCD=0; P.iframe=false; P.dead=false; P.moveMag=P.readyK=0;
    P.hp=P.maxHp||100; P.dur=WEAPONS[P.weapon].maxDur; P.full=100; P.kx=P.kz=P.lvx48=P.lvz48=P.vx=P.vz=P.walk=0;
    [P.x,P.z,P.facing]=start; S.time=1; S.hitstop=S.slowmo=S.shake=0;
    keys.clear(); mouse.active=false; joy.id=null;
    Object.assign(cam,{atkK:0,atkP:0,atkHold:0,atkL:1,manualT:0,inYaw:null,curDist:1,rel:null,fov:CAM.fov});
    setCam(start[2]);
    for(const o of enemies) if(o!==e&&!o.removed){ o.x=P.x-60; setState(o,'stun'); o.stunT=999; }
    e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999;
    const d=opt.far?9:1.9;
    const place=()=>{ e.x=P.x+Math.sin(start[2])*d; e.z=P.z+Math.cos(start[2])*d;
      e.kx=e.kz=e.pk=0; if(e.h36) e.h36.x=e.h36.z=0; };
    for(let i=0;i<46;i++){ place(); f11Sim(1/60); updateCamera(1/60); }
    return place;
  };
  const diagnostics=()=>({...PAR_N2_FREEL_STAT});
  const into=(t=.13,kind='light')=>{
    tryAttack(kind,start[2]); let second=false;
    for(let i=0;i<220;i++){
      const a=P.atk;
      if(a?.id==='N2'&&a.t*a.sp>=t) return a;
      if(a?.id==='N1'&&a.t>=.10&&!second){ second=true; tryAttack('light',start[2]); }
      f11Sim(1/144);
    }
    return null;
  };
  function pair(v,c){
    let seed=21313, rngCalls=0, fxCalls=0;
    const draw=()=>{ seed=(Math.imul(seed,1664525)+1013904223)>>>0; return seed/4294967296; };
    const random=Math.random; Math.random=()=>{ rngCalls++; return draw(); };
    const fxSeed={n:12345};
    window.__n2lFx=()=>{ fxCalls++; fxSeed.n=(Math.imul(fxSeed.n,1664525)+1013904223)>>>0; return fxSeed.n/4294967296; };
    const mark=slashF2Hit, dmg=damageEnemy, snd=sfx, heavy=NATA_SND.C2h.hit;
    const events=[], rows=[], quats=[], coverage={cross:false,held:0,holdMove:0,end:false,guard:false,tail:false,after:false,n2:0,turned:false};
    let elapsed=0;
    slashF2Hit=function(enemy,dir){ events.push(['mark',P.atk?.id,...dir.toArray()]); return mark.apply(this,arguments); };
    damageEnemy=function(enemy,d){ if(enemy===e) events.push(['hit',P.atk?.id,P.atk?.t,d]); return dmg.apply(this,arguments); };
    sfx=function(name){ if(P.atk) events.push(['sfx',P.atk.id,name]); return snd.apply(this,arguments); };
    NATA_SND.C2h.hit=function(){ events.push(['C2h',P.atk?.id]); return heavy.apply(this,arguments); };
    const before=diagnostics();
    try{
      const place=reset(v,c), movingBones=[];
      pm.body.traverse(o=>{ if(o.isBone&&!names.includes(o.name)) movingBones.push(o); });
      let pressed=false, prev=null;
      tryAttack('light',start[2]);
      for(let i=0;elapsed<1.38;i++){
        if(!pressed&&elapsed>=c.press-1e-9){
          pressed=true; tryAttack('light',start[2]+(c.turn?.75:0));
        }
        const dt=c.dts[i%c.dts.length]; place(); f11Sim(dt); elapsed+=dt; updateCamera(dt);
        const a=P.atk, b=pm.par93?.b97, t=b?.t, arm=lp();
        const active=a?.id==='N2', n2=b?.a?.id==='N2';
        if(active){ coverage.n2++; coverage.turned ||= Math.abs(angDiff(start[2],P.facing))>.65; }
        if(n2&&prev?.n2){
          coverage.cross ||= prev.t<.30-1e-8&&t>.30+1e-8;
          if(active&&prev.active&&t===prev.t&&prev.stop>0){
            coverage.held++; coverage.holdMove=Math.max(coverage.holdMove,...arm.flat().map((x,j)=>Math.abs(x-prev.arm.flat()[j])));
          }
          coverage.end ||= prev.active&&!a&&t>=.35&&t<=.48;
        }
        const gT=P2_SET[PAR_N2.v]?.freeL?.guardT||[.540,.620]; coverage.guard ||= n2&&t>=gT[0]&&t<=gT[1];
        coverage.tail ||= n2&&t>=.72&&t<=.78;
        coverage.after ||= !!prev?.n2&&!n2&&prev.t>=.72&&!a;
        prev={t,active,n2,arm,stop:S.hitstop};
        const points=active?swingPts(a,a.t).map(v=>v.toArray()).flat():[];
        const blade=weaponMesh, hip=HOL.hip;
        rows.push({id:a?.id??null,values:[P.x,P.z,P.facing,P.st,P.dur,S.hitstop,e.hp,
          a?.t??0,a?.dur??0,a?.chainT??0,a?.cancelT??0,a?.a0??0,a?.a1??0,a?.mv.lunge??0,BUF_T,...points,
          ...movingBones.flatMap(p),...p(blade),...p(hip),...p(camera),camera.fov,PAR_N2.connect]});
        quats.push([...movingBones.map(q),q(blade),q(hip),q(camera)]);
      }
    }finally{
      slashF2Hit=mark; damageEnemy=dmg; sfx=snd; NATA_SND.C2h.hit=heavy;
      Math.random=random; delete window.__n2lFx;
    }
    return {rows,quats,events,coverage,rngCalls,fxCalls,stat:Object.fromEntries(Object.entries(diagnostics()).map(([k,n])=>[k,n-before[k]]))};
  }
  function isolate(){
    const cases=[];
    for(let v=0;v<=12;v++) cases.push({v});
    cases.push({v:13,on:false},{v:13,weapon:'nata1'},{v:13,id:'N1'},{v:13,id:'N3'},{v:13,id:'NH1',kind:'heavy'},{v:13,id:'NH0',kind:'heavy'});
    return cases.map(c=>{
      reset(c.v,c);
      if(c.id==='N3'){ P.lastMv='N2'; P.lastMvEnd=S.time; }
      else if(c.id==='NH1'){ P.lastMv='N1'; P.lastMvEnd=S.time; } // 2026-12-18（Claude）：1段目の直後の強攻撃（NH1）。前は直前の技を置かず NH0 が出ていた
      else if(!c.id||c.id!=='N1'&&!c.kind){ P.lastMv='N1'; P.lastMvEnd=S.time; }
      tryAttack(c.kind||'light',P.facing);
      const id=P.atk?.id;
      const before=diagnostics(); let state=false;
      for(let i=0;i<118;i++){ f11Sim(1/120); state ||= !!pm.par93?.b97?.freeL; }
      return {c,id,state,applied:PAR_N2_FREEL_STAT.applied-before.applied};
    });
  }
  function ending(){
    reset(13,{far:true});
    const a=into();
    if(!a) return null;
    let maxW=0,maxE=0,nearW=0,nearE=0,guardQ=0,guard=false,n=0;
    const saved=p2FreeLPose;
    p2FreeLPose=function(s,b,t,dt){
      const solved=saved(s,b,t,dt), {armR:arm,foreR:fore,handR:hand}=s.work;
      const origin=arm.getWorldPosition(new THREE.Vector3());
      if(solved){
        n++;
        maxW=Math.max(maxW,hand.getWorldPosition(new THREE.Vector3()).sub(origin).distanceTo(solved.wrist));
        maxE=Math.max(maxE,fore.getWorldPosition(new THREE.Vector3()).sub(origin).distanceTo(solved.e));
      }
      const g1=(b.n2.freeL.guardT||[.540,.620])[1]; // 2026-12-18（Claude）：構えへ渡す区間は表で決まる（L1 は .48〜.70）
      if(t>=g1-1e-3&&t<=g1+.02){
        const qs=p2FreeLGuard(s,dt), ref=p2FreeLFkRef(arm,fore,hand,qs,b.freeL.forward,217);
        nearW=Math.max(nearW,hand.getWorldPosition(new THREE.Vector3()).sub(origin).distanceTo(ref.w));
        nearE=Math.max(nearE,fore.getWorldPosition(new THREE.Vector3()).sub(origin).distanceTo(ref.e));
        guardQ=Math.max(guardQ,...[arm,fore,hand].map((o,i)=>o.quaternion.angleTo(qs[i])/D2R));
        guard=true;
      }
      return solved;
    };
    const before=diagnostics();
    const gEnd=(P2_SET[PAR_N2.v]?.freeL?.guardT||[.540,.620])[1]+.015; // 2026-12-18（Claude）：前は .635 で止めていた（構えへ渡す区間の終わり .62 の後）
    try{ for(let i=0;i<400&&pm.par93?.b97?.t<gEnd;i++) f11Sim(.002); } finally { p2FreeLPose=saved; }
    while(P.atk) f11Sim(1/120);
    keys.add('w');
    let earlyWalk=false;
    for(let i=0;i<42;i++){ f11Sim(1/120); earlyWalk ||= !!pm.par93?.b97blend?.freeL?.last; }
    keys.delete('w');
    return {n,maxW,maxE,guard,nearW,nearE,guardQ,earlyWalk,exit:PAR_N2_FREEL_STAT.exit-before.exit,
      cleared:!pm.par93?.b97?.freeL&&!pm.par93?.b97blend?.freeL};
  }
  function degeneracies(){
    reset(13,{far:true}); if(!into()) return null;
    const b=pm.par93.b97, {armR:arm,foreR:fore,handR:hand}=pm.par93.work, bones=[arm,fore,hand];
    const f=b.freeL.forward, ref=p2FreeLRead(arm,fore,hand,f,217);
    const w=ref.w.clone(), pos=fore.position.clone(), rm=()=>bones.map(o=>o.quaternion.toArray().join(',')).join('|');
    const samples=[];
    for(const test of ['zero length','nonfinite','W=S','D parallel F','double degeneration','min','max']){
      const before=diagnostics(), original=rm();
      fore.position.copy(pos);
      if(test==='zero length') fore.position.set(0,0,0);
      const goal=test==='W=S'?w.clone().set(0,0,0):test==='nonfinite'?w.clone().setX(NaN)
        :test==='D parallel F'||test==='double degeneration'?f.clone().multiplyScalar(.45)
        :test==='min'?w.clone().setLength(.01):test==='max'?w.clone().setLength(.99):w.clone();
      const sol=p2FreeLSolve(arm,fore,hand,goal,225,f,test==='double degeneration'?null:ref,.999,[0,0],ref.hand);
      fore.position.copy(pos);
      samples.push({test,sol:!!sol,unchanged:rm()===original,length:sol?.wrist.length()??null,
        unit:!sol||sol.qs.every(q=>Number.isFinite(q.length())&&Math.abs(q.length()-1)<1e-6),
        zero:PAR_N2_FREEL_STAT.zero-before.zero,axis:PAR_N2_FREEL_STAT.axis-before.axis,nonfinite:PAR_N2_FREEL_STAT.nonfinite-before.nonfinite,
        fallback:PAR_N2_FREEL_STAT.fallback-before.fallback});
    }
    return samples;
  }
  function interrupts(){
    const out={};
    for(const test of ['dodge','hurt','N3','heavy','equip','drive','next N1','walk to N1','death']){
      reset(14,{far:true});
      const a=into(test==='dodge'||test==='N3'||test==='heavy'?.30:.13);
      if(!a) { out[test]={started:false}; continue; }
      if(test==='dodge') tryDodge(false);
      if(test==='hurt') hurtPlayer(1,e.x,e.z,0);
      if(test==='N3'||test==='heavy') tryAttack(test==='N3'?'light':'heavy',P.facing);
      if(test==='equip'){ prog.arms.nata1=WEAPONS.nata1.maxDur; equipArm('nata1'); }
      if(test==='death'){ playerDie('hp'); S.mode='playing'; $('dead').hidden=true; }
      if(test==='drive'){ const t=trk(); t.repaired=t.fueled=true; t.gas=100; stfP().departureComplete=true; truckBoard(); }
      if(test==='next N1'||test==='walk to N1'){
        while(P.atk) f11Sim(1/120);
        if(test==='walk to N1'){ keys.add('w'); for(let i=0;i<3;i++) f11Sim(1/120); keys.delete('w'); }
        P.lastMv=null; P.lastMvEnd=-9; tryAttack('light',P.facing);
      }else if(test==='N3'||test==='heavy'){
        for(let i=0;i<45&&P.atk===a;i++) f11Sim(1/120);
      }
      const before=diagnostics();
      animatePlayer(0,0);
      out[test]={started:true,changed:P.atk!==a,id:P.atk?.id??null,dodge:!!P.dodge,
        hurt:P.stagger>0,weapon:P.weapon,dead:P.dead,drive:TRUCK.drive,cleared:!pm.par93?.b97?.freeL&&!pm.par93?.b97blend?.freeL,
        exit:PAR_N2_FREEL_STAT.exit-before.exit};
      if(test==='drive'&&TRUCK.drive) truckExit(true);
    }
    return out;
  }
  async function region(fail){
    reset(14,{far:true});
    const a=into();
    if(!a) return null;
    if(fail) regionDefine('n2l-failure',{name:'N2-L 検証',load:async()=>{throw new Error('検証用の読み込み失敗');}});
    const ok=await regionTravel(fail?'n2l-failure':'komyoji',null,{force:true});
    const blocked=P2_FREE_L_INTERRUPTED.has(a), sameAttack=P.atk===a;
    animatePlayer(0,0);
    return {ok,blocked,sameAttack,cleared:!pm.par93?.b97?.freeL&&!pm.par93?.b97blend?.freeL};
  }
  window.__n2lTest={pair,isolate,ending,degeneracies,interrupts,region};
  return true;
})()"""


def l1_random_patch(html):
    # 候補ごとに新しいページを使う。読み込みや描画で進んだ乱数列の差は計測時にリセットする。
    src, line, rest = html.partition('const FX_RNG=')
    assert line
    fx, end, tail = rest.partition('\n')
    return src + 'const FX_RNG_REAL=' + fx + end + 'const FX_RNG=()=>window.__n2lFx?window.__n2lFx():FX_RNG_REAL();\n' + tail


async def check_l1(browser):
    pairs = {}
    for v in (11, 13, 12, 14):
        ctx, pg, errs = await start(browser, ROOT, 1280, 720, 'duel1', preview='par-n2', patch=l1_random_patch)
        try:
            await ev(pg, L1_TEST)
            pairs[v] = await ev(pg, f'{json.dumps(L1_CASES)}.map(c=>window.__n2lTest.pair({v},c))')
            check(not errs, f'v{v} L1 比較ページの例外 0 {errs[:2]}')
            if v == 14:
                iso = await ev(pg, 'window.__n2lTest.isolate()')
                for r in iso:
                    expected = r['c'].get('id', 'N2')
                    check(r['id'] == expected and not r['state'] and r['applied'] == 0, f'対象外の左腕 IK は適用 0 {r}')
                end = await ev(pg, 'window.__n2lTest.ending()')
                check(end and end['n'] > 0 and max(end['maxW'], end['maxE']) <= .001, f'IK と表示の手首・肘が 1mm 以内 {end}')
                check(end['guard'] and max(end['nearW'], end['nearE']) <= .001 and end['guardQ'] <= .5,
                      f'構えへ渡す区間の終わり（L1 は .70秒）で構えへ手首・肘 1mm、回転 .5° 以内でつながる {end}')
                check(end['earlyWalk'] and end['exit'] > 0 and end['cleared'], f'歩き出しの出口 IK と消去 {end}')
                for r in await ev(pg, 'window.__n2lTest.degeneracies()'):
                    fail = r['test'] in ('zero length', 'nonfinite', 'double degeneration')
                    check(r['sol'] != fail and r['fallback'] == int(fail) and r['unchanged'] and r['unit'],
                          f"IK 異常入力 {r['test']}：例外なし、FK はそのまま、解は有限な単位四元数 {r}")
                    if r['test'] == 'nonfinite':
                        check(r['nonfinite'] == 1, f'非有限を数える {r}')
                    if r['test'] in ('zero length', 'W=S', 'double degeneration'):
                        check(r['zero'] == 1, f'ゼロ長を数える {r}')
                    if r['test'] in ('D parallel F', 'double degeneration'):
                        check(r['axis'] == 1, f'前と肩―手首の軸の平行を数える {r}')
                    if r['test'] in ('min', 'max'):
                        expected = .350 if r['test'] == 'min' else .535
                        check(abs(r['length'] - expected) <= .001, f'手首の距離制限 {r}')
                interrupts = await ev(pg, 'window.__n2lTest.interrupts()')
                for k, r in interrupts.items():
                    check(r['started'] and r['cleared'] and not r.get('exit'), f'中断後に旧候補を再使用しない {k} {r}')
                check(interrupts['dodge']['dodge'] and interrupts['hurt']['hurt'] and interrupts['equip']['weapon'] == 'nata1',
                      f'回避・被弾・装備変更の実行 {interrupts}')
                check(interrupts['N3']['id'] == 'N3' and interrupts['heavy']['changed']
                      and interrupts['next N1']['id'] == interrupts['walk to N1']['id'] == 'N1', f'別の攻撃の開始 {interrupts}')
                check(interrupts['death']['dead'] and interrupts['drive']['drive'], f'死亡と乗車の実行 {interrupts}')
                check(not errs and await ev(pg, "$('fatal').hidden"), f'L1 の異常入力・中断後も例外と #fatal は 0 {errs[:2]}')
        finally:
            await ctx.close()

    for fail in (False, True):
        ctx, pg, errs = await start(browser, ROOT, 1280, 720, 'duel1', preview='par-n2')
        try:
            await ev(pg, L1_TEST)
            r = await ev(pg, f'window.__n2lTest.region({str(fail).lower()})')
            check(r and r['ok'] != fail and r['sameAttack'] == fail and r['blocked'] and r['cleared']
                  and not errs and await ev(pg, "$('fatal').hidden"), f'地域移動後に状態を持ち越さない（失敗={fail}）{r}')
        finally:
            await ctx.close()

    for parent, candidate in ((11, 13), (12, 14)):
        crosses = 0
        for c, base, l1 in zip(L1_CASES, pairs[parent], pairs[candidate]):
            tag = f'v{parent}↔v{candidate} {c}'
            check(base['stat']['applied'] == base['stat']['exit'] == 0 and l1['stat']['applied'] > 0
                  and all(l1['stat'][k] == 0 for k in ('zero', 'axis', 'nonfinite', 'flip', 'fallback')),
                  f'{tag} 左腕の適用と退化件数 {l1["stat"]}')
            cov = l1['coverage']
            hits = [e for e in l1['events'] if e[:2] == ['hit', 'N2']]
            check(cov['n2'] and bool(hits) != c['far'] and cov['turned'] == c['turn'] and cov['end'] and cov['guard'] and cov['tail'] and cov['after'],
                  f'{tag} N2 の向き・終了・構え・尾の前後を確認 {cov}')
            if not c['far']:
                check(cov['held'] and cov['holdMove'] <= 1e-6, f'{tag} 停止中の左腕が進まない {cov}')
            crosses += cov['cross']
            check(base['events'] == l1['events'] and base['rngCalls'] == l1['rngCalls'] and base['fxCalls'] == l1['fxCalls'],
                  f'{tag} 命中・印・音・戦闘と演出の乱数呼び出しが同じ')
            same_rows = len(base['rows']) == len(l1['rows']) and all(
                a['id'] == b['id'] and len(a['values']) == len(b['values'])
                and all(x is not None and y is not None and abs(x-y) <= 1e-5 for x,y in zip(a['values'],b['values']))
                for a,b in zip(base['rows'],l1['rows']))
            same_qs = len(base['quats']) == len(l1['quats']) and all(
                len(one) == len(two) and all(
                    all(x is not None and y is not None for x,y in zip(a,b))
                    and 1 - abs(sum(x*y for x,y in zip(a,b))) <= 1e-7 for a,b in zip(one,two))
                for one,two in zip(base['quats'],l1['quats']))
            check(same_rows and same_qs, f'{tag} 当たり・時刻・移動・非対象の骨・刃・鞘・カメラが親候補と一致')
        check(crosses > 0, f'v{candidate} は .30秒ちょうどのコマを踏まずに越える経路を実行 {crosses}')


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=os.environ.get('SHOP_CHROMIUM_SANDBOX') != '0', args=ARGS)
        # 1. 本編の既定
        ctx = await b.new_context(viewport={'width': 1280, 'height': 720})
        await ctx.route('**/*', router(ROOT)); pg = await ctx.new_page(); pg.set_default_timeout(600000)
        await pg.goto('http://game.local/index.html', timeout=600000)
        await pg.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'&&$('fatal').hidden\")")
        f = await ev(pg, "({v:PAR_N2.v,link:PAR_N2.link,fx:PAR_N2.fx,snd:PAR_N2.snd,keys:Object.keys(localStorage).filter(k=>/parN2/.test(k)).length})")
        check(f['v'] == 0 and f['link'] == 'A' and f['snd'] == 0, f'本編の既定は今の2段目のまま（研究の案は採用していない）{f}')
        save = await ev(pg, r"""(()=>{
          const old={v:1,inv:{wood:9},weapon:'nata1',dur:83,prog:{stage:'talk'}};
          localStorage.setItem(SAVE_KEY,JSON.stringify(old));
          const read=readSave();
          applySave(read); const ok=saveGame(), saved=readSave();
          return {key:SAVE_KEY,ok,old:read.v===1&&read.dur===83,wood:saved?.inv.wood,dur:saved?.dur,
            v:saved?.v,preset:PAR_N2.v,isolated:!Object.keys(saved||{}).some(k=>/parN2|freeL/i.test(k))};
        })()""")
        check(save == {'key':'eiheiji_vs_beasts_v010','ok':True,'old':True,'wood':9,'dur':83,'v':1,'preset':0,'isolated':True},
              f'本編で旧セーブを復元・再保存。研究の候補は保存しない {save}')
        await ctx.close()
        # 2. 研究版の既定と保存のキー
        ctx, pg, errs = await start(b, ROOT, 1280, 720, 'duel1', preview='par-n2')
        await pg.wait_for_function("window.__ev(\"!!document.getElementById('parN2V')\")")
        f = await ev(pg, "({v:PAR_N2.v,link:PAR_N2.link,fx:PAR_N2.fx,snd:PAR_N2.snd,gh:PAR_N2.gh,hol:PAR_N2.hol,connect:PAR_N2.connect,keys:Object.keys(localStorage),st:$('parN2Status').textContent,c0:JSON.stringify(P2_SET[3]),fx4:JSON.stringify(P2_FX4)})")
        check(f['v'] == 12 and f['link'] == 'B' and f['fx'] == 4 and f['snd'] == 2 and f['gh'] == 2 and f['hol'] == 1 and abs(f['connect'] - 0.18) < 1e-9 and 'D 比較基準' in f['st'],
              f"研究版の既定は D（v12・つなぎ B 0.18秒・重量の弧・1段目の弧を流す・少し重い打撃音・鞘の逃がし）{ {k: f[k] for k in ('v', 'link', 'fx', 'snd', 'gh', 'hol', 'connect', 'st')} }")
        check(f['c0'] == C0_JSON, 'C 原版（P2_SET[3] C 重量）は総監督が選んだ時（c237b61）から変わっていない')
        check(json.loads(f['fx4']) == {'tail': {'on': 1, 'end': 0.24, 'life': 0.12}, 'mark': {'on': 1, 'size': 1.35, 'time': 0.1, 'height': 0.75}, 'night': {'on': 1, 'alpha': 0.7}}, f"重量の弧の既定 {f['fx4']}")
        bad = [k for k in f['keys'] if k.startswith('eiheiji_') and not k.startswith('eiheiji_parN2_')]
        check(not bad, f'研究版の保存のキーは eiheiji_parN2_ だけ（本編・ほかの試遊版のセーブと混ざらない）{bad}')
        ui = await ev(pg, r"""(()=>{ const d=$('parN2DevCmp'), inD=id=>!!d&&d.contains($(id)); const o={open:d?d.open:null, mainOut:[...$('parResearch').querySelectorAll('button')].filter(b=>!inD(b.id)).map(b=>[b.id,b.textContent,b.getAttribute('aria-pressed')]), devIn:['parN2CW1P','parN2B','parN2Cf','parN2L1D','parSlashV','parAimV','parN2C','parN2CW1','parN2V','parN2Link','parN2Con','parN2Fx','parN2Fx4Tail','parN2Fx4Mark','parN2Fx4Night','parN2Gh','parN2Snd','parN2Hol','parN2A','parN2Prev','parN2D'].every(inD)};
          const st=()=>({v:PAR_N2.v,link:PAR_N2.link,connect:PAR_N2.connect,fx:PAR_N2.fx,gh:PAR_N2.gh,snd:PAR_N2.snd,hol:PAR_N2.hol});
          $('parN2C').click(); o.c=st(); o.cLab=$('parN2Status').textContent; o.cPressed=$('parN2C').getAttribute('aria-pressed');
          $('parN2CW1').click(); o.w=st(); o.wLab=$('parN2Status').textContent;
          o.v=[]; for(let i=0;i<12;i++){ $('parN2V').click(); o.v.push(PAR_N2.v); }
          o.link=[]; for(let i=0;i<3;i++){ $('parN2Link').click(); o.link.push(PAR_N2.link); }
          $('parN2Con').click(); o.con=PAR_N2.connect; $('parN2Con').click();
          o.fx=[]; for(let i=0;i<5;i++){ $('parN2Fx').click(); o.fx.push(PAR_N2.fx); }
          o.t=[]; for(const id of ['parN2Fx4Tail','parN2Fx4Mark','parN2Fx4Night']){ $(id).click(); } o.t=[P2_FX4.tail.on,P2_FX4.mark.on,P2_FX4.night.on]; for(const id of ['parN2Fx4Tail','parN2Fx4Mark','parN2Fx4Night']) $(id).click();
          $('parN2Gh').click(); o.gh=PAR_N2.gh; $('parN2Snd').click(); o.snd=PAR_N2.snd; $('parN2Hol').click(); o.hol=PAR_N2.hol; o.devLab=$('parN2Status').textContent;
          $('parN2A').click(); o.a=st(); $('parN2Prev').click(); o.prev=st(); $('parN2D').click(); o.d=st(); $('parN2CW1').click(); o.back=st(); $('parN2CW1P').click(); o.p=st(); o.pLab=$('parN2Status').textContent; o.pPressed=$('parN2CW1P').getAttribute('aria-pressed'); o.f=[]; for(const id of ['parN2B','parN2Cf','parN2F','parN2L1','parN2L1D']){ P2_FX4.mark.on=0; $(id).click(); o.f.push([st(),$('parN2Status').textContent,$(id).getAttribute('aria-pressed'),$('parN2CW1P').getAttribute('aria-pressed')]); } $('parN2CW1P').click(); o.back2=st(); return o; })()""")
        W1 = {'v': 6, 'link': 'B', 'connect': 0.18, 'fx': 4, 'gh': 2, 'snd': 2, 'hol': 1}
        check(ui['open'] is False and ui['mainOut'] == [['parN2F', 'D 比較基準', 'true'], ['parN2L1', 'L1 左腕の改良', 'false']] and ui['devIn'], f"主なボタンは D と L1 の2つ。A・B・C・D＋L1 と従来の比較は閉じた開発者欄 { {k: ui[k] for k in ('open', 'mainOut', 'devIn')} }")
        check(ui['c'] == {'v': 3, 'link': 'B', 'connect': 0.18, 'fx': 2, 'gh': 2, 'snd': 2, 'hol': 0} and '原版' in ui['cLab'] and ui['cPressed'] == 'true', f"「C重量原版」＝総監督の選んだ組み合わせ {ui['c']} {ui['cLab']}")
        check(ui['w'] == W1 and '現行 C-W1' in ui['wLab'], f"「現行 C-W1」＝C-W1 {ui['w']} {ui['wLab']}")
        check(ui['p'] == dict(W1, v=7) and 'C-W1-P' in ui['pLab'] and ui['pPressed'] == 'true', f"「C-W1-P（改良）」＝C-W1 の動きだけ v7（手首の制動）{ui['p']} {ui['pLab']}")
        for (fv, fname), (fs, flab, fpr, ppr) in zip(((10, 'B 手首'), (11, 'C 全身'), (12, 'D 比較基準'), (13, 'L1 左腕の改良'), (14, 'D＋L1')), ui['f']):
            check(fs == dict(W1, v=fv) and fname in flab and fpr == 'true' and ppr == 'false', f"「{fname}」＝C-W1-P の動きだけ v{fv}（2026-12-17 N2-F）{fs} {flab}")
        check(ui['back2'] == dict(W1, v=7), f"A 現行 C-W1-P へ戻る {ui['back2']}")
        check(ui['v'] == [7, 8, 9, 10, 11, 12, 13, 14, 4, 5, 1, 0] and ui['link'] == ['C', 'A', 'B'] and ui['con'] == 0.2 and ui['fx'] == [0, 1, 2, 3, 4] and ui['t'] == [0, 0, 0] and ui['gh'] == 0 and ui['snd'] == 0 and ui['hol'] == 0 and '開発者用' in ui['devLab'],
              f"開発者用の比較：動き・つなぎ・待つ時刻・斬撃（0〜4）・重量の弧の3つ・1段目の弧・打撃音・鞘の逃がし { {k: ui[k] for k in ('v', 'link', 'con', 'fx', 't', 'gh', 'snd', 'hol', 'devLab')} }")
        check(ui['a']['v'] == 0 and ui['a']['link'] == 'A' and ui['prev'] == {'v': 1, 'link': 'B', 'connect': 0.2, 'fx': 3, 'gh': 0, 'snd': 0, 'hol': 0} and ui['d'] == {'v': 4, 'link': 'B', 'connect': 0.18, 'fx': 2, 'gh': 2, 'snd': 0, 'hol': 0} and ui['back'] == W1,
              f"基準版・前回の候補 D・前回の改良候補（A'）・C-W1 へ戻る { {k: ui[k] for k in ('a', 'prev', 'd', 'back')} }")
        # 3〜5. 性能が同じ・右手のまま・鞘が跳ばない
        base = {}
        for hz in (60, 30, 20):
            for press in (0.10, 0.30):
                r0 = await pg.evaluate('(c)=>window.__ev(c)', f"({RUN})({json.dumps({'v': 0, 'link': 'A', 'hz': hz, 'press': press})})")
                base[(hz, press)] = r0
                check(r0['hands'] == ['R', 'L'] or set(r0['hands']) == {'R', 'L'}, f'{hz}Hz 押す {press}秒：今の2段目（v:0）は体の左手へ持ち替わる（KI-02 の記録どおり）{r0["hands"]}')
                for v in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
                    for link in ('A', 'C'):
                        r = await pg.evaluate('(c)=>window.__ev(c)', f"({RUN})({json.dumps({'v': v, 'link': link, 'hz': hz, 'press': press})})")
                        tag = f'{hz}Hz 押す {press}秒 v{v} つなぎ{link}'
                        check(r['hands'] == ['R'] and r['handEnd'] == 'R' and r['par93'], f'{tag}：鉈は体の右手のまま（持ち替えない）・終わりも右手の PA-R')
                        check(r['shJump'] < 0.05, f'{tag}：鞘が跳ばない（腰の局所で1コマ最大 {r["shJump"]}）')
                        check(r['n2start'] == r0['n2start'] and r['n2end'] == r0['n2end'], f'{tag}：2段目の始まりと終わりは今と同じ（{r["n2start"]}・{r["n2end"]}）')
                        check(r['sw'] == r0['sw'], f'{tag}：2段目の当たりの判定（刃元と刃先の通り道）は今と同じ（{len(r["sw"])}コマ）')
                        check(r['log'] == r0['log'] and [l['id'] for l in r['log']].count('N1') == 1 and [l['id'] for l in r['log']].count('N2') == 1,
                              f'{tag}：命中は1段目・2段目とも1回ずつ、ダメージと時刻も今と同じ {r["log"]}')
                for vb in (4, 3, 6, 7, 9, 10, 11, 12):  # 2026-12-16（N2-W）：A' に加えて C 原版と C-W1 のつなぎ B。2026-12-17（N2-F）：B・C・D も
                    rb = await pg.evaluate('(c)=>window.__ev(c)', f"({RUN})({json.dumps({'v': vb, 'link': 'B', 'hz': hz, 'press': press, 'connect': 0.18})})")
                    ids = [l['id'] for l in rb['log']]
                    check(ids.count('N1') == 1 and ids.count('N2') == 1 and rb['hands'] == ['R'], f'{hz}Hz 押す {press}秒 v{vb} つなぎB：命中は1回ずつ・右手のまま {rb["log"]}')
                    check(rb['n2start'] is not None and rb['n2start'] >= r0['n2start'] and rb['n2start'] - r0['n2start'] <= (0.18 - 0.16) + 0.05 + 2 / hz + 1e-6,
                          f'{hz}Hz 押す {press}秒 v{vb} つなぎB：予約は捨てずに2段目へ（始まり {r0["n2start"]} → {rb["n2start"]}。遅れは connect−chain 0.02秒＋1段目の命中の停止 0.05秒＋2コマ以内）')
                    check(rb['n2end'] - r0['n2end'] <= 0.034 + 1e-6, f'{hz}Hz 押す {press}秒 v{vb} つなぎB：連続の終わりの遅れは 0.034秒以内（{r0["n2end"]} → {rb["n2end"]}）')
        # 6. 1段目の弧が2段目の始まりで消えない（前の攻撃の弧として本来の寿命で消える）・連続の後に演出が残らない・2段目の打撃音（研究の比べる案）
        g = await ev(pg, r"""(()=>{ PAR_N2.v=4; PAR_N2.link='B'; PAR_N2.connect=.18; PAR_N2.fx=2; PAR_N2.snd=0; F11.hold=true; S.hitstop=0;
          const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead'); e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999;
          P.x=__P0[0]; P.z=__P0[1]; P.facing=-Math.PI/2; P.atk=null; P.buffer=null; P.lastMv=null; P.lastMvEnd=-9; P.st=100;
          const pl=()=>{ e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; }; pl(); for(let i=0;i<60;i++){ f11Sim(1/60); pl(); }
          const calls={C:0,C2s:0,C2h:0}; const keep={}; for(const k of ['C','C2s','C2h']){ keep[k]=NATA_SND[k].hit; NATA_SND[k].hit=function(...a){ if(P.atk&&P.atk.id==='N2') calls[k]++; return keep[k].apply(this,a); }; }
          const out={gh:[],ang:[],ang1:[],end:null,calls:null};
          const ang=()=>SLF.gh.geo.drawRange.start/6;
          PAR_N2.gh=1; tryAttack('light',P.facing); for(let i=0;i<50;i++){ if(i===6) tryAttack('light',P.facing); f11Sim(1/60); pl(); if(P.atk&&P.atk.id==='N2'&&SLF.gh.mesh.visible) out.ang1.push(ang()); }
          for(let i=0;i<40;i++){ f11Sim(1/60); pl(); } PAR_N2.gh=2; P.atk=null; P.buffer=null; P.lastMv=null; P.lastMvEnd=-9;
          try{ tryAttack('light',P.facing); for(let i=0;i<90;i++){ if(i===6) tryAttack('light',P.facing); f11Sim(1/60); pl(); if(P.atk&&P.atk.id==='N2'){ out.gh.push(SLF.gh&&SLF.gh.mesh.visible?1:0); if(SLF.gh.mesh.visible) out.ang.push(ang()); } }
            out.end={main:SLF.mesh.visible,xray:SLF.xray.visible,gh:SLF.gh.mesh.visible,ghx:SLF.gh.xray.visible,mark:SLF.acc.g.visible};
            PAR_N2.snd=1; P.atk=null; P.buffer=null; P.lastMv=null; for(let i=0;i<30;i++){ f11Sim(1/60); pl(); } tryAttack('light',P.facing); for(let i=0;i<60;i++){ if(i===6) tryAttack('light',P.facing); f11Sim(1/60); pl(); }
          } finally { for(const k of ['C','C2s','C2h']) NATA_SND[k].hit=keep[k]; PAR_N2.snd=0; }
          out.calls=calls; return out; })()""")
        check(g['gh'][:3] == [1, 1, 1] and 0 in g['gh'], f'1段目の弧は2段目の始まりに残り（前の攻撃の弧）、寿命で消える {g["gh"][:16]}')
        check(len(g['ang']) >= 3 and g['ang'][0] < g['ang'][-1] and all(b >= a for a, b in zip(g['ang'], g['ang'][1:])), f'改良（gh 2）：1段目の弧は尾から刃の側へ縮めながら消える（描き始めの区間の番号が増え続ける）{g["ang"]}')
        check(g['ang1'] and max(g['ang1']) == 0, f'前の版（gh 1）：1段目の弧は形を止めたまま消える {g["ang1"]}')
        check(not any(g['end'].values()), f'連続の後に斬撃・前の弧・命中の印が残らない {g["end"]}')
        check(g['calls']['C'] >= 1 and g['calls']['C2s'] >= 1 and g['calls']['C2h'] == 0, f'2段目の打撃音：既定は案C、比べる案（短く鋭い）に切り替わる（呼び出しの数。音そのものは試聴していない）{g["calls"]}')
        # 7. 2026-12-16（N2-W）：C-W1（v6・fx 4・snd 2・hol 1）。打撃音は「少し重い」、重量の弧の印は2段目だけ細く（1段目の印は変えない）、連続の後に何も残らない、
        #    鞘の逃がしは C-W1 の2段目だけで、攻撃の後は逃がしなしと同じ位置へ戻る（C 原版では効かない）
        w = await ev(pg, r"""(()=>{ F11.hold=true; S.hitstop=0;
          const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead'); e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999;
          const pl=()=>{ e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; };
          const reset=()=>{ P.x=__P0[0]; P.z=__P0[1]; P.facing=-Math.PI/2; P.atk=null; P.buffer=null; P.lastMv=null; P.lastMvEnd=-9; P.st=100; pl(); for(let i=0;i<40;i++){ f11Sim(1/60); pl(); } };
          const hip=()=>{ HOL.hip.updateMatrixWorld(true); const p=new THREE.Vector3(); HOL.hip.getWorldPosition(p); pm.body.worldToLocal(p); return p; };
          const calls={C:0,C2s:0,C2h:0}; const keep={}; for(const k of ['C','C2s','C2h']){ keep[k]=NATA_SND[k].hit; NATA_SND[k].hit=function(...a){ if(P.atk&&P.atk.id==='N2') calls[k]++; return keep[k].apply(this,a); }; }
          const out={};
          const combo=(v,hol,fx,snd)=>{ Object.assign(PAR_N2,{v,link:'B',connect:.18,fx,gh:2,snd,hol}); reset(); const h0=hip(); let mx=0, mark=null; tryAttack('light',P.facing);
            for(let i=0;i<80;i++){ if(i===6) tryAttack('light',P.facing); f11Sim(1/60); pl(); if(P.atk&&P.atk.id==='N2'){ mx=Math.max(mx,hip().distanceTo(h0)); if(SLF.acc.g.visible&&SLF.acc.n2fx===fx&&!mark) mark={y:SLF.acc.a.scale.y,b:SLF.acc.b.visible}; /* 2段目の命中で出した印（1段目の印の残りは数えない） */ } }
            return {mx:+mx.toFixed(4),after:+hip().distanceTo(h0).toFixed(4),mark,end:{main:SLF.mesh.visible,xray:SLF.xray.visible,gh:SLF.gh.mesh.visible,mark:SLF.acc.g.visible}}; };
          try{
            out.w1=combo(6,1,4,2); out.w1h0=combo(6,0,4,2); out.c0h1=combo(3,1,2,2); out.c0h0=combo(3,0,2,2);
            reset(); tryAttack('light',P.facing); let m1=null; for(let i=0;i<40;i++){ f11Sim(1/60); pl(); if(SLF.acc.g.visible&&!m1) m1={y:SLF.acc.a.scale.y,b:SLF.acc.b.visible,id:P.atk&&P.atk.id}; } out.n1mark=m1;
          } finally { for(const k of ['C','C2s','C2h']) NATA_SND[k].hit=keep[k]; Object.assign(PAR_N2,{v:6,link:'B',connect:.18,fx:4,gh:2,snd:2,hol:1}); }
          out.calls=calls; return out; })()""")
        check(w['calls']['C2h'] >= 1 and w['calls']['C2s'] == 0, f"C-W1 と C 原版の2段目の打撃音は「少し重い」（C2h。呼び出しの数。音そのものは試聴していない）{w['calls']}")
        check(w['w1']['mark'] == {'y': 0.75, 'b': False} and w['n1mark'] == {'y': 1, 'b': True, 'id': 'N1'}, f"重量の弧の命中の印は2段目だけ細い筋（1段目の印は今のまま）{w['w1']['mark']} {w['n1mark']}")
        check(not any(w['w1']['end'].values()), f"C-W1 の連続の後に斬撃・前の弧・命中の印が残らない {w['w1']['end']}")
        check(w['w1']['mx'] > 0.03 and w['w1h0']['mx'] < 0.005 and w['c0h1']['mx'] < 0.005 and w['c0h0']['mx'] < 0.005,
              f"鞘の逃がしは C-W1（hol 1）の2段目だけ（腰の局所で最大 {w['w1']['mx']}m。逃がしなし {w['w1h0']['mx']}・C 原版 {w['c0h1']['mx']}／{w['c0h0']['mx']}）")
        check(w['w1']['after'] < 0.002 and w['c0h1']['after'] < 0.002, f"攻撃の後、鞘は元の位置へ戻る（C-W1 {w['w1']['after']}m・C 原版 {w['c0h1']['after']}m）")
        # 8. 2026-12-16（N2-W、独立審査と Codex 第100回の指摘の後）：主なボタンの C-W1 の設定で、鞘の1コマの動き（攻撃の終わり・被弾・回避・20/30/60Hz）、
        #    候補ボタンが重量の弧の切り替えを戻す、打撃音は各命中ごと、夜だけ弧が 0.7倍
        x = await ev(pg, r"""(()=>{ F11.hold=true; S.hitstop=0;
          const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead'); e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999;
          const pl=()=>{ e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; };
          const reset=()=>{ P.x=__P0[0]; P.z=__P0[1]; P.facing=-Math.PI/2; P.atk=null; P.buffer=null; P.dodge=null; P.lastMv=null; P.lastMvEnd=-9; P.st=100; P.hp=P.maxHp||100; P.inv=0; P.stagger=0; pl(); for(let i=0;i<40;i++){ f11Sim(1/60); pl(); } };
          const hip=()=>{ HOL.hip.updateMatrixWorld(true); const p=new THREE.Vector3(); HOL.hip.getWorldPosition(p); pm.body.worldToLocal(p); return p; };
          const out={};
          // 開発者欄で重量の弧の3つを切ってから C原版→C-W1 と押すと、3つとも戻る
          $('parN2CW1').click(); for(const id of ['parN2Fx4Tail','parN2Fx4Mark','parN2Fx4Night']) $(id).click(); out.devLab=$('parN2Status').textContent; out.devPressed=$('parN2CW1').getAttribute('aria-pressed');
          $('parN2C').click(); $('parN2CW1').click(); out.fx4=[P2_FX4.tail.on,P2_FX4.mark.on,P2_FX4.night.on]; out.wLab=$('parN2Status').textContent; out.wPressed=$('parN2CW1').getAttribute('aria-pressed');
          const run=(hz,cut,hol=1)=>{ $('parN2CW1').click(); PAR_N2.hol=hol; reset(); const base=hip(); let last=base.clone(), mx=0, n2=0, oz=HOL.hip.userData.p2HolZ||0, od=0, omx=0; const dt=1/hz; tryAttack('light',P.facing); let T=0, cutDone=false;
            for(let i=0;i<Math.round(1.4*hz);i++){ if(T>=.10-1e-9&&T<.10+dt-1e-9) tryAttack('light',P.facing);
              if(cut&&!cutDone&&P.atk&&P.atk.id==='N2'&&P.atk.t*P.atk.sp>=.20){ cutDone=true; if(cut==='hurt') hurtPlayer(1,P.x+Math.sin(P.facing),P.z+Math.cos(P.facing)); else { P.st=100; P.dodge=null; tryDodge(); } }
              f11Sim(dt); T+=dt; pl(); if(P.atk&&P.atk.id==='N2') n2++; const h=hip(); mx=Math.max(mx,h.distanceTo(last)); last=h; const z=HOL.hip.userData.p2HolZ||0; od=Math.max(od,Math.abs(z-oz)); omx=Math.max(omx,z); oz=z; }
            const r={mx:+mx.toFixed(4),after:+hip().distanceTo(base).toFixed(4),n2,cut:cutDone,od:+od.toFixed(4),omx:+omx.toFixed(4),oEnd:+(HOL.hip.userData.p2HolZ||0).toFixed(4)}; PAR_N2.hol=1; return r; };
          for(const hz of [60,30,20]) out['n'+hz]=run(hz,null);
          out.hurt=run(60,'hurt'); out.dodge=run(60,'dodge'); out.hurt20=run(20,'hurt'); out.hurt0=run(60,'hurt',0); out.dodge0=run(60,'dodge',0); out.hurt200=run(20,'hurt',0);
          // 打撃音：C 原版・C-W1 それぞれ、2段目の命中1回ごとに「少し重い」1回、1段目は案C
          const keep={}, calls={}; for(const k of ['C','C2s','C2h']){ keep[k]=NATA_SND[k].hit; NATA_SND[k].hit=function(...a){ const id=P.atk?P.atk.id:'-'; calls[id+':'+k]=(calls[id+':'+k]||0)+1; return keep[k].apply(this,a); }; }
          try{ for(const b of ['parN2C','parN2CW1']){ for(const k in calls) delete calls[k]; $(b).click(); reset(); tryAttack('light',P.facing); for(let i=0;i<80;i++){ if(i===6) tryAttack('light',P.facing); f11Sim(1/60); pl(); } out['snd_'+b]=Object.assign({},calls); } }
          finally{ for(const k of ['C','C2s','C2h']) NATA_SND[k].hit=keep[k]; }
          // 夜：重量の弧は夜だけ不透明度 0.7倍（同じコマの弧の頂点の不透明度の最大を比べる）。返しの弧（fx 2）は変わらない
          const keepL=f10LightFor;
          const alphaAt=(fx,night)=>{ $('parN2CW1').click(); PAR_N2.fx=fx; const m=night?'night':'day'; f10LightFor=()=>m; lightMode=m; snapLight(); reset(); lightMode=m; snapLight(); tryAttack('light',P.facing); let a=0, k=null;
            for(let i=0;i<36;i++){ if(i===6) tryAttack('light',P.facing); f11Sim(1/60); pl(); if(i===30&&SLF.mesh.visible){ const c=SLF.geo.attributes.rgba.array; for(let j=3;j<c.length;j+=4) a=Math.max(a,c[j]); k=lightK.night; } }
            return [+a.toFixed(4),k]; };
          try{ [out.a4d,out.k4d]=alphaAt(4,false); [out.a4n,out.k4n]=alphaAt(4,true); [out.a2d]=alphaAt(2,false); [out.a2n]=alphaAt(2,true); } finally { f10LightFor=keepL; lightMode='day'; snapLight(); $('parN2CW1').click(); }
          return out; })()""")
        check('開発者用' in x['devLab'] and x['devPressed'] == 'false' and x['fx4'] == [1, 1, 1] and 'C-W1' in x['wLab'] and x['wPressed'] == 'true',
              f"重量の弧の切り替えを変えると「開発者用の設定」、開発者欄の C原版→C-W1 で3つとも戻る { {k: x[k] for k in ('devLab', 'devPressed', 'fx4', 'wLab', 'wPressed')} }")
        for hz in (60, 30, 20):
            r = x['n' + str(hz)]
            check(r['n2'] > 0 and r['mx'] < SHJ_LIMIT and r['after'] < 0.002, f"C-W1 {hz}Hz：鞘の1コマの動きは最大 {r['mx']}m（腰の局所。上限 {SHJ_LIMIT}。以前は攻撃の終わりのコマで約 0.03 跳んだ）・攻撃の後は元の位置 {r['after']}")
        for k, lab in (('hurt', '60Hz 被弾で中断'), ('dodge', '60Hz 回避で中断'), ('hurt20', '20Hz 被弾で中断')):
            r, r0 = x[k], x[k + '0']
            # 被弾・回避は PA-R の外の旧い姿勢へ移るので、鞘は逃がしと関係なく大きく動く（KI-02 の記録。逃がしなしでも同じ）。ここでは逃がしの量そのものを見る
            check(r['cut'] and r['omx'] > 0.03 and r['od'] <= 0.0121 and r['oEnd'] == 0 and r['after'] < 0.002 and abs(r['mx'] - r0['mx']) < 0.02,
                  f"C-W1 {lab}（2段目の 0.20秒）：逃がしの量は1コマ最大 {r['od']}m しか変わらず（最大 {r['omx']}m）、0 へ戻る（{r['oEnd']}）。鞘の1コマの最大の動きは逃がしなしと同じ（{r['mx']}／{r0['mx']}m。旧い姿勢へ移る KI-02 の分）")
        for bn, lab in (('parN2C', 'C原版'), ('parN2CW1', 'C-W1')):
            c = x['snd_' + bn]
            check(c.get('N2:C2h') == 1 and not c.get('N2:C') and not c.get('N2:C2s') and c.get('N1:C') == 1, f"{lab}：2段目の命中1回に「少し重い」1回、1段目は案C 1回（呼び出しの数。試聴はしていない）{c}")
        check(x['k4d'] == 0 and x['k4n'] == 1 and x['a4d'] > 0 and abs(x['a4n'] / x['a4d'] - 0.7) < 0.02 and x['a2d'] > 0 and abs(x['a2n'] / x['a2d'] - 1) < 0.01,
              f"重量の弧は夜だけ不透明度 0.7倍（昼 {x['a4d']}・夜 {x['a4n']}、夜の度合い {x['k4d']}→{x['k4n']}）、返しの弧は夜も同じ（昼 {x['a2d']}・夜 {x['a2n']}）")
        # 9. 2026-12-17（N2-P）：C-W1-P（v7）の手首の制動。判定の終わり（0.22秒）までは C-W1 と同じ、その後は手首の曲げ（前腕に対する手の相対回転の、構えからのずれ）が減り、
        #    手首の1コマの動きは C-W1 の攻撃の後のはね戻りより小さい。鉈は右手のまま。20/30/60Hz
        wb = await ev(pg, r"""(()=>{ F11.hold=true; S.hitstop=0;
          const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead'); e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999;
          const pl=()=>{ e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; };
          const q=o=>o.getWorldQuaternion(new THREE.Quaternion()), ang=(a,b)=>{ const r=a.clone().invert().multiply(b); return 2*Math.acos(Math.min(1,Math.abs(r.w)))*180/Math.PI; };
          const run=(v,hz)=>{ Object.assign(PAR_N2,{v,link:'B',connect:.18,fx:4,gh:2,snd:2,hol:1}); P.x=__P0[0]; P.z=__P0[1]; P.facing=-Math.PI/2; P.atk=null; P.buffer=null; P.dodge=null; P.lastMv=null; P.lastMvEnd=-9; P.st=100; pl(); for(let i=0;i<90;i++){ f11Sim(1/60); pl(); }
            const w=pm.par93.work, g0=q(w.foreL).invert().multiply(q(w.handL)); const out=[]; let prev=null, R=true; tryAttack('light',P.facing);
            for(let i=0;i<Math.round(1.1*hz);i++){ if(i===Math.round(.10*hz)) tryAttack('light',P.facing); f11Sim(1/hz); pl(); const b=pm.par93.b97; if(!b) { prev=null; continue; }
              const id=P.atk?P.atk.id:'after', t=P.atk?P.atk.t*P.atk.sp:b.t; const rel=q(w.foreL).invert().multiply(q(w.handL)); if(P.atk) R=R&&weaponPivot.parent===pm.armL.userData.hand;
              out.push([id,+(+t).toFixed(4),+ang(g0,rel).toFixed(2),prev?+ang(prev,rel).toFixed(2):0]); prev=rel; }
            return {s:out,R}; };
          const o={}; for(const hz of [60,30,20]){ o['v6_'+hz]=run(6,hz); o['v7_'+hz]=run(7,hz); } Object.assign(PAR_N2,{v:7,link:'B',connect:.18,fx:4,gh:2,snd:2,hol:1}); return o; })()""")
        # 手首の制動が判定の窓の中で始まらない：始まり t0 は N2 の判定の終わり（a1＋0.02、鍛えた鉈 Lv2 の速さ 1）以上で、t0 までは寄せる量が 0（Codex 第104回の指摘で足した）
        bw = await ev(pg, "(()=>{ const B=P2_SET[7].wristBrake, s=t=>B.k*THREE.MathUtils.smoothstep(t,B.t0,B.t1); return {t0:B.t0,end:MOVES.N2.a1+.02,sp:WSPD.nata2,at:[s(.20),s(.219),s(.22),s(.221),s(.42)].map(x=>+x.toFixed(5)),same9:P2_SET[9].wristBrake===B}; })()")
        check(bw['t0'] >= bw['end'] - 1e-9 and bw['sp'] == 1 and bw['at'][:3] == [0, 0, 0] and bw['at'][3] > 0 and abs(bw['at'][4] - 0.4) < 1e-9 and bw['same9'],
              f"手首の制動は判定の終わり（{bw['end']}秒）からで、それまで寄せる量は 0（0.20・0.219・0.22・0.221・0.42秒：{bw['at']}）。v9 も同じ設定")
        for hz in (60, 30, 20):
            a6, a7 = wb[f'v6_{hz}'], wb[f'v7_{hz}']
            # 判定の終わりまで C-W1 と同じことは、同じページで続けて測ると前の状態が残って同じ設定どうしでも最大 57°ずれるので、ここでは見ない
            # （毎回新しいページで測った記録では一致：docs/par/n2p.md。当たりの判定・ダメージ・時刻が今と同じことは上の 3〜5 で v7 も確かめる）
            check(a7['R'] and a6['R'], f"C-W1-P {hz}Hz：鉈は右手のまま")
            end6 = [r[2] for r in a6['s'] if r[0] == 'N2'][-1]; end7 = [r[2] for r in a7['s'] if r[0] == 'N2'][-1]
            post6 = max(r[3] for r in a6['s'] if r[0] == 'after' or (r[0] == 'N2' and r[1] > 0.22)); post7 = max(r[3] for r in a7['s'] if r[0] == 'after' or (r[0] == 'N2' and r[1] > 0.22))
            check(end6 - end7 >= 20 and post7 < post6, f"C-W1-P {hz}Hz：攻撃の終わりの手首の曲げは C-W1 の {end6}° → {end7}°、0.22秒の後の手首の1コマの最大の動きは {post6}° → {post7}°（はね戻りが小さい）")
        # 10. 2026-12-17（N2-F、Codex 第107回の指摘の後）：手首の肘解き（v10・v12）の肘の回しは、効く区間（0.125〜0.30秒）の外で 0、
        #     1コマの変化は 480°/秒 以内（120Hz で 56°→0° が1コマで起きた）。鉈は右手のまま。20/30/60/120/144Hz と揺れる刻み・命中と空振り・例外なし
        #     （決まった 60/120Hz は 0.30秒ちょうどのコマがあって例外を見逃した。ふつうに遊ぶ確かめは tests/par-n2-play-browser.py）
        wf = await ev(pg, r"""(()=>{ F11.hold=true; S.hitstop=0;
          const e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead'); e.hp=e.maxHp=99999; setState(e,'stun'); e.stunT=999;
          const run=(v,hz,miss)=>{ const d=miss?6:1.9; const pl=()=>{ e.x=P.x+Math.sin(P.facing)*d; e.z=P.z+Math.cos(P.facing)*d; };
            Object.assign(PAR_N2,{v,link:'B',connect:.18,fx:4,gh:2,snd:2,hol:1}); P.x=__P0[0]; P.z=__P0[1]; P.facing=-Math.PI/2; P.atk=null; P.buffer=null; P.dodge=null; P.lastMv=null; P.lastMvEnd=-9; P.st=100; pl(); for(let i=0;i<90;i++){ f11Sim(1/60); pl(); }
            // hz は数（決まった刻み）か、1コマの秒の並び（揺れる刻み。2026-12-17 の緊急修正で足した：144Hz や揺れる刻みで 0.30秒を越えると例外になっていた）
            const dts=Array.isArray(hz)?hz:[1/hz]; let R=true, rate=0, out=0, mx=0, last=null, n=0, T=0, err=null, cross=0, bad=0; tryAttack('light',P.facing);
            const W=pm.par93.work, unit=o=>{ const q=o.quaternion; const l=Math.hypot(q.x,q.y,q.z,q.w); return Number.isFinite(l)&&Math.abs(l-1)<1e-3; };
            try{ for(let i=0;T<1.1;i++){ const dt=dts[i%dts.length]; if(T<.10-1e-9&&T+dt>=.10-1e-9) tryAttack('light',P.facing); f11Sim(dt); T+=dt; pl(); const b=pm.par93&&pm.par93.b97; if(P.atk) R=R&&weaponPivot.parent===pm.armL.userData.hand;
              /* 骨（鉈の腕・前腕・手）の回転がこわれていない */ if(![W.armL,W.foreL,W.handL].every(o=>o&&unit(o))) bad++;
              const f=b&&b.n2&&b.wristFit; if(!f) { last=null; continue; } n++;
              const [t0,,,t1]=b.n2.wristFit.t; if((f.t<t0||f.t>=t1+.05)&&f.deg) out=Math.max(out,Math.abs(f.deg)); /* 揺れる刻みで 0.30秒を越えたコマは、同じ速さで 0 へ戻る途中のことがある（0.35秒までに 0） */ mx=Math.max(mx,Math.abs(f.deg)); if(f.t>=t1&&f.deg) cross=Math.max(cross,Math.abs(f.deg)); /* 肘を回したまま 0.30秒を越えた（今回の不具合の条件を実際に通った） */
              if(last&&f.t>last.t) rate=Math.max(rate,Math.abs(f.deg-last.deg)/(f.t-last.t)); last={t:f.t,deg:f.deg}; } }catch(x){ err=String(x&&x.message||x); }
            return {R,rate:+rate.toFixed(1),out:+out.toFixed(2),mx:+mx.toFixed(1),n,err,cross:+cross.toFixed(2),bad}; };
          const o={}; for(const v of [10,12]) for(const [hn,hz] of [['20',20],['30',30],['60',60],['120',120],['144',144],['揺れ144と50',[1/144,1/144,1/50]],['揺れ60と25',[1/60,1/25]]]) for(const miss of [0,1]) o[v+'_'+hn+'_'+miss]=run(v,hz,miss);
          o.iso=[7,11].map(v=>run(v,[1/144,1/144,1/50],0).n); /* 攻撃の間の毎コマで、手首の肘解きの状態が一度も作られない（Codex 第108回：終わった後だけ見ると見逃す） */
          Object.assign(PAR_N2,{v:7,link:'B',connect:.18,fx:4,gh:2,snd:2,hol:1}); return o; })()""")
        for key, r in wf.items():
            if key == 'iso': continue
            check(not r['err'] and not r['bad'] and r['R'] and r['n'] > 0 and r['mx'] > 5 and r['rate'] <= 480 + 1e-3 and r['out'] == 0,
                  f"手首の肘解き v{key.split('_')[0]} {key.split('_')[1]}{'' if '揺れ' in key else 'Hz'} {'空振り' if key.endswith('_1') else '命中'}：例外 {r['err']}・こわれた骨のコマ {r['bad']}・肘の回しは最大 {r['mx']}°・変化は毎秒 {r['rate']}°（480 以内）・効く区間の外（0.35秒から）は {r['out']}°・鉈は右手のまま")
        for v in ('10', '12'):
            c = max(wf[f'{v}_揺れ144と50_0']['cross'], wf[f'{v}_揺れ144と50_1']['cross'])
            check(c > 0, f"v{v} 揺れる刻み（1/144・1/144・1/50秒）：肘を回したまま 0.30秒を越えるコマを実際に通り（{c}°）、例外なく戻る（今回の不具合の条件）")
        check(wf['iso'] == [0, 0], f"手首の肘解きは v10・v12 だけ（v7・v11 では攻撃の間のどのコマでも作られない）{wf['iso']}")
        check(not errs, f'ページエラー 0 {errs[:2]}')
        await ctx.close()
        await check_l1(b)
        await b.close()
    print(f'合格 第二段攻撃の研究（{len(results)}項目。画面のない Chromium・実機ではない）')

asyncio.run(main())
