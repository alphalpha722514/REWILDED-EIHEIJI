// Only injected into the isolated UI-1 test preview.
async function bagPreviewCheckStart(){
  const scenario=$('shopCheckCase').value;
  if(!scenario.startsWith('bag-')) return shopPreviewCheckStart();
  if(SHOP_PREVIEW.busy||REG.busy||P3A.busy) return;
  await shopPreviewStart();
  if(REG.cur!=='kamishihi'||!shopPreviewDoor()) return;
  if(scenario==='bag-empty'){
    for(const id of Object.keys(inv)) inv[id]=0;
    prog.f7=f7FromInv();
    prog.gear.owned=[];
    for(const slot of G47S) prog.gear.equip[slot]=null;
    equipUnarmed();
    prog.arms={};
    updHolster(); f47ApplyVisual();
  }else if(scenario==='bag-discard'){
    prog.f7.spoiled[0]=2;
    foodAdd('preservedFood',3);
    const [h,m]=p3bClock();
    p3bState().e3.shop.hallKey=h*60+m;
  }else{
    Object.assign(inv,{wood:420,iron:150,rope:18,seed:2,carrotSeed:3,cabbageSeed:4,supplies:10,
      fertilizer:6,farmTools:4,oldSnacks:6,stone:12,straw:4,bamboo:9});
    foodAdd('preservedFood',12);
    foodAdd('grilledVeg',2);
    prog.f7.spoiled[0]=2;
    prog.arms.axeStone=WEAPONS.axeStone.maxDur;
    for(const id of ['forest_head','forest_chest','blue_feet']) if(!prog.gear.owned.includes(id)) prog.gear.owned.push(id);
    const [h,m]=p3bClock();
    for(const id of ['notice','hallKey','photo','diary','letter']) p3bState().e3.shop[id]=h*60+m;
    P.hp=P.maxHp/2; P.st=STAM.max/2;
  }
  bagReset();
  if(!saveGame()){ toast('検証用セーブを作成できませんでした',true); return; }
  if(scenario==='bag-legacy'){
    const saved=readSave();
    delete saved.bag;
    try{ localStorage.setItem(SAVE_KEY,JSON.stringify(saved)); }
    catch(error){ toast('旧形式の検証用セーブを作成できませんでした',true); return; }
    continueGame();
  }
}
