// 共通のゲーム処理で検証できるよう、開始時点の資材と位置だけを設定する。
function worldPreviewShore(){
  for(const mark of P3A.fishSpots||[]) for(let radius=0;radius<=8;radius++){
    for(let i=0;i<12;i++){
      const angle=i*TAU/12, x=mark.x+Math.cos(angle)*radius, z=mark.z+Math.sin(angle)*radius;
      if(!kamiReach(x,z)||p3dWater(x,z)||!szFree(x,z,0.36)) continue;
      const water=[[1.6,0],[-1.6,0],[0,1.6],[0,-1.6],[2.2,0],[-2.2,0],[0,2.2],[0,-2.2]].find(([dx,dz])=>p3dWater(x+dx,z+dz));
      if(water) return {x,z,target:{x:x+water[0],z:z+water[1]}};
    }
  }
  return null;
}
async function worldPreviewCheckStart(){
  const which=$('shopCheckCase').value;
  const levels={before:0,lv1:1,lv2:2,lv3:3,farm:2,fishing:1,cooking:2,truck:1,cargo:2,works:3,legacy:2};
  if(!(await worldPreviewStart(levels[which]??2,(p,c)=>{
    if(which==='farm'){
      c.fac.farm=worldPreviewCompleted('farm'); c.fac.haul=worldPreviewCompleted('haul');
      c.job.hideout='w:farm'; c.job['refuge-door']='w:haul';
    }else if(which==='cargo') c.fac.garage=worldPreviewCompleted('garage');
    else if(which==='works'){
      c.fac.works=worldPreviewCompleted('works'); c.req.spindle=worldPreviewReport('spindle');
    }else if(which==='legacy'){
      delete p.e3.survivors; delete c.admissions;
      c.fac.farm=worldPreviewCompleted('farm'); c.job.sumie='w:farm';
    }
  },async()=>{
    if(which==='farm') survivorsPreviewPlace(p3cHQLocal(-9,23),p3cDeliverySite('farm'));
    if(which==='fishing'){
      p3dState().rod.basic=1; inv.kawamushi=3;
      const bank=worldPreviewShore();
      if(bank) survivorsPreviewPlace(bank,bank.target);
    }
    if(which==='cooking'){
      const at=FAC.kama.pos;
      if(await regionTravel('komyoji',{x:at.x-1.8,z:at.z},{force:true})){
        prog.kama.built=1; facVis('kama'); inv.wood=10;
        for(const id of ['fAyu','fYamame','fKoi','fFuna','fNigoi','fUgui','zugani','rice','veg']) foodAdd(id,4);
      }
    }
    if(which==='truck'){
      const story=stfP(), t=trk();
      Object.assign(t,truckHome(),{region:'komyoji',found:false,repaired:false,fueled:false,parts:[],fuel:0,lv:0});
      story.departureComplete=false; truckLoadPos();
      await regionTravel('komyoji',{x:TRUCK.x-2,z:TRUCK.z},{force:true});
      for(const [id,n] of Object.entries(TRUCK_CFG.mats)) inv[id]=n;
    }
    if(which==='cargo'){
      const site=p3cDeliverySite('garage');
      Object.assign(trk(),{x:site.x,z:site.z,region:'kamishihi',gas:40});
      truckLoadPos();
      trk().bed.mats={wood:12,rope:6,iron:6};
      for(const id of ['wood','rope','iron','stone','charcoal','oldParts']) inv[id]=20;
      survivorsPreviewPlace(p3cHQLocal(24,25),site);
    }
    if(which==='works'){
      for(const id of ['wood','iron','hardwood','ore','steel','charcoal','hide','oldParts']) inv[id]=24;
      const armor='forest_chest'; if(!prog.gear.owned.includes(armor)) prog.gear.owned.push(armor);
      survivorsPreviewPlace(p3cHQLocal(-53,0),p3cDeliverySite('works'));
    }
  }))) return;
  if(which==='legacy') continueGame();
}
