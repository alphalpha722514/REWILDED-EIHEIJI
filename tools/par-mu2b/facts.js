// MU-2B：ゲームの今の状態を、読むだけで「場面の事実」にする。新しい戦い・地形・時間は作らない。ここにある名前は、すべて本編が前から持っている物（行は docs/par/mu2b.md §3）。
const MU2B_AREA={r:45,step:9,river:[45,65],field:.45,wood:.6,slack:.12,town:[45,60],fort:[18,30],fight:18,recent:.5,swing:1.2,jump:60};
// 向かって来ている・攻めている時の行動（本編の敵の状態の名前）。「気付いた（alert）」「うろつく」「逃げる」だけでは戦いにしない
const MU2B_FIGHT=new Set(['chase','kite','tuskRec','recover',...ATK_ST]);
// M：前回の様子。t：実時間（秒）。本編の時刻（S.time）は、ヒットストップや一時停止で止まるので、「いつ当てたか」は値が変わった瞬間を実時間で覚える
function mu2bFacts(M,t=performance.now()/1000){ const A=MU2B_AREA, f={title:S.mode==='title',dead:!!P.dead||S.mode==='dead',fight:false,defense:false,danger:false,town:false,night:false,place:null,hold:false,load:false,jump:false,why:[]};
  if(f.title||f.dead){ M.area=null; M.x=null; M.far=true; return f; }
  // 1 戦い
  if(bossActive) { f.defense=true; f.why.push('強敵'); } else if(p3fBattle&&!p3fBattle.blocked){ f.defense=true; f.why.push('前庭の防衛戦'); } else if(ev.kind&&ev.phase!=='warn'){ f.defense=true; f.why.push('拠点の防衛戦'); }
  if(P.atk) M.swing=t; const seen=M.seen||(M.seen=new WeakMap()); let come=false;
  for(const e of enemies){ const h=e.lastHit??-99, was=seen.get(e); seen.set(e,h); if(e.removed||e.state==='dead'||e.mode==='trap'||e.type==='boss'||dist(e.x,e.z,P.x,P.z)>=A.fight) continue; if(was!==undefined&&was!==h&&t-(M.swing??-99)<A.swing) M.hit=t; /* 罠の傷は数えない */ if(MU2B_FIGHT.has(e.state)) come=true; }
  if(!f.defense&&(come||t-(M.hit??-99)<A.recent)){ f.fight=true; f.why.push(come?'獣が向かって来ている':'獣を攻撃した'); }
  // 2 移動中・読み込み中は、場所が決まるまで待つ。物語の場面の間は、場所の曲を替えない。建物の中は、入った戸の外の場所で決める（本部の中は、本部の前）
  const story=!!(hallDamageCut||p3e5Cut||(typeof STF!=='undefined'&&(STF.cut||STF.busy))||S.mode==='nushiFarewell52'||S.mode==='hallDamage'||S.mode==='survivorCut'), inside=!!P3A.inside, hq=inside&&P3A.inId==='hq';
  if(REG.busy||P3A.busy||S.mode==='loading'||(inside&&!hq&&!P3A.ret)){ f.hold=f.load=true; if(REG.busy||S.mode==='loading') M.far=true; f.why.push('移動中'); return f; } if(story){ f.hold=true; f.why.push('物語の場面'); } if(inside) f.why.push(hq?'本部の中':'建物の中');
  const kami=REG.cur==='kamishihi', was=M.area, x=hq?P3F_MAIN.entry.x:inside?P3A.ret.x:P.x, z=hq?P3F_MAIN.entry.z:inside?P3A.ret.z:P.z;
  if(M.far||M.x!=null&&(M.reg!==REG.cur||dist(M.x,M.z,x,z)>A.jump)) f.jump=true; M.far=false; M.x=x; M.z=z; M.reg=REG.cur;
  // 3 危険：画面に出ている「危険」の区域・襲撃の予告と準備・守りの残る占拠区域
  if(zoneNow==='danger'&&!kami){ f.danger=true; f.why.push('危険区域'); } if(ev.kind&&ev.phase==='warn'||prog.stage==='invasionPrep'){ f.danger=true; f.why.push('襲撃が近い'); }
  if(kami&&!inside) for(const s of KF.sites){ const Z=s.zone, d=Z.r!=null?dist(x,z,Z.x,Z.z)-Z.r:Math.hypot(Math.max(Z.x0-x,0,x-Z.x1),Math.max(Z.z0-z,0,z-Z.z1)); if(d<A.fort[was==='danger'?1:0]&&enemies.some(e=>e.kf&&e.kf.site===s.id&&!e.removed&&e.state!=='dead')){ f.danger=true; f.why.push(s.name); } }
  // 4 復興した町：上志比は復興 Lv2 以上の本部のまわり。光明寺は、第1章を終えた後の拠点の中
  if(kami){ if(p3cLevel()>=2&&dist(x,z,6371.52,769.67)<A.town[was==='town'?1:0]){ f.town=true; f.why.push(`復興 Lv${p3cLevel()}`); } } else if(prog.stage==='cleared'&&inBase(x,z,was==='town'?6:0)){ f.town=true; f.why.push('光明寺の拠点'); }
  // 5 夜（時計の「夜」。物語の明かりの時は使わない）
  f.night=f31Night()&&!f10Story();
  // 6 川・山林と寺社・田園。どれでもなければ、ふつうの探索
  const near=A.river[was==='river'?1:0]; let river=false; if(kami) river=rivDl(x,z)*KAMI.GS<=near; else for(let r=15;r<=near&&!river;r+=10) for(let k=0;k<12&&!river;k++) river=isWater(x+Math.cos(k*TAU/12)*r,z+Math.sin(k*TAU/12)*r);
  let n=0, farm=0, wood=0; for(let i=-A.r;i<=A.r;i+=A.step) for(let k=-A.r;k<=A.r;k+=A.step){ if(i*i+k*k>A.r*A.r) continue; n++; const c=clsAt(x+i,z+k); if(c===4||(!kami&&isPaddy(x+i,z+k))) farm++; else if(c===1) wood++; } farm/=n; wood/=n; M.farm=farm; M.wood=wood;
  const shrine=!kami&&SAFE_ZONES.some(s=>dist(x,z,s.x,s.z)<s.r+(was==='mountain'?10:0));
  f.place=river?'river':shrine?'mountain':was==='field'&&farm>=A.field-A.slack?'field':was==='mountain'&&wood>=A.wood-A.slack?'mountain':farm>=A.field&&farm>=wood?'field':wood>=A.wood?'mountain':'normal';
  f.why.push(f.night?'夜':{river:'川の近く',mountain:shrine?'寺社':'まわりが山林',field:'まわりが田',normal:'通常'}[f.place]); M.area=f.danger?'danger':f.town?'town':f.place; return f; }
