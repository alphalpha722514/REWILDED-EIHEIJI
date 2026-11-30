// Run the generated pages' game scripts and animation callbacks in Node.
// Requires three@0.128.0 and linkedom@0.18.12 (no WebGL or Web Audio).
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {parseHTML} = require('linkedom');
const THREE = require('three');

const root = path.resolve(__dirname,'..');
const bagPreview = process.env.SHOP_STARTUP_BAG === '1';
const animationPreview = process.env.SHOP_STARTUP_ANIMATION === '1';
const equipmentPreview = process.env.SHOP_STARTUP_EQUIPMENT === '1';
const integratedPreview = process.env.SHOP_STARTUP_INTEGRATED === '1';
const hallPreview = process.env.SHOP_STARTUP_HALL === '1';
const survivorsPreview = process.env.SHOP_STARTUP_SURVIVORS === '1';
const recoveryPreview=process.env.SHOP_STARTUP_BASE==='1';
const worldPreview=process.env.SHOP_STARTUP_WORLD==='1';
const folder=worldPreview?'p3-recovery-world':recoveryPreview?'p3-base-recovery':survivorsPreview?'p3e5-survivors':hallPreview?'p3e4-hall':integratedPreview?'p3e3-ui-integrated':equipmentPreview?'p3e3-ui-equipment':animationPreview?'p3e3-ui-animation':bagPreview?'p3e3-ui-bag':'p3e3-shop-search';
const previews = {
  normal: `previews/${folder}/index.html`,
  check: `previews/${folder}-check/index.html`,
};
const mainAnchor = 'requestAnimationFrame(frame);\n\n})();';
const noop = () => {};
const gradient = {addColorStop: noop};
const drawing = new Proxy({
  createImageData: (w,h) => ({data: new Uint8ClampedArray(w*h*4)}),
  getImageData: (x,y,w,h) => ({data: new Uint8ClampedArray(w*h*4)}),
  createLinearGradient: () => gradient,
  createRadialGradient: () => gradient,
  measureText: text => ({width: text.length*12}),
}, {get: (obj,key) => obj[key] ?? noop});

class TestRenderer {
  shadowMap = {};
  capabilities = {getMaxAnisotropy: () => 1};
  setSize() {}
  setPixelRatio() {}
  render() {}
  dispose() {}
}

