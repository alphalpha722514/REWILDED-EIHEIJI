// Exercise the generated previews' HUD, real shop transitions and save/load in Node.
const assert = require('node:assert/strict');
const {openPage,go,html} = require('./p3e3-shop-startup.cjs');

const hallGoal = '集会所で上志比の異変に関する手掛かりを探す';
const warehouseGoal = '上志比復興：倉庫を直そう（1/3）';
const mapNotice = '地図に集会所の位置が記録された';
const finishNotice = 'よろず屋の全調査地点を確認した（12/12）';
const bothDialogue = '「集会所の場所も分かったし、鍵もある。次はそこを調べてみよう。」';

async function verify(variant,order,saved) {
  const markup = html(variant);
  const page = openPage(variant,markup,saved,{transitions:true});
  const game = page.game;
  const json = (expr,run=game) => JSON.parse(run('JSON.stringify('+expr+')'));
  const advance = n => { for(let i=0;i<n;i++) page.step(); };
  const dialog = () => {
    const lines = [];
    for(let i=0;i<5 && game("S.mode==='dialog'");i++) {
      lines.push(page.el('dlgText').textContent);
      advance(12);
      game('advanceDialog()');
    }
    assert.equal(game('S.mode'),'playing');
    return lines;
  };
  const notices = label => [...page.el('toasts').children].filter(el=>el.textContent===label).length;
  const spot = id => `P3E_SHOP_SEARCH.find(s=>s.id===${JSON.stringify(id)})`;
  const mark = id => `P3A.interior.marks.find(m=>m.id===${JSON.stringify(id)})`;
  const finish = id => game('p3eSearchFinish('+spot(id)+')');
  const hud = expected => {
    page.step();
    assert.equal(page.el('objText').textContent,expected,variant+' HUD');
  };
  const hallMapHighlight = () => game(`(()=>{
    const hall=p3cBld(16), marks=[];
    const c={save(){},restore(){},beginPath(){},moveTo(){},lineTo(){},closePath(){},fill(){},stroke(){},
      arc(x,z,r){marks.push([x,z,r,this.strokeStyle]);}};
    p3eOldMapDraw(REG.live,c,x=>x,z=>z,1,()=>{});
    return marks.some(([x,z,r,color])=>x===hall[0]&&z===hall[1]&&r===7&&color==='#8fe6dc');
  })()`);
  const point = ([,target]) => target;
  function checkOutside(page) {
    const run = page.game;
    const hall = json('p3cBld(16).slice(0,2)',run);
    assert.deepEqual(point(json('objective()',run)),{x:hall[0],z:hall[1]});
    const [x,z,yaw] = json('[P.x,P.z,cam.yaw]',run);
    const distance = Math.hypot(hall[0]-x,hall[1]-z);
    assert(distance>=5,'店先と案内先は5m以上離れている');
    const angle = Math.atan2(hall[0]-x,hall[1]-z)-yaw;
    const deg = Math.round(-Math.atan2(Math.sin(angle),Math.cos(angle))*180/Math.PI/5)*5;
    const meters = distance<100?Math.round(distance/5)*5:Math.round(distance/10)*10;
    const arrow = page.el('objDir');
    assert.equal(arrow.style.display,'');
    assert.equal(arrow.firstElementChild.style.transform,`rotate(${deg}deg)`);
    assert.equal(arrow.lastElementChild.textContent,`${meters}m`);
    console.log(`PASS ${variant} 店外の方向案内は建物#16（${deg}°、${meters}m）`);
  }

  await go(page,'btnNew',variant==='check'?'new':undefined);
  game('p3bState().rep.storage[0]=1');
  const reconstruction = json('p3bState().rep');
  hud(warehouseGoal);
  assert.equal(hallMapHighlight(),false);
  assert.equal(game('p3eSearchCount()'),0);
  await game('p3aEnter(shopPreviewDoor())');
  advance(15);
  assert.equal(game("P3A.inside && P3A.inId==='shop'"),true);
  assert.equal(finish(order[0]),true);
  dialog();
  hud(warehouseGoal);
  assert.equal(game('p3eSearchCount()'),1);
  assert.equal(hallMapHighlight(),order[0]==='notice');
  assert.equal(notices(mapNotice),order[0]==='notice'?1:0);
  console.log(`PASS ${variant} ${order[0]} のみ：既存目標を維持し、文書で地図を更新`);

  assert.equal(finish(order[1]),true);
  assert.equal(dialog().filter(t=>t===bothDialogue).length,1);
  assert.equal(game('p3eSearchCount()'),2);
  assert.equal(hallMapHighlight(),true);
  hud(hallGoal);
  assert.equal(point(json('objective()')),null,'屋内の探索目標には方角を表示しない');
  assert.equal(page.el('objDir').style.display,'none');
  console.log(`PASS ${variant} ${order.join(' → ')}：2/12で「${hallGoal}」`);

  game(`{ const exit=${mark('exit')}; P.x=exit.x; P.z=exit.z; }`);
  await game('p3eShopInteract('+mark('exit')+')');
  hud(hallGoal);
  assert.equal(game('P3A.inside'),false);
  checkOutside(page);
  const before = page.el('toasts').textContent;
  await game('p3aEnter(shopPreviewDoor())');
  advance(15);
  assert.equal(game('P3A.inside'),true);
  for(const id of order) {
    game('p3eSearchOpen('+mark(id)+')');
    assert.deepEqual(dialog(),[game(spot(id)+'.again')]);
  }
  assert.equal(page.el('toasts').textContent,before);
  assert.equal(game('p3eSearchCount()'),2);
  assert.deepEqual(json('p3bState().rep'),reconstruction);
  assert.equal(game('saveGame()'),true);
  assert.equal(game('readSave().v'),1);

  const reload = openPage(variant,markup,page.saved);
  await go(reload,'btnContinue');
  assert.equal(reload.el('objText').textContent,hallGoal);
  assert.equal(reload.game('p3eSearchCount()'),2);
  assert.deepEqual(json('p3bState().rep',reload.game),reconstruction);
  assert.equal(reload.el('toasts').textContent.includes(mapNotice),false);
  checkOutside(reload);
  console.log(`PASS ${variant} セーブ再開・再入店・再調査、復興進捗と通知の維持`);

  game("for(const s of P3E_SHOP_SEARCH) if(s.id!=='fridge'&&!p3eSearchDone(s.id)) p3eSearchFinish(s)");
  assert.equal(game('p3eSearchCount()'),11);
  assert.equal(notices(finishNotice),0);
  assert.equal(finish('fridge'),true);
  assert.equal(game('p3eSearchCount()'),12);
  assert.equal(notices(finishNotice),1);
  assert.equal(finish('fridge'),false);
  assert.equal(notices(finishNotice),1);
  hud(hallGoal);

  // Earlier encounter and emergency priorities are tested without advancing simulation.
  assert.equal(game("SZ.joined=false; stfP().mutantMet=false; objective()[0]"),
    '第二章：上志比を探索し、山王方面の様子を確かめよう');
  assert.equal(game("SZ.joined=true; stfP().mutantMet=true; prog.chapter2.currentChapter=3; objective()[0]"),warehouseGoal);
  assert.equal(game("prog.chapter2.currentChapter=2; ev.kind='chapter2'; objective()[0]"),warehouseGoal);
  assert.equal(game("REG.cur='komyoji'; objective()[0]"),
    '第二章：三方向の混成部隊からやぐらを守る。猪・熊は柵と罠で止め、猿を迎撃');
  assert.match(game("ev.kind=''; objective()[0]"),/^第二章：光明寺防衛戦を完了/);
  console.log(`PASS ${variant} 12/12通知・山王の初遭遇・緊急優先・光明寺の既存目標`);
}

