// 独立検証版だけで使う。検証用の進行と備蓄を本編データと分離する。
async function hallPreviewCheckStart(){
  const scenario=$('shopCheckCase').value;
  const setup={
    enter:['first','evacuees','damage','complete'].includes(scenario),
    prepare(e3,minute){
      if(scenario==='locked'||scenario==='keyOnly') delete e3.shop.notice;
      if(scenario==='locked'||scenario==='noticeOnly') delete e3.shop.hallKey;
      if(scenario==='evacuees'||scenario==='damage') e3.hall[scenario]=minute;
      if(scenario==='complete'){
        for(const spot of P3E_HALL_SEARCH){
          e3.hall[spot.id]=minute;
          for(const [id,n] of Object.entries(spot.give||{})){
            if(FOODS[id]) foodAdd(id,n); else inv[id]+=n;
          }
        }
      }
    }
  };
  if(!(await hallPreviewStart(setup))||scenario!=='legacy') return;
  const data=readSave();
  if(!data){
    toast('旧セーブ検証用の保存が見つからなかった',true);
    return;
  }
  delete data.p3.e3.hall;
  try{ localStorage.setItem(SAVE_KEY,JSON.stringify(data)); }
  catch(error){ toast('旧セーブ検証用の保存が書き込めなかった',true); return; }
  continueGame();
}
