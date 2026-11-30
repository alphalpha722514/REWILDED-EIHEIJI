// 独立検証版だけに含める試遊開始条件。
async function survivorsPreviewCheckStart(){
  const stage=$('shopCheckCase').value;
  const enterHall=['hall-event','before-search'].includes(stage);
  if(!(await survivorsPreviewStart((e3,minute)=>{
    if(stage==='hall-event') delete e3.hall.damage;
    if(['trail','hideout','testimony','combat','clear','rescued'].includes(stage)){
      const state=e3.survivors=p3e5Load();
      const clues=stage==='trail'?P3E5_TRAIL.slice(0,2):P3E5_TRAIL;
      for(const clue of clues) state.clues[clue.id]=minute;
      if(['testimony','combat','clear','rescued'].includes(stage)) state.people.hideout=stage==='testimony'?1:3;
      if(['clear','rescued'].includes(stage)) for(const guard of P3E5_GUARDS) state.guards[guard.id]=1;
      if(stage==='rescued') for(const person of P3E5_PEOPLE) state.people[person.id]=3;
    }
  },enterHall))) return;
  if(stage==='trail') survivorsPreviewPlace(P3E5_TRAIL[2]);
  if(stage==='testimony') survivorsPreviewPlace(P3E5_HOME_CHECK);
  if(['hideout','combat','clear','rescued'].includes(stage)){
    const door=p3e5Door(stage==='hideout'?'hideout':'refuge');
    const place=door&&shopPreviewEntrance(door);
    if(!place){ toast('検証地点の入口に立てませんでした。',true); return; }
    survivorsPreviewPlace(place,door);
    if(stage!=='combat') await p3aEnter(door);
  }
  if(stage==='hall-event'){
    const mark=P3A.interior.marks.find(m=>m.hallSearch?.id==='damage');
    survivorsPreviewPlace({x:mark.x,z:mark.z-1.02},mark);
  }
  saveGame();
  if(stage==='legacy'){
    const data=readSave();
    if(!data){ toast('旧セーブ検証用の保存が見つかりませんでした。',true); return; }
    delete data.p3.e3.survivors;
    try{ localStorage.setItem(SAVE_KEY,JSON.stringify(data)); }
    catch(error){ toast('旧セーブ検証用の保存が書き込めませんでした。',true); return; }
    continueGame();
  }
}
