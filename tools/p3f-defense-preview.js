// 2026-12-11：移動の速さ（PC 実機検収で採用。値は本編の PAR_SPEED。押すと従来の速さと比べられる）
// 試遊で用意するのは開始時の所持品・進行・現在地。戦闘と会話は本編の処理で進む。
// 施設の確認の状態では、見張りの報告（襲撃の開始）を出さない。試遊版だけの変更で、本編は変えない。
let defensePreviewFacility=false;
const defensePreviewCanReport=p3fCanReport;
p3fCanReport=function(...a){ return defensePreviewFacility?false:defensePreviewCanReport(...a); };
function defensePreviewState(stage){
  switch(stage){
    case 'legacy': return null;
    case 'small': return p3fLoad({step:'small1'});
    case 'prep': return p3fLoad({step:'main',encounter:'prep',left:1.5*P3B.hour});
    case 'wave1': return p3fLoad({step:'main',encounter:'ready'});
    case 'wave3': {
      // 第1・2波の全枠と第3波の見張りだけを撃破済みにする。
      const prior=P3F_MAIN.waves.slice(0,2).flat().concat([P3F_MAIN.waves[2][0]]);
      const kills=prior.map(([role])=>({hide:role==='mutant'?3:1,meat:false}));
      return p3fLoad({step:'main',encounter:'ready',fight:{wave:2,gate:96,kills},
        damage:{left:25,right:50},trap:'sprung'});
    }
    case 'retry': return p3fLoad({step:'main',encounter:'retry',damage:{left:50},trap:'sprung'});
    case 'postwar': return p3fLoad({step:'postwar',damage:{left:25,right:50},trap:'sprung'});
    case 'absent':
    case 'council': return p3fLoad({step:'council',damage:{left:25,right:50},trap:'sprung'});
    case 'steel':
    case 'counter': return p3fLoad({step:'counter',damage:{left:25,right:50},trap:'sprung'});
    // 施設の確認（2026-12-02 総監督の指示）：本隊の報告前・設備は無傷・罠は設置済み。鋼材強化の有無だけを変える。
    case 'duel1':
    case 'duel2': return p3fLoad({step:'main'});
    // 2026-12-03：設備とスズキの近くで戦う（左柵は傷んでいて修理できる・スズキは同行・襲撃は起きない）
    case 'mixed': return p3fLoad({step:'main',damage:{left:50}});
    case 'complete': return p3fLoad({step:'main',trap:'armed'});
    case 'complete-steel': return p3fLoad({step:'main',trap:'armed',reinforced:{left:true,right:true}});
    default: return p3fLoad({step:'main'});
  }
}

