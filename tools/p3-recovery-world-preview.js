// 検収用の開始地点。本編は従来の進行と解放条件を使う。
function worldPreviewCompleted(id){
  const F=P3C_FAC[id];
  return {dl:{...F.cost},h:F.hours,done:1};
}
function worldPreviewReport(id){
  const r=p3cReqFresh(P3C_REQ_BY[id]);
  r.a=r.r=1; r.s.fill(1);
  return r;
}
function worldPreviewLevel(p,c,lv){
  if(lv===0) return;
  Object.assign(p.hq,{sv:[1,1,1],talk:1,plan:1,visited:1,beasts:1});
  p.rep.storage=[1,1,1]; p.rep.workshop=[1,1,1];
  c.sumie={met:1,hits:3,done:1};
  c.rio={met:1,shelf:1,talk:1,parts:[1,1],fixed:1,done:1};
  c.admissions={sumie:0,rio:0};
  c.fac.housing=worldPreviewCompleted('housing');
  if(lv>=2){
    c.fac.defense=worldPreviewCompleted('defense');
    c.req.trace=worldPreviewReport('trace');
    c.lv=2;
  }
  p3cApplyAdmissions();
  if(lv>=3){
    for(const id of ['farm','garage','haul']) c.fac[id]=worldPreviewCompleted(id);
    c.req.lift=worldPreviewReport('lift');
    c.admissions.sumie=1;
    c.lv=3;
  }
}
async function worldPreviewStart(lv=2,prepare,after){
  if(!(await baseRecoveryPreviewStart((p,c)=>{
    worldPreviewLevel(p,c,lv);
    prepare?.(p,c);
  }))) return false;
  prog.f10.tod=P3C.work[0]+2*P3B.hour;
  f10LightNow();
  p3cDefenseVis(); p3cFac2Vis(); p3cResVis();
  if(after) await after();
  saveGame();
  toast('地図と拠点の管理で、復興段階と施設を確かめられます。');
  return true;
}
