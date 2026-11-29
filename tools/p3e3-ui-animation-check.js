// Exclusive to the UI-2 independent verification preview.
async function ui2PreviewCheckStart(){
  const scenario=$('shopCheckCase').value;
  if(!scenario.startsWith('ui2-')) return bagPreviewCheckStart();
  if(SHOP_PREVIEW.busy||REG.busy||P3A.busy) return;
  await shopPreviewStart();
  if(REG.cur!=='kamishihi'||!shopPreviewDoor()) return;
  inv.oldSnacks=5;
  foodAdd('preservedFood',5);
  prog.arms.axeStone=WEAPONS.axeStone.maxDur;
  P.hp=scenario==='ui2-full'?P.maxHp:P.maxHp*.5;
  P.st=scenario==='ui2-full'?STAM.max:STAM.max*.5;
  P.full=scenario==='ui2-full'?100:55;
  bagReset();
  prog.bag.mode=scenario==='ui2-manual'?'manual':'auto';
  prog.bag.belt[0]='oldSnacks';
  prog.bag.belt[1]='preservedFood';
  prog.bag.belt[2]='axeStone';
  saveGame();
}