function openPage(variant, html, saved = new Map(), {transitions = false, holdTimers = false, animation = false, Renderer = TestRenderer} = {}) {
  const {document, Event, HTMLSelectElement} = parseHTML(html);
  const valueDescriptor = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value');
  if(!valueDescriptor.set) Object.defineProperty(HTMLSelectElement.prototype,'value',{
    ...valueDescriptor,
    set(value){ const option=[...this.options].find(opt=>opt.value===value); if(option) option.selected=true; },
  });
  const frames = [];
  const errors = [];
  const timers = new Map();
  let timerId = 0;
  let now = 1000;
  class Storage {
    getItem(key) { return saved.get(key) ?? null; }
    setItem(key,val) { saved.set(key,String(val)); }
    removeItem(key) { saved.delete(key); }
    clear() { saved.clear(); }
  }
  const documentCreate = document.createElement.bind(document);
  document.createElement = (name,...opts) => {
    const el = documentCreate(name,...opts);
    if(name === 'canvas') {
      el.getContext = () => drawing;
      el.toDataURL = () => 'data:image/png;base64,';
    }
    return el;
  };
  for(const cv of document.querySelectorAll('canvas')) {
    cv.getContext = () => drawing;
    cv.focus = noop;
    cv.getBoundingClientRect = () => ({left:0,top:0,width:390,height:844,right:390,bottom:844});
  }
  const context = vm.createContext(vm.constants.DONT_CONTEXTIFY);
  Object.assign(context,{
    document, Storage, localStorage: new Storage(),
    THREE: {...THREE, WebGLRenderer: Renderer, TextureLoader: class {
      load() { return new THREE.Texture(); }
    }},
    console: {...console, error: err => errors.push(err)},
    performance: {now: () => now}, atob, URL,
    innerWidth: 390, innerHeight: 844, devicePixelRatio: 2,
    screen: {width:390,height:844}, navigator: {userAgent:'Node startup test'},
    location: new URL(previews[variant],'http://game.local/'),
    matchMedia: query => ({matches:query === '(pointer:coarse)' || (!animation && query === '(prefers-reduced-motion:reduce)')}),
    requestAnimationFrame: cb => frames.push(cb),
    setTimeout: (cb,ms) => {
      if(transitions && ([200,250,400,450,500].includes(ms))) queueMicrotask(cb);
      if(holdTimers && ms === 600){
        timers.set(++timerId,{cb,at:now+ms});
        return timerId;
      }
      return 0;
    },
    clearTimeout: id => timers.delete(id), setInterval: () => 0, clearInterval: noop,
    Image: class {},
    addEventListener: (...args) => document.addEventListener(...args),
  });
  context.window = context;
  const run = (code,file = 'startup-check') => vm.runInContext(code,context,{filename:file});
  const append = document.head.appendChild.bind(document.head);
  document.head.appendChild = el => {
    const result = append(el);
    if(el.localName === 'script') {
      const url = new URL(el.src,context.location);
      const file = path.join(root,url.pathname);
      if(fs.existsSync(file)) {
        run(fs.readFileSync(file,'utf8'),url.pathname);
        el.onload?.();
      } else el.onerror?.();
    }
    return result;
  };
  for(const script of document.querySelectorAll('script:not([src]):not([type])')) {
    const code = script.textContent;
    run(code.replace(mainAnchor,`window.inspectGame = code => eval(code);\n${mainAnchor}`),'preview.html');
  }
  const el = id => document.getElementById(id);
  assert.equal(el('fatal').hidden,true,errors[0]?.stack||el('fatalMsg').textContent);
  assert.equal(typeof context.inspectGame,'function','ゲームの起動処理が完走した');
  const game = code => context.inspectGame(code);
  function step(elapsed=16) {
    now += elapsed;
    for(const [id,timer] of timers) if(timer.at<=now){ timers.delete(id); timer.cb(); }
    for(const cb of frames.splice(0)) {
      try { cb(now); }
      catch(error) {
        const event = new Event('error');
        event.error = error;
        document.dispatchEvent(event);
        assert.match(el('fatalMsg').textContent,/起動処理でエラーが発生しました/);
        throw error;
      }
    }
    assert.equal(el('fatal').hidden,true,el('fatalMsg').textContent);
    assert.equal(errors.length,0,String(errors[0]));
  }
  step();
  return {el,game,step,saved};
}

async function go(page,id,scenario,{startupFrames=12,region='kamishihi'}={}) {
  if(id === 'btnNew' && page.el('title').hidden) page.el('btnToTitle').onclick();
  assert.equal(page.el('title').hidden,false);
  if(scenario) {
    const option = [...page.el('shopCheckCase').options].find(opt => opt.value === scenario);
    assert(option,'検証状態の選択肢がある');
    option.selected = true;
    assert.equal(page.el('shopCheckCase').value,scenario);
  }
  let finished = false;
  const pending = Promise.resolve(page.el(id).onclick()).finally(() => {finished = true;});
  for(let i=0;i<startupFrames;i++) { await Promise.resolve(); page.step(); }
  assert(finished,'開始処理が完了した');
  await pending;
  assert.equal(page.game(`REG.cur === ${JSON.stringify(region)} && !REG.busy && S.mode === 'playing'`),true);
  assert.equal(page.el('hud').hidden,false);
}

function html(variant) {
  const file = previews[variant];
  if(process.env.SHOP_STARTUP_FIXTURES) return fs.readFileSync(path.join(process.env.SHOP_STARTUP_FIXTURES,file),'utf8');
  return process.env.SHOP_STARTUP_REF
    ? execFileSync('git',['show',process.env.SHOP_STARTUP_REF+':'+file],{cwd:root,maxBuffer:20*1024*1024,encoding:'utf8'})
    : fs.readFileSync(path.join(root,file),'utf8');
}