async function defensePreviewStart(){
  const stage=$('shopCheckCase')?.value||'main';
  const facility=stage==='complete'||stage==='complete-steel', duel=stage==='duel1'||stage==='duel2', mixed=stage==='mixed';
  defensePreviewFacility=facility||duel||mixed;
  if(!(await worldPreviewStart(stage==='steel'||facility?3:2,(p,c)=>{
    c.hint=c.hint2=1; // 救助済みの住民を探す案内は既読。
    if(stage==='steel'||facility){
      c.fac.works=worldPreviewCompleted('works');
      c.req.spindle=worldPreviewReport('spindle');
    }
  }))) return;
  inv.wood=4; inv.rope=2;
  foodAdd('onigiri',2);
  if(stage==='steel') inv.steel=2;
  if(stage==='absent'||duel){
    // 戦闘の比較は主人公とサルだけで比べる（スズキは光明寺で待機）。
    // 仲間の進行を保ち、光明寺に待機している状態を通常の読込処理で作る。
    szApplyLoad({v:1,joined:true,order:'wait',region:'komyoji',
      x:PSPAWN.x,z:PSPAWN.z,wx:PSPAWN.x,wz:PSPAWN.z});
  }
  const progress=prog.chapter2.progress, state=defensePreviewState(stage);
  if(state) progress.p3f=state;
  else {
    delete progress.p3f;
    if(!saveGame()){ toast('旧セーブを保存できませんでした',true); return; }
    continueGame();
    while(REG.busy) await nextFrame();
    if(REG.cur!=='kamishihi') return;
  }
  if(stage==='council'||stage==='absent'){
    // 退出先を本部の玄関にしてから、通常の遷移でホールへ入る。
    await p3aEnter(P3A.doors.find(door=>door.id==='hq'));
    survivorsPreviewPlace({x:P3F_HALL.x,z:P3F_HALL.z-1},P3F_HALL);
  }else if(mixed){
    // 設備とスズキの近くで戦う：左柵の内側に立ち、スズキがついて来る。柵の外（西）から通常猿2体が来る。
    // 戦っている間は修理・指示・調べるの帯は出ない（近くに向かってくる敵がいない時は出る）。
    const L=P3F_SITE.left, sp=stfSpot(L.x+2.4,L.z+2.2);
    survivorsPreviewPlace({x:sp.x,z:sp.z},{x:L.x-10,z:L.z+2});
    szApplyLoad({v:1,joined:true,order:'follow',region:'kamishihi',x:sp.x+1.2,z:sp.z+1.0,wx:sp.x+1.2,wz:sp.z+1.0});
    defensePreviewDuel(2,'mixed');
  }else if(duel){
    // 戦闘の比較：前庭で通常猿1体か2体と戦う（襲撃は起きない）。装備は試遊版の鍛えた鉈と初期の服。
    const t=P3F_SITE.tower;
    survivorsPreviewPlace({x:t.x-3,z:t.z-1.5},P3F_SITE.left);
    defensePreviewDuel(stage==='duel2'?2:1,'tower');
  }else if(facility){
    // 明るい時間に、本部入口の前（拠点の中）から前庭と見張り台の方を向いて始める。
    const e=P3F_MAIN.entry;
    survivorsPreviewPlace({x:e.x,z:e.z-3},P3F_SITE.tower);
    toast('施設の確認：襲撃は起きません。外周の柵・3つの門・各施設を見て回れます');
  }else{
    const site=stage==='steel'?P3F_SITE.left:P3F_SITE.tower;
    survivorsPreviewPlace({x:site.x-1,z:site.z},site);
  }
  if(stage==='retry') stats.deaths=1;
  p3cDefenseVis();
  if(!saveGame()) toast('試遊の開始状態を保存できませんでした',true);
  p3fTick(0);
}

