#!/usr/bin/env node
// ボットと計測処理を本編のメモリ上のコピーへ差し込む。試行ごとに新しいページと保存領域を使う。
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {parseArgs} = require('node:util');
const root = path.resolve(__dirname, '..');
const baseline = 'c06b6be80f332896f6c2aabaacfda895da101d7d0dc541465dc6153fe3e0d655';
const presets = {
  A: [null, []],
  B: ['nata1', ['work_chest', 'work_legs', 'work_feet']],
  C: ['nata2', ['blue_chest', 'blue_legs', 'blue_feet']],
  D: ['scSpear', ['blue_head', 'blue_chest', 'blue_legs', 'blue_feet']],
};
const conditions = ['無策','入口守備','入口守備＋回復食','準備あり'];
function seedRandom(seed) {
  let a = seed >>> 0;
  Math.random = () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ a >>> 15, a | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
function targetScore(condition,e,d,gateDistance) {
  if (condition === '無策') return -d;
  if (e.p3fPastFence && gateDistance < 2.6) {
    const canStrike = gateDistance <= 2 && !e.p3fEngaged &&
      !['hurt','stun','trapped','broken'].includes(e.state);
    return (condition.startsWith('入口守備') && canStrike ? 200 : 100) - d;
  }
  if (e.p3fPastFence) return 50 - d;
  return (e.climbT > 0 ? 30 : 0) - d;
}
async function battle({preset, condition, seed}) {
  const prepared = condition === '準備あり', guard = condition.startsWith('入口守備');
  const hasFood = prepared || condition === '入口守備＋回復食';
  const check = (condition, message) => { if (!condition) throw new Error(message); };
  freshState(); resetWorld(null); hideAllOv();
  S.mode = 'playing'; S.muted = true;
  Object.assign(prog, {stage:'cleared', bossDefeated:true, introSeen:true, level:2, exp:XP.lv[1]});
  prog.chapter2 = chapter2State(null, true); prog.chapter2.currentChapter = 2;
  Object.assign(prog.chapter2.progress, {openingStarted:true, defenseComplete:true, defenseRewarded:true, mutantMet:true});
  Object.assign(prog.p3.hq, {plan:1, beasts:1});
  prog.p3c.lv = 2; prog.p3c.req.trace = {a:1, r:1, s:[1,1,1]}; p3cFac().defense.done = 1;
  // 2回の小襲撃の後を全条件でそろえる。以後は本編の報告・整備・時計・迎撃を通す。
  prog.chapter2.progress.p3f = p3fLoad({step:'main', damage:{left:50, right:75}});
  check(await regionTravel('kamishihi', P3F_SITE.tower, {force:true}), '上志比へ移動できない');
  // 実ブラウザーでは描画の更新が近景の家・塀を生成する。庭に接する区画だけ先に完成させる。
  if (E1.busy) e1Cancel();
  for (const cell of E1.cells.values()) {
    if (cell.o || e1RectD(cell,P3F_MAIN.entry.x,P3F_MAIN.entry.z) > 52) continue;
    e1Start(cell);
    while (!cell.o) e1Step(100);
  }
  check(await mutantLoad(), '変異猿の模型を読み込めない');
  const [weapon, armor] = preset;
  P.weapon = weapon; P.dur = weapon ? WEAPONS[weapon].maxDur : 0;
  if (weapon) prog.arms[weapon] = P.dur;
  for (const slot of G47S) prog.gear.equip[slot] = null;
  for (const id of armor) {
    if (!prog.gear.owned.includes(id)) prog.gear.owned.push(id);
    prog.gear.equip[G47[id].slot] = id;
  }
  f47ApplyVisual(); refreshWeaponMesh();
  P.hp = P.maxHp = f31MaxHp(2);
  check(p3fReport() && p3fState().left === 3 * P3B.hour, '本隊の準備3時間に入れない');
  inv.onigiri = 0; inv.bento = 0; f7Flush();
  if (prepared) {
    Object.assign(inv, {wood:8, rope:2, trapKit:1});
    for (const id of ['left','right','right','trap']) {
      P.x = P3F_SITE[id].x; P.z = P3F_SITE[id].z;
      check(p3fRepair(id), '整備に失敗 ' + id);
    }
  }
  if (hasFood) { foodAdd('onigiri', 3); foodAdd('bento', 1); }
  const gate = P3F_MAIN.entry, guardRadius = 6;
  P.x = gate.x; P.z = gate.z - 3;
  if (prepared) szJoin();
  p3bAdvance(3); p3cDefenseVis();
  // 服と武器の読み込みが戦闘用の乱数列に割り込まないようにする。
  await Promise.all(Object.values(WG.files).map(file => file.p));
  window.__seed(seed);
  p3fTick(0);
  check(p3fBattle?.main && p3cLevel() === 2 && inv.steel === 0 &&
    !Object.values(p3fState().reinforced).some(Boolean), 'Lv2・鋼材なしの本隊戦を開始できない');
  // 勝敗処理が fight を外す直前の守りと、被弾した瞬間の実損を採る。
  const m = window.__measure = {damage:0, minHp:P.hp, gate:p3fState().fight.gate, food:0, downs:0, peak:0};
  const distance = obj => Math.hypot(obj.x - P.x, obj.z - P.z);
  const vulnerable = new Set(['stun','trapped','hurt','broken','recover']);
  const winds = new Set(['wind','scratchWind','scratch2Wind','pounceWind']);
  const judged = new WeakMap();
  function moveTo(x,z) {
    // 柵の外で回る相手は追い過ぎず、迎撃範囲を保つ。
    if (Math.hypot(x-gate.x,z-gate.z) > (guard ? guardRadius : 22)) {
      if (condition === '無策') return;
      x=gate.x; z=gate.z-2;
    }
    const a = Math.atan2(x - P.x, z - P.z);
    // 柵の支柱や前庭の小物に当たる時は、空いている側に小さく回り込む。
    for (const turn of [0,0.6,-0.6,1.15,-1.15,1.55,-1.55]) {
      const dx=Math.sin(a+turn), dz=Math.cos(a+turn);
      const nx=P.x+dx*0.9, nz=P.z+dz*0.9;
      if (szWalkable(nx,nz) && szFree(nx,nz,P.r)) {
        window.__move = {x:dx,z:dz,mag:1}; return;
      }
    }
  }
  function think() {
    window.__move = {x:0,z:0,mag:0};
    if (hasFood && P.hp < P.maxHp * 0.45 && !P.atk && !P.dodge) {
      const food = inv.bento > 0 ? 'bento' : 'onigiri';
      const before = inv[food];
      if (before > 0) { eat(food); m.food += before - inv[food]; }
    }
    const foes = enemies.filter(e => e.mode === 'p3f' && !e.removed && e.hp > 0 && e.state !== 'dead');
    m.peak = Math.max(m.peak, foes.length + Number(p3fBattle.loading));
    check(m.peak <= 4, '出現上限を超えた');
    if (guard && distance(gate) > guardRadius) { moveTo(gate.x,gate.z-2); return; }
    let best = null, score = -Infinity;
    for (const e of foes) {
      const gateDistance = Math.hypot(e.x-gate.x,e.z-gate.z);
      if (guard && gateDistance > guardRadius) continue;
      const d = distance(e);
      if (winds.has(e.state) && judged.get(e) !== e.sn && !P.atk && !P.dodge &&
          d <= (e.state === 'pounceWind' ? 10 : 3.7)) {
        judged.set(e,e.sn);
        if (P.st >= 25 && Math.random() < 0.55) {
          const side = e.p3fSide === 'left' ? 1 : -1;
          moveTo(P.x + (e.z-P.z)*side, P.z - (e.x-P.x)*side); tryDodge(); return;
        }
      }
      const rank = targetScore(condition,e,d,gateDistance);
      if (rank > score) { best = e; score = rank; }
    }
    if (!best) {
      if (prepared && p3fState().trap === 'sprung' && inv.wood > 0) {
        const site = P3F_SITE.trap;
        // 罠は柵外。波間は内側から手が届く柵だけを修理する。
        if (distance(site) < 3) { p3fRepair('trap'); return; }
      }
      if (prepared && inv.wood > 0) {
        const side = ['left','right'].find(id => p3fState().damage[id] >= 50);
        if (side) {
          const site = P3F_SITE[side];
          if (distance(site) <= 2.9) p3fRepair(side); else moveTo(site.x, site.z+1.6);
          return;
        }
      }
      if (condition !== '無策' && distance(gate) > 3) moveTo(gate.x,gate.z-2);
      return;
    }
    const site = P3F_SITE[best.p3fSide];
    const reach = (WEAPONS[P.weapon]?.range ?? 1.45) + best.r;
    if (distance(best) > reach) {
      if (guard || best.p3fPastFence || best.p3fEngaged) moveTo(best.x,best.z);
      else if (Math.hypot(P.x-site.x, P.z-site.z-1.4) > 0.5) moveTo(site.x,site.z+1.4);
      return;
    }
    if (!P.atk && !P.dodge) {
      P.facing = Math.atan2(best.x-P.x,best.z-P.z);
      tryAttack(best.climbT > 0 || vulnerable.has(best.state) ? 'heavy' : 'light', P.facing);
    }
  }
  for (let step=1; step<=12000; step++) {
    check(S.mode === 'playing' && p3fBattle && !p3fBattle.blocked, '本隊戦が中断 ' + S.mode);
    think();
    f11Sim(0.05);
    const s = p3fState();
    if (s.fight) m.gate = s.fight.gate;
    m.minHp = Math.min(m.minHp,P.hp);
    if (P.dead || s.step === 'postwar' || step === 12000) {
      if (P.dead) check((m.cause === 'hp' && P.hp === 0) || (m.cause === 'p3fGate' && m.gate === 0),
        '敗北原因と終了時の値が一致しない '+m.cause);
      return {...m, result:P.dead ? m.cause : s.step === 'postwar' ? 'win' : 'timeout',
        time:step*0.05, left:s.damage.left, right:s.damage.right};
    }
    if (step % 300 === 0) await new Promise(resolve => setTimeout(resolve,0));
  }
}
function instrument(html) {
  function insert(anchor, added) {
    if (html.split(anchor).length !== 2) throw new Error('差し込み位置を特定できない ' + anchor);
    html = html.replace(anchor, () => anchor + added);
  }
  insert('function inputWorld(){', 'if(window.__move)return window.__move;');
  insert('function frame(now){\n  requestAnimationFrame(frame);', 'last=now;return;');
  insert('dmg=f31Armor(dmg);', 'if(window.__measure)__measure.damage+=Math.min(P.hp,dmg);');
  insert('P.hp=Math.max(0,P.hp-dmg); P.lastHurt=S.time;', 'if(window.__measure)__measure.minHp=Math.min(__measure.minHp,P.hp);');
  insert('b.members.push(e); b.ids.add(e.id); b.cursor++;', 'if(window.__measure)__measure.peak=Math.max(__measure.peak,raidAlive(b.ids));');
  insert('function szDown(){', 'if(window.__measure&&!SZ.down)__measure.downs++;');
  insert('const s=p3fState(), kills=b.main?s.fight.kills:b.kills;', 'if(window.__measure&&b.main)__measure.gate=s.fight.gate;');
  insert('function playerDie(reason){', 'if(window.__measure&&p3fState()?.fight){__measure.gate=p3fState().fight.gate;__measure.cause=reason;}');
  insert('// ================= NPC =================\n', targetScore.toString() + '\nwindow.__battle=' + battle.toString() + ';\n');
  return html;
}
const header = '|装備|戦い方|勝／試行|勝率|体力0|入口0|時間切れ|戦闘秒|被ダメージ|最低HP|食事個|入口残|左柵損傷|右柵損傷|スズキ転倒計|最大同時|';
function table(rows) {
  const lines = [header,'|' + '---|'.repeat(16)];
  for (const {id, condition, trials} of rows) {
    const n = trials.length, win = trials.filter(t => t.result === 'win').length;
    const mean = key => (trials.reduce((a,t)=>a+t[key],0)/n).toFixed(1);
    const cells = [id, condition, win+'/'+n, (100*win/n).toFixed(1)+'%',
      ...['hp','p3fGate','timeout'].map(cause => trials.filter(t=>t.result===cause).length),
      ...['time','damage','minHp','food','gate','left','right'].map(mean),
      trials.reduce((s,t)=>s+t.downs,0), Math.max(...trials.map(t=>t.peak))];
    lines.push('|' + cells.join('|') + '|');
  }
  return lines.join('\n');
}
async function main() {
  const {values} = parseArgs({options:{
    runs:{type:'string',default:'30'}, seed:{type:'string',default:'1'}, md:{type:'boolean'},
    proto:{type:'boolean'}, atk:{type:'boolean'}, only:{type:'string'}, conditions:{type:'string'},
  }});
  const runs = Number(values.runs), seed = Number(values.seed);
  if (!Number.isSafeInteger(runs) || runs < 1 || !Number.isSafeInteger(seed) || seed < 0 ||
      seed+runs-1 > 0xffffffff) throw new Error('試行数と種の範囲が不正');
  if (values.md && runs<30) throw new Error('文書への記録は各30戦以上で実行');
  const source = fs.readFileSync(process.env.SIM_HTML || path.join(root,'index.html'),'utf8');
  const hash = crypto.createHash('sha256').update(source).digest('hex');
  const phase = hash === baseline ? 'before' : 'after';
  if (values.md && process.env.SIM_HTML && phase !== 'before' &&
      source !== fs.readFileSync(path.join(root,'index.html'),'utf8'))
    throw new Error('変更前の本編が d9ab95f と一致しない');
  if (values.md && (values.proto || values.atk || values.only || values.conditions)) throw new Error('--md は全条件・現行の動きだけ');
  // --proto：戦闘の比較試作（COMBAT_PROTO）を有効にした写しで測る。本編のファイルは変えない。
  let html = instrument(source);
  if (values.proto) {
    if (html.split('const COMBAT_PROTO={on:false,').length !== 2) throw new Error('COMBAT_PROTO が見つからない');
    html = html.replace('const COMBAT_PROTO={on:false,', 'const COMBAT_PROTO={on:true,');
  }
  if (values.atk) { // 鉈の一撃の試作（見た目と音だけ）で結果が変わらないことの確認用
    if (html.split('const ATK_PROTO={on:false,').length !== 2) throw new Error('ATK_PROTO が見つからない');
    html = html.replace('const ATK_PROTO={on:false,', 'const ATK_PROTO={on:true,');
  }
  const {chromium} = require('playwright');
  const three = fs.readFileSync(process.env.THREE_JS || require.resolve('three/build/three.min.js'));
  const defaultExe = '/opt/pw-browsers/chromium';
  const executablePath = process.env.CHROMIUM_PATH || (fs.existsSync(defaultExe) ? defaultExe : undefined);
  const browser = await chromium.launch({executablePath, args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const rows = [];
  try {
    const onlyIds = values.only ? values.only.split(',') : null, onlyConds = values.conditions ? values.conditions.split(',') : null;
    for (const [id,preset] of Object.entries(presets)) for (const condition of conditions) {
      if ((onlyIds && !onlyIds.includes(id)) || (onlyConds && !onlyConds.includes(condition))) continue;
      const trials = [];
      for (let i=0; i<runs; i++) {
        const page = await browser.newPage({viewport:{width:320,height:240}, serviceWorkers:'block'});
        try {
          const errors = [];
          page.on('pageerror', error => errors.push(error.message));
          await page.route('**/*', route => {
            const url = new URL(route.request().url());
            if (url.pathname.endsWith('/three.min.js')) return route.fulfill({body:three,contentType:'application/javascript'});
            if (url.origin !== 'http://game.local') return route.abort();
            if (url.pathname === '/') return route.fulfill({body:html,contentType:'text/html; charset=utf-8'});
            const file = path.resolve(root,'.'+decodeURIComponent(url.pathname));
            if (['data','assets','vendor'].some(dir=>file.startsWith(path.join(root,dir)+path.sep)) && fs.existsSync(file))
              return route.fulfill({path:file});
            return route.fulfill({status:404,body:''});
          });
          await page.addInitScript('window.__seed=' + seedRandom.toString() + ';__seed(0)');
          await page.goto('http://game.local/', {timeout:240000});
          const trial = await page.evaluate(async args => {
            if (THREE.REVISION !== '128') throw new Error('three r128 が必要');
            return window.__battle(args);
          }, {preset,condition,seed:seed+i});
          if (errors.length) throw new Error(errors.join('\n'));
          trials.push(trial);
        } catch (error) {
          throw new Error(id+' '+condition+' 種 '+(seed+i)+' '+error.message);
        } finally { await page.close(); }
      }
      rows.push({id,condition,trials});
      console.error(id+' '+condition+' '+runs+'戦終了');
    }
  } finally { await browser.close(); }
  const result = table(rows);
  console.log(result);
  if (values.md) {
    const file = path.join(root,'docs/p3f-balance.md'), doc = fs.readFileSync(file,'utf8');
    const pattern = new RegExp('<!-- '+phase+' -->[\\s\\S]*?<!-- /'+phase+' -->','g');
    if (doc.match(pattern)?.length !== 1) throw new Error('結果表の記録位置が不正');
    const record = '各'+runs+'戦、種 '+seed+'〜'+(seed+runs-1)+'、本編 SHA-256 `'+hash+'`。';
    fs.writeFileSync(file, doc.replace(pattern,'<!-- '+phase+' -->\n'+record+'\n\n'+result+'\n<!-- /'+phase+' -->'));
  }
}
if (require.main === module) main().catch(e => { console.error(e.message); process.exitCode=1; });
module.exports = {instrument, table, targetScore};