async function main() {
  const normalHTML = html('normal'), checkHTML = html('check');
  if(process.env.SHOP_STARTUP_CASE) {
    await go(openPage('check',checkHTML),'btnNew',process.env.SHOP_STARTUP_CASE);
    console.log('PASS 独立検証版 '+process.env.SHOP_STARTUP_CASE);
    return;
  }
  const page = openPage('normal',normalHTML);
  await go(page,'btnNew');
  assert.equal(page.game('p3eSearchCount()'),0);
  assert.equal(page.game('readSave().v'),1);
  console.log('PASS 1 通常版の新規開始');

  // 通常プレイで取得した場合も、最初の HUD 更新で鮮度処理に渡さない。
  assert.equal(page.game("p3eSearchFinish(P3E_SHOP_SEARCH.find(s=>s.id==='snacks'))"),true);
  page.step();
  page.el('btnToTitle').onclick();
  await go(page,'btnContinue');
  assert.equal(page.game("inv.oldSnacks === 6 && p3eSearchDone('snacks')"),true);
  page.game("prog.f7.hand.food[0][1] = FOODS.food.life * 0.8");
  page.step();
  assert.equal(page.game("HB.els[HB.defs.findIndex(def=>def.id==='food')].classList.contains('f7w')"),true);
  console.log('PASS 2 通常版のつづきから（菓子の取得・保存・復元を含む）');

  const check = openPage('check',checkHTML,page.saved);
  assert.equal(check.el('btnContinue').hidden,true);
  await go(check,'btnNew','new');
  assert.equal(check.game('p3eSearchCount()'),0);
  console.log('PASS 3 独立検証版の初期起動');
  await go(check,'btnNew','notice');
  assert.equal(check.game("p3eSearchCount() === 1 && p3eSearchDone('notice') && !p3eSearchReady()"),true);
  console.log('PASS 4 文書のみ');
  await go(check,'btnNew','hallKey');
  assert.equal(check.game("p3eSearchCount() === 1 && p3eSearchDone('hallKey') && !p3eSearchReady()"),true);
  console.log('PASS 5 鍵のみ');
  await go(check,'btnNew','beforeComplete');
  assert.equal(check.game("p3eSearchCount() === 11 && !p3eSearchDone('fridge') && inv.oldSnacks === 6"),true);
  assert.equal(check.game("p3eSearchFinish(P3E_SHOP_SEARCH.find(s=>s.id==='fridge')) && p3eSearchCount() === 12"),true);
  assert.match(check.el('toasts').textContent,/よろず屋の全調査地点を確認した（12\/12）/);
  console.log('PASS 6 冷蔵設備のみ未調査から12/12');
  await go(check,'btnNew','full');
  assert.equal(check.game("inv.supplies === 9999 && !p3eSearchFinish(P3E_SHOP_SEARCH.find(s=>s.id==='supplies')) && !p3eSearchDone('supplies')"),true);
  assert.equal(check.game('inv.supplies'),9999);
  console.log('PASS 7 報酬取得失敗');
  await go(check,'btnNew','legacy');
  assert.equal(check.game("p3eSearchCount() === 0 && p3bState().e3.map === 1 && inv.food === 1 && inv.onigiri === 1 && inv.preservedFood === 0 && Array.isArray(prog.f7.hand.preservedFood) && Array.isArray(prog.f7.store.preservedFood)"),true);
  console.log('PASS 8 旧形式のセーブの読み直し');
  await go(check,'btnNew','snacks');
  assert.equal(check.game("inv.oldSnacks === 3 && !Object.hasOwn(prog.f7.hand,'oldSnacks')"),true);
  assert.equal(check.game(`(()=>{
    const slot=HB.defs.findIndex(def=>def.id==='oldSnacks');
    const hp=P.hp, stamina=P.st;
    if(slot<0 || HB.els[slot].classList.contains('f7w')) return false;
    hotbarPick(slot);
    return inv.oldSnacks===2 && P.hp===hp+P.maxHp*0.1 && Math.abs(P.st-stamina-STAM.max*0.1)<1e-6;
  })()`),true);
  check.step();
  console.log('PASS 9 菓子と回復（手持ちバー経由）');
  await go(check,'btnNew','complete');
  assert.equal(check.game('p3eSearchCount() === 12 && inv.oldSnacks === 6'),true);
  assert.equal(page.game('readSave().inv.oldSnacks'),6);
  console.log('PASS 10 検証状態の切り替えと再開始');

  const reloaded = openPage('check',checkHTML,check.saved);
  assert.equal(reloaded.el('btnContinue').hidden,false);
  await go(reloaded,'btnContinue');
  assert.equal(reloaded.game("p3eSearchCount() === 12 && inv.oldSnacks === 6 && inv.preservedFood === 12 && prog.f7.store.preservedFood.length === 0"),true);
  console.log('PASS 11 ページ再読み込み後の復帰');
}

if(require.main === module) main().catch(error => { console.error(error); process.exitCode=1; });
module.exports = {openPage,go,html,TestRenderer};
