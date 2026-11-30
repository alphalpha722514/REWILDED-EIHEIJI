// 検収用HTMLから始めると、集会所の重要資料2点を読み終えた直後に立つ。
function survivorsPreviewPlace(point,target=point){
  P.x=P._px=point.x; P.z=P._pz=point.z; P.lvx48=P.lvz48=0;
  P.facing=Math.atan2(target.x-point.x,target.z-point.z);
  setCam(P.facing);
  p3aSzFollow();
}
async function survivorsPreviewStart(prepare,enterHall=false){
  if(!(await hallPreviewStart({enter:enterHall,prepare(e3,minute){
    e3.hall.evacuees=minute; e3.hall.damage=minute;
    prepare?.(e3,minute);
  }}))) return false;
  // 検収時は第2章の既存装備と食料を少量持って始める。
  prog.arms.nata2=WEAPONS.nata2.maxDur; equipArm('nata2');
  foodAdd('preservedFood',4);
  saveGame();
  if(!enterHall) toast('集会所の記録から、住民の靴跡を探す');
  return true;
}