// 戦闘の比較（2026-12-02）：同じ場所・同じ装備で、通常猿を出し直せる。敵の体力と攻撃力は本編のまま。
let defensePreviewDuelAt='tower';
function defensePreviewDuel(n,at=defensePreviewDuelAt){
  for(const e of enemies.slice()) if(e.mode==='duel'&&!e.removed) removeEnemy(e); // removeEnemy は配列から外すので写しで回す
  defensePreviewDuelAt=at;
  const t=P3F_SITE.tower, L=P3F_SITE.left;
  for(let i=0;i<n;i++){
    const spot=at==='mixed'?stfSpot(L.x-9+i*1.5,L.z+1-i*4):stfSpot(t.x-9+i*2.5,t.z-4-i*1.5);
    const e=spawnEnemy('monkey',spot.x,spot.z,'duel',{aggro:true});
    setState(e,'kite'); e.atkT=1.2+i*0.8;
  }
  defensePreviewDuelN=n; if(typeof defensePreviewProtoLabel==='function') defensePreviewProtoLabel(); // 2026-12-12：出し直しのボタンを、決闘が始まった時に押せるようにする（前は別の切り替えを押すまで押せなかった）
}
let defensePreviewDuelN=0;
function defensePreviewProtoLabel(){
  const b=$('combatProto'); if(b) b.textContent=COMBAT_PROTO.on?'サルの動き：比較試作（予兆が長い・空振りで隙）':'サルの動き：現行';
  const k=$('atkProto'); if(k) k.textContent=ATK_PROTO.on?'鉈の一撃：比較試作（音 案'+ATK_PROTO.snd+(ATK_PROTO.snd==='C'?'＝新しい推薦':'＝前の推薦')+'・火花・体の弾み・主要ポーズ・接地）':'鉈の一撃：現行';
  const mv=$('atkMove'); if(mv){ mv.disabled=!ATK_PROTO.on; mv.textContent=ATK_PROTO.move?'攻撃の前進：移動を伴う案（案B・比べる用）':'攻撃の前進：今の移動量（案A）'; }
  const st=$('atkStance'); if(st){ st.disabled=!ATK_PROTO.on; st.textContent='戦闘の構え：案'+ATK_PROTO.stance+({A:'（機敏な警戒型・推薦）',B:'（力強い対峙型）',C:'（落ち着いたサバイバー型）'}[ATK_PROTO.stance]||''); }
  const pr=$('parProto'); if(pr&&typeof PAR!=='undefined') pr.textContent=PAR.on?'PA-R の動き：採用・有効（既定。2026-12-11 の検収で合格）':'PA-R の動き：無効＝旧仕様（第92回までの動き・比べる用）';
  const sp=$('parSpeed'); if(sp&&typeof PAR_SPEED!=='undefined'){ sp.disabled=!PAR.on; sp.textContent=PAR_SPEED.on?'移動の速さ：採用（既定。歩き 約1.51m/s・警戒歩行 約1.24m/s。走りは同じ）':'移動の速さ：従来＝旧仕様（歩き・警戒歩行 約2.48m/s。比べる用）'; }
  const as=$('atkSnd'); if(as&&typeof ATK_SND!=='undefined') as.textContent='打撃音：'+({C:'採用の案C（既定。2026-12-14 総監督が正式採用）',proto:'前の動き＝比較試作に従う（比べる用。今は'+(ATK_PROTO.on?'案'+ATK_PROTO.snd:'前の音')+'）',cur:'前の音（比べる用）'}[ATK_SND.hit]||ATK_SND.hit)+'。風切り音などは変わらない';
  const r=$('combatRespawn'); if(r) r.disabled=!defensePreviewDuelN;
}
if($('combatProto')){
  // 2026-12-05：独立検証版は、開いた時から鉈の比較試作（推薦版：音 案C・主要ポーズ・接地・構え）を有効にする。押すと 案B の音 → 現行（基準版）と切り替わる
  ATK_PROTO.on=true; ATK_PROTO.snd='C';
  $('combatProto').onclick=()=>{ COMBAT_PROTO.on=!COMBAT_PROTO.on; COMBAT_PROTO.whiffs=0; defensePreviewProtoLabel(); };
  // 押すたびに：現行 → 試作（音 案C）→ 試作（音 案B）→ 現行（2026-12-03。案B と案C を同じ場面で聞き比べる）
  $('atkProto').onclick=()=>{ if(!ATK_PROTO.on){ ATK_PROTO.on=true; ATK_PROTO.snd='C'; } else if(ATK_PROTO.snd==='C') ATK_PROTO.snd='B'; else { ATK_PROTO.on=false; ATK_PROTO.snd='C'; ATK_PROTO.move=false; ATK_PROTO.stance='A'; } defensePreviewProtoLabel(); };
  // 2026-12-04：攻撃の前進（案A＝今の移動量／案B＝体の動きに合わせて前へ進む。比べる用。既定は案A）。比較試作が有効な時だけ
  if($('atkMove')) $('atkMove').onclick=()=>{ if(!ATK_PROTO.on) return; ATK_PROTO.move=!ATK_PROTO.move; defensePreviewProtoLabel(); };
  // 2026-12-05：戦闘の構えの3案（A 機敏な警戒型＝推薦・B 力強い対峙型・C 落ち着いたサバイバー型）を比べる。比較試作が有効な時だけ
  if($('atkStance')) $('atkStance').onclick=()=>{ if(!ATK_PROTO.on) return; ATK_PROTO.stance={A:'B',B:'C',C:'A'}[ATK_PROTO.stance]||'A'; defensePreviewProtoLabel(); };
  // 2026-12-13：打撃音だけの切り替え（比較試作に従う → 今の音 → 案C だけ → 比較試作に従う）。火花・体の弾み・カメラ・主要ポーズ・接地・構えは変わらない（tools/par100/couple.py）。保存しない
  // 2026-12-14：案C の打撃音を正式採用。切り替えは開発者用の欄へ移し、打撃音だけを 採用の案C → 前の動き（比較試作に従う）→ 前の音 → 採用 と比べる。風切り音・火花・体の弾み・カメラ・構えは変わらない。保存しない
  if($('atkSnd')&&typeof ATK_SND!=='undefined') $('atkSnd').onclick=()=>{ ATK_SND.hit={C:'proto',proto:'cur',cur:'C'}[ATK_SND.hit]||'C'; defensePreviewProtoLabel(); };
  // 2026-12-15：第一段攻撃の完成仕様（斬撃 案4・照準の補助の微強化・右後方25°の戦闘カメラ）を採用したので、前の仕様との比較は開発者用の欄だけ（保存しない）
  const devT=(id,lab,fn)=>{ const b=$(id); if(!b) return; const up=()=>{ b.textContent=lab(); }; b.onclick=()=>{ fn(); up(); }; up(); };
  if(typeof PAR_SLASH!=='undefined') devT('slashOld',()=>'斬撃：'+(PAR_SLASH.v===4?'採用の案4（既定）':'前の F2（案'+PAR_SLASH.v+'・比べる用）'),()=>{ PAR_SLASH.v=PAR_SLASH.v===4?0:4; });
  if(typeof AIM_AST!=='undefined') devT('aimOld',()=>'照準の補助：'+(AIM_AST.v?'採用の微強化（届く範囲は 50°・既定）':'前の 40°（比べる用）'),()=>{ AIM_AST.v=AIM_AST.v?0:1; });
  if(typeof CAM_CMP!=='undefined') devT('camOld',()=>'戦闘カメラ：'+(CAM_CMP.yawOff===25?'採用の右後方25°（既定）':'前の真後ろ（比べる用）'),()=>{ CAM_CMP.yawOff=CAM_CMP.yawOff===25?0:25; });
  $('combatRespawn').onclick=()=>{ if(!defensePreviewDuelN) return; defensePreviewDuel(defensePreviewDuelN); P.hp=P.maxHp; toast('通常猿を出し直した（体力は満タン）'); };
  // 2026-12-05：PA-R の最初の試作（鍛えた鉈 Lv2 の待機・歩き・止まる・構え・1段目・戻り）。独立検証版は開いた時から有効。押すと第92回までの動きと切り替わる
  // 2026-12-12：PA-R は本編の既定になった（index.html の PAR.on=true）。ここでは念のため既定へそろえるだけ。比べる切り替えは開発者用の欄（閉じた details）へ移した。保存しないので、読み直すと既定に戻る
  if(typeof PAR!=='undefined'&&$('parProto')){ PAR.on=true; $('parProto').onclick=()=>{ PAR.on=!PAR.on; defensePreviewProtoLabel(); }; }
  // 2026-12-11：移動の速さ。開いた時は採用の速さ（PC 実機検収で総監督が選んだ改善案）。押すと 採用 ⇄ 従来。走り・戦闘走行は同じ速さ
  if(typeof PAR_SPEED!=='undefined'&&$('parSpeed')){ $('parSpeed').onclick=()=>{ if(!PAR.on) return; PAR_SPEED.on=!PAR_SPEED.on; defensePreviewProtoLabel(); }; }
  // 2026-12-11（第96回の最終改善比較）：1段目の比較。開いた時は A（852ae33 の現行。独立審査で B より上）。押すと A → B（斬撃の流線と攻撃の始まりのなめらかさ。命中は現行と同じ）→ C（B＋命中の曲線の位相の比較試験。命中の性能が少し違う。正式ではない）
  // 2026-12-11（全身動作の再建試験）：D＝PAR_BODY97（支持の計画・部位ごとの曲線・腕の IK・頭の注意の4層で作る1段目。命中は現行と同じ。構えからの攻撃だけ。走りからは現行の作り）。
  // 2026-12-12（PA-R E）：E＝PAR_BODYE（右手・右足の斜め斬撃。見た目だけ。構えからだけ）、EB＝E＋判定の仮設計 B（E の見える刃の通り道を判定に使う PAR_HITE。命中の性能が変わる・検証用）。
  // 判定の切り替えは別のボタンにしない（ボタンを足すと一時停止の画面の並びが変わり、tests/p3f-combat-ui-browser.py の横画面の止めるが効かなくなった：docs/par/slash98.md §12）。
  // 2026-12-12（E-Final）：「1段目の比較」は今の検証対象だけ（A → F0＝E1 → F2＝E1＋斬撃・命中の演出 → A。2026-12-14 に F1 を開発者用へ移した）。命中の判定はどれも A と同じ。
  // 前の候補（B・C・D・E・E＋判定B・E1＋判定B・E2・E2＋判定B）は開発者用の閉じた欄の「1段目の前の候補」で選ぶ（ボタンを一時停止の画面の表に足すと KI-12 が出たので、閉じた欄の中に置く）。
  if($('n1Cmp')&&typeof PAR_N1FX!=='undefined'){ const has97=typeof PAR_BODY97!=='undefined', hasE=typeof PAR_BODYE!=='undefined'&&typeof PAR_HITE!=='undefined';
    const cur=()=>{ if(hasE&&PAR_BODYE.on){ if(PAR_BODYE.fx2) return 'F2'; if(PAR_BODYE.v>=2) return 'F1'; const k=(PAR_BODYE.v>=1?(PAR_BODYE.fx?'E2':'E1'):'E')+(PAR_HITE.on?'B':''); return k==='E1'?'F0':k; }
      return has97&&PAR_BODY97.on?'D':PAR_HITPHASE.on?'C':(PAR_N1FX.trail?'B':'A'); };
    const NAME={A:'A（現行 852ae33）',F0:'F0＝E1（勢いの速度配分。見た目だけ）',F1:'F1（空いた手の試作・関節の主要ポーズ。独立審査で不採用）',F2:'F2（F0＝E1 の体＋斬撃の演出の作り直し・命中の印・踏み込みの音。命中の判定は同じ）',
      B:'B（流線・始まりのなめらかさ）',C:'C（比較試験：命中の位相を遅らせる。命中の性能が少し違う）',D:'D（全身動作の再建試験）',E:'E（右手・右足の斜め斬撃）',EB:'E＋判定 B（命中の性能が変わる・検証用）',E1B:'E1＋判定 B（検証用）',E2:'E2（E1＋前の流線・音の時刻）',E2B:'E2＋判定 B（検証用）'};
    const set=n=>{ PAR_N1FX.trail=PAR_N1FX.ease=(n==='B'||n==='C'); PAR_HITPHASE.on=(n==='C'); if(has97) PAR_BODY97.on=(n==='D'); if(hasE){ PAR_BODYE.on=n[0]==='E'||n[0]==='F'; PAR_BODYE.v=n[0]==='F'?(n==='F1'?2:1):(n.startsWith('E1')||n.startsWith('E2'))?1:0; PAR_BODYE.fx=n.startsWith('E2'); PAR_BODYE.fx2=(n==='F2'); PAR_HITE.on=n[0]==='E'&&n.length>1&&n.endsWith('B'); } };
    NAME.F2='F2＝採用版（E1＋斬撃 案4。2026-12-15 正式採用・既定）';
    const lab=()=>{ const c=cur(); $('n1Cmp').textContent='1段目：'+(NAME[c]||c); const o=$('n1Old'); if(o) o.textContent='1段目の前の候補：'+(['A','F0','F2'].includes(c)?'選んでいない':NAME[c]); };
    // 2026-12-15：採用版が既定になったので、この切り替えは開発者用の欄へ移した。押すたびに 採用版 F2 → 前の A → F0（E1 の体だけ・前の流線）→ 採用版
    $('n1Cmp').onclick=()=>{ const n={F2:'A',A:'F0',F0:'F2'}[cur()]||'F2'; set(n); lab(); }; // 2026-12-14：F1（空いた手の試作）は独立審査で3方式とも通らなかったので、通常の欄から外して開発者用の「前の候補」へ
    if($('n1Old')) $('n1Old').onclick=()=>{ const L=[hasE?'F1':null,'B','C',has97?'D':null,hasE?'E':null,hasE?'EB':null,hasE?'E1B':null,hasE?'E2':null,hasE?'E2B':null].filter(Boolean), c=cur(), i=L.indexOf(c); set(i<0?L[0]:(i+1<L.length?L[i+1]:'A')); lab(); };
    lab(); }
  // 2026-12-11（第96回の検証・分析用）：命中の判定（swingPts の刃先＝赤、刃元〜刃先の線＝薄い赤）と、見える鉈の刃先（青）の軌道を重ねて描く。
  // 命中の処理は読むだけで変えない。既定は表示しない。攻撃ごとに描き直し、次の攻撃まで残す。
  if($('hitViz')){ const HV={on:false,g:null,n:0,last:null};
    const mk=c=>{ const geo=new THREE.BufferGeometry(); geo.setAttribute('position',new THREE.BufferAttribute(new Float32Array(3*96),3)); geo.setDrawRange(0,0);
      const l=new THREE.Line(geo,new THREE.LineBasicMaterial({color:c,depthTest:false,transparent:true,opacity:.95})); l.frustumCulled=false; l.renderOrder=999; HV.g.add(l); return l; };
    const label=()=>{ $('hitViz').textContent=HV.on?'判定と刃の軌道：表示（赤＝判定の刃先・青＝見える刃先）':'判定と刃の軌道：表示しない'; };
    const vb=new THREE.Vector3(), vt=new THREE.Vector3();
    const tick=()=>{ requestAnimationFrame(tick); if(!HV.on||!HV.g) return; const a=P.atk; if(!a) return;
      if(a!==HV.last){ HV.last=a; HV.n=0; }
      if(HV.n>=96) return; const s=swingPts(a,a.t);
      HV.hit.geometry.attributes.position.setXYZ(HV.n,s[2].x,s[2].y,s[2].z);
      if(typeof parN1Trail==='function'&&weaponMesh&&weaponMesh.visible){ parN1Trail(vb,vt); } else { vt.copy(s[2]); }
      HV.vis.geometry.attributes.position.setXYZ(HV.n,vt.x,vt.y,vt.z);
      const q=HV.seg.geometry.attributes.position; q.setXYZ(0,s[1].x,s[1].y,s[1].z); q.setXYZ(1,s[2].x,s[2].y,s[2].z);
      HV.n++; for(const l of [HV.hit,HV.vis]){ l.geometry.setDrawRange(0,HV.n); l.geometry.attributes.position.needsUpdate=true; } HV.seg.geometry.setDrawRange(0,2); q.needsUpdate=true; };
    $('hitViz').onclick=()=>{ HV.on=!HV.on; if(HV.on&&!HV.g){ HV.g=new THREE.Group(); scene.add(HV.g); HV.hit=mk(0xff2020); HV.vis=mk(0x2090ff); HV.seg=mk(0xff9a9a); requestAnimationFrame(tick); } if(HV.g) HV.g.visible=HV.on; label(); };
    label(); }
  defensePreviewProtoLabel();
}
// 2026-12-05（独立検証版だけ）：ゲームの中の音を直接録る（画面の録画の音と比べて、録画の時に音が変わる原因を切り分ける）。
// 録るのはゲームの音の最後の出口（効果音の master・BGM・環境音・車）だけ。マイクは使わない。録った音はこの端末に保存するだけで、どこへも送らない。
const DPREC={rec:null,dest:null,chunks:[],url:null,t0:0};
function defensePreviewRecInfo(){ const i=$('audioRecInfo'); if(!i||typeof AC==='undefined') return;
  const d=AC&&AC.destination; i.textContent=AC?`音の状態 ${AC.state}・${AC.sampleRate}Hz・出力 ${d.channelCount}ch（最大 ${d.maxChannelCount}）・遅れ ${Math.round((AC.baseLatency||0)*1000)}/${Math.round((AC.outputLatency||0)*1000)}ms`:'音はまだ始まっていない（画面に触れると始まる）'; }
