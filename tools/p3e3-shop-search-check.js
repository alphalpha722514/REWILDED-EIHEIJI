// 独立検証版だけ。通常版と異なる保存領域で検証条件を用意する。
async function shopPreviewCheckStart() {
  if (SHOP_PREVIEW.busy || REG.busy || P3A.busy) return;
  const scenario = $('shopCheckCase').value;
  await shopPreviewStart();
  if (REG.cur !== 'kamishihi' || !shopPreviewDoor()) return;
  const done = p3bState().e3.shop, [h,m] = p3bClock();
  const stamp = h*60+m;
  if (scenario === 'notice' || scenario === 'hallKey') done[scenario] = stamp;
  if (scenario === 'beforeComplete' || scenario === 'complete') {
    for (const spot of P3E_SHOP_SEARCH) {
      if (scenario === 'beforeComplete' && spot.id === 'fridge') continue;
      done[spot.id] = stamp;
      for (const [id,n] of Object.entries(spot.give || {})) {
        if (FOODS[id]) foodAdd(id,n); else inv[id] += n;
      }
    }
  }
  if (scenario === 'snacks') {
    inv.oldSnacks = 3;
    P.hp = P.maxHp * 0.5;
    P.st = STAM.max * 0.5;
    P.stT = 0;
  }
  if (scenario === 'full') inv.supplies = 9999;
  saveGame();
  if (scenario === 'legacy') {
    const data = readSave();
    if (!data) { toast('旧セーブ検証用の保存が書き込めなかった',true); return; }
    delete data.p3.e3.shop;
    for (const id of Object.keys(SHOP_ITEMS)) if (id !== 'seed') delete data.inv[id];
    for (const w of ['hand','store']) delete data.f7[w].preservedFood;
    try { localStorage.setItem(SAVE_KEY,JSON.stringify(data)); }
    catch (error) { toast('旧セーブ検証用の保存が書き込めなかった',true); return; }
    continueGame();
  }
}
