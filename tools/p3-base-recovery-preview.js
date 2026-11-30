// 通常試遊版は3人の安全を確保した直後、本部の入口前から始める。
async function baseRecoveryPreviewStart(prepare,visitHall=false){
  if(!(await survivorsPreviewStart((e3,minute)=>{
    const state=e3.survivors=p3e5Load();
    for(const clue of P3E5_TRAIL) state.clues[clue.id]=minute;
    for(const guard of P3E5_GUARDS) state.guards[guard.id]=1;
    for(const person of P3E5_PEOPLE) state.people[person.id]=3;
    const p=p3bState(), fresh=p3Fresh();
    p.hq=fresh.hq;
    p.rep=fresh.rep;
    prog.p3c=p3cFresh();
    prepare?.(p,prog.p3c);
  },visitHall))) return false;
  if(visitHall) return true;
  const door=P3A.doors.find(d=>d.id==='hq'), point=door&&shopPreviewEntrance(door);
  if(!point){ toast('拠点本部の入口前に立てる場所が見つかりませんでした。',true); return false; }
  survivorsPreviewPlace(point,door);
  saveGame();
  toast('住民3人の安全を確保した。スズキと拠点本部を調べよう。');
  return true;
}
