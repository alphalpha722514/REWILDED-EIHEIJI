// 試遊で用意するのは開始時の所持品・進行・現在地。戦闘と会話は本編の処理で進む。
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
    default: return p3fLoad({step:'main'});
  }
}

async function defensePreviewStart(){
  const stage=$('shopCheckCase')?.value||'main';
  if(!(await worldPreviewStart(stage==='steel'?3:2,(p,c)=>{
    c.hint=c.hint2=1; // 救助済みの住民を探す案内は既読。
    if(stage==='steel'){
      c.fac.works=worldPreviewCompleted('works');
      c.req.spindle=worldPreviewReport('spindle');
    }
  }))) return;
  inv.wood=4; inv.rope=2;
  foodAdd('onigiri',2);
  if(stage==='steel') inv.steel=2;
  if(stage==='absent'){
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
  }else{
    const site=stage==='steel'?P3F_SITE.left:P3F_SITE.tower;
    survivorsPreviewPlace({x:site.x-1,z:site.z},site);
  }
  if(stage==='retry') stats.deaths=1;
  p3cDefenseVis();
  if(!saveGame()) toast('試遊の開始状態を保存できませんでした',true);
  p3fTick(0);
}
