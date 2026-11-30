// 独立検証版だけの開始条件。工事や依頼そのものは本編の処理で進める。
async function baseRecoveryCheckStart(){
  const stage=$('shopCheckCase').value, hall=stage==='hall-event';
  const built=(id,done=1,h=0)=>({dl:{...P3C_FAC[id].cost},h:done?P3C_FAC[id].hours:h,done});
  const accepted=(id,steps=[],done=0)=>{
    const r=p3cReqFresh(P3C_REQ_BY[id]);
    r.a=1; r.r=done;
    for(const i of steps) r.s[i]=1;
    return r;
  };
  if(!(await baseRecoveryPreviewStart((p,c)=>{
    if(hall){
      delete p.e3.hall.damage;
      delete p.e3.survivors;
      Object.assign(p.hq,{sv:[1,1,1],talk:1,plan:1,visited:1,beasts:1});
      return;
    }
    if(stage==='before') return;
    if(stage==='rescued') return;
    Object.assign(p.hq,{sv:[1,1,1],talk:1,plan:1,visited:1,beasts:1});
    if(stage==='established') return;

    p.rep.storage=[1,1,1]; p.rep.workshop=[1,1,1];
    Object.assign(c.sumie,{done:1,met:1,hits:3});
    Object.assign(c.rio,{met:1,shelf:1,talk:1,parts:[1,1],fixed:1,done:1});
    if(stage==='legacy'){ delete p.e3.survivors; return; }

    c.admissions={sumie:0,rio:0};
    prog.f10.tod=P3C.work[0]+P3B.hour;
    if(stage==='materials') return;
    if(stage==='building'){
      c.job.sumie='b:housing'; c.fac.housing=built('housing',0,1.5); return;
    }
    c.fac.housing=built('housing');
    p3cApplyAdmissions();
    if(stage==='pair') return;
    if(stage==='quest'){ c.req.trace=accepted('trace',[0]); return; }

    c.fac.defense=built('defense');
    c.req.trace=accepted('trace',stage==='near2'?[0,1,2]:[0,1,2,3],stage==='near2'?0:1);
    if(stage==='near2') return;

    c.lv=2;
    if(stage==='expanded') return;
    p3cApplyAdmissions();
    c.fac.haul=built('haul');
    c.job['refuge-back']='w:haul';
  },hall))) return;

  if(hall){
    const spot=P3A.interior.marks.find(mark=>mark.hallSearch?.id==='damage');
    survivorsPreviewPlace({x:spot.x,z:spot.z-1.02},spot);
  }else if(!['before','rescued'].includes(stage)){
    for(const k of ['wood','stone','iron','rope','straw','bamboo','hide','oldParts']) inv[k]=24;
    const door=P3A.doors.find(d=>d.id==='hq');
    await p3aEnter(door);
    const mark=P3A.interior?.marks.find(m=>m.id==='mgmt');
    if(mark) survivorsPreviewPlace({x:mark.x,z:mark.z-0.8},mark);
  }
  saveGame();
  if(stage==='legacy'||stage==='expanded') continueGame();
}
