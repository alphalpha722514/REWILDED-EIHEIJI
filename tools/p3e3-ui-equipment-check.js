// Test fixtures live only in the independent equipment preview.
async function ui3PreviewCheckStart(){
  const scenario=$('shopCheckCase').value;
  if(!scenario.startsWith('ui3-')) return ui2PreviewCheckStart();
  if(SHOP_PREVIEW.busy||REG.busy||P3A.busy) return;
  await shopPreviewStart();
  if(REG.cur!=='kamishihi'||!shopPreviewDoor()) return;

  const gear=prog.gear;
  const sets={
    'ui3-blue':['blue','blue','blue','blue'],
    'ui3-raw':['raw','raw','raw','raw'],
    'ui3-mixed':['forest','raw','tracker','blue'],
    'ui3-owned':[null,'work',null,'work'],
  };
  for(const [i,part] of G47S.entries()){
    const set=sets[scenario]?.[i];
    gear.equip[part]=set?set+'_'+part:null;
  }
  if(scenario!=='ui3-empty'){
    gear.owned=Object.keys(G47);
    for(const id of ['axeStone','bamboo','scNata','rwAxe']) prog.arms[id]=WEAPONS[id].maxDur;
    equipArm(scenario==='ui3-blue'?'scNata':scenario==='ui3-raw'?'rwAxe':'nata1');
  }else{
    equipUnarmed();
    prog.arms={};
    refreshWeaponMesh();
  }
  f47ApplyVisual();
  P.maxHp=f31MaxHp(prog.level);
  P.hp=Math.min(P.hp,P.maxHp);
  bagReset();
  saveGame();
}