if($('audioRec')){
  $('audioRec').onclick=()=>{ audioInit(); const b=$('audioRec'), s=$('audioRecSave');
    if(DPREC.rec){ DPREC.rec.stop(); return; }
    if(!AC||typeof MediaRecorder==='undefined'){ toast('この端末ではゲームの中の録音ができない'); return; }
    if(!DPREC.dest){ DPREC.dest=AC.createMediaStreamDestination(); for(const n of [master,AU.bgm,AU.amb,AU.car]) if(n) n.connect(DPREC.dest); }
    const type=['audio/mp4','audio/webm;codecs=opus','audio/webm'].find(t=>MediaRecorder.isTypeSupported&&MediaRecorder.isTypeSupported(t))||'';
    DPREC.chunks=[]; const r=new MediaRecorder(DPREC.dest.stream,type?{mimeType:type,audioBitsPerSecond:192000}:undefined);
    r.ondataavailable=e=>{ if(e.data.size) DPREC.chunks.push(e.data); };
    r.onstop=()=>{ const blob=new Blob(DPREC.chunks,{type:r.mimeType||type||'audio/mp4'}); if(DPREC.url) URL.revokeObjectURL(DPREC.url); DPREC.url=URL.createObjectURL(blob);
      const ext=/webm/.test(blob.type)?'webm':'m4a'; s.href=DPREC.url; s.download=`game-audio-${Math.round((performance.now()-DPREC.t0)/1000)}s.${ext}`; s.hidden=false;
      DPREC.rec=null; b.textContent='ゲームの音を録る（開発用）'; toast(`録った音：${(blob.size/1024).toFixed(0)}KB（${blob.type}）`); };
    r.start(250); DPREC.rec=r; DPREC.t0=performance.now(); s.hidden=true; b.textContent='録音を止める'; defensePreviewRecInfo(); toast('ゲームの中の音を録っている（マイクは使わない）'); };
  defensePreviewRecInfo();
}
