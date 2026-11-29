// Integrated review fixtures. These functions are injected into the check preview only.
function uiIntegratedCheckStart(){
  const scenario=$('shopCheckCase').value;
  if(!scenario.startsWith('ui4-')&&!scenario.startsWith('ui6-')) return ui3PreviewCheckStart();
  return uiIntegratedSeed(scenario);
}
async function uiIntegratedSeed(scenario){
  if(SHOP_PREVIEW.busy||REG.busy||P3A.busy) return;
  await shopPreviewStart();
  if(REG.cur!=='kamishihi'||!shopPreviewDoor()) return;
  Object.assign(inv,{oldSnacks:6,supplies:10,wood:30});
  foodAdd('preservedFood',6);
  prog.f7.spoiled[0]=2;
  for(const id of ['axeStone','scNata','rwAxe']) prog.arms[id]=WEAPONS[id].maxDur;
  prog.gear.owned=Object.keys(G47);
  const [h,m]=p3bClock(), e3=p3bState().e3;
  for(const id of ['notice','hallKey','photo','diary','letter']) e3.shop[id]=h*60+m;
  prog.clues[0]=true;
  e3.s[7]=1;
  P.hp=P.maxHp/2; P.st=STAM.max/2;
  if(scenario==='ui4-journal'){
    prog.journal={last:'shop:notice',read:['shop:notice','shop:hallKey'],marks:['shop:notice','shop:diary']};
  }
  bagReset();
  if(!saveGame()){toast('検証用セーブを作成できませんでした',true);return;}
  if(scenario==='ui4-legacy'){
    const saved=readSave();
    delete saved.bag; delete saved.journal;
    try{localStorage.setItem(SAVE_KEY,JSON.stringify(saved));}
    catch(error){toast('旧形式の検証用セーブを作成できませんでした',true);return;}
    continueGame();
  }
}
