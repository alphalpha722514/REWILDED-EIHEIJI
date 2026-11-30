// 検収用HTMLだけに挿入する。本編の第2章を変更せず、集会所の入口から試せる。
async function hallPreviewStart({prepare,enter=false}={}){
  if(SHOP_PREVIEW.busy||REG.busy||P3A.busy) return false;
  await shopPreviewStart();
  if(REG.cur!=='kamishihi') return false;
  const door=P3A.doors.find(d=>d.id==='hall16'), point=door&&shopPreviewEntrance(door);
  if(!point){
    toast('集会所の入口前に立てる場所が見つかりませんでした',true);
    return false;
  }
  const e3=p3bState().e3, [h,m]=p3bClock(), minute=h*60+m;
  Object.assign(e3.shop,{notice:minute,hallKey:minute});
  prepare?.(e3,minute);
  P.x=P._px=point.x; P.z=P._pz=point.z; P.lvx48=P.lvz48=0;
  P.facing=Math.atan2(door.x-point.x,door.z-point.z);
  setCam(P.facing);
  shopPreviewShelter();
  p3aSzFollow();
  saveGame();
  if(enter) await p3aEnter(door);
  else if(p3eSearchReady()) toast('「調べる」で集会所に入れます');
  return true;
}