async function main() {
  const saved = new Map();
  const bagPreview = process.env.SHOP_STARTUP_BAG === '1';
  const animationPreview = process.env.SHOP_STARTUP_ANIMATION === '1';
  const equipmentPreview = process.env.SHOP_STARTUP_EQUIPMENT === '1';
  const integratedPreview = process.env.SHOP_STARTUP_INTEGRATED === '1';
  const normalKey = integratedPreview?'eiheiji_p3e3ui6_save':equipmentPreview?'eiheiji_p3e3ui3_save':animationPreview?'eiheiji_p3e3ui2_save':bagPreview?'eiheiji_p3e3uibag_save':'eiheiji_p3e3search_save';
  const checkKey = integratedPreview?'eiheiji_p3e3ui6check_save':equipmentPreview?'eiheiji_p3e3ui3check_save':animationPreview?'eiheiji_p3e3ui2check_save':bagPreview?'eiheiji_p3e3uicheck_save':'eiheiji_p3e3check_save';
  await verify('normal',['notice','hallKey'],saved);
  const normalSave = saved.get(normalKey);
  await verify('check',['hallKey','notice'],saved);
  assert.equal(saved.get(normalKey),normalSave);
  assert(saved.has(checkKey));
  assert(!saved.has('eiheiji_vs_beasts_v010'));
}

main().catch(error => {console.error(error);process.exitCode=1;});
