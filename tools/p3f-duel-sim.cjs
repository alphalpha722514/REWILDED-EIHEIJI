#!/usr/bin/env node
// 戦闘の比較（2026-12-02）：上志比の前庭で通常猿1体・2体とボットが戦い、現行と比較試作（--proto）を同じ種で比べる。
// 本編の index.html は変えない（道具の中の写しにだけ差し込む）。使い方：
//   node tools/p3f-duel-sim.cjs --runs 20 --monkeys 1 [--proto] [--only B,C]
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {parseArgs} = require('node:util');
const {instrument} = require('./p3f-battle-sim.cjs');
const root = path.resolve(__dirname, '..');
const presets = {
  A: [null, []],
  B: ['nata1', ['work_chest', 'work_legs', 'work_feet']],
  C: ['nata2', ['blue_chest', 'blue_legs', 'blue_feet']],
  D: ['scSpear', ['blue_head', 'blue_chest', 'blue_legs', 'blue_feet']],
};
async function duel({preset, monkeys, seed, style, audio}) {
  const check = (ok, message) => { if (!ok) throw new Error(message); };
  freshState(); resetWorld(null); hideAllOv();
  S.mode = 'playing'; S.muted = !audio; if (audio) audioInit(); // --audio：音を実際に鳴らす（演出の乱数の確認用）
  Object.assign(prog, {stage:'cleared', bossDefeated:true, introSeen:true, level:2, exp:XP.lv[1]});
  prog.chapter2 = chapter2State(null, true); prog.chapter2.currentChapter = 2;
  Object.assign(prog.chapter2.progress, {openingStarted:true, defenseComplete:true, defenseRewarded:true, mutantMet:true});
  Object.assign(prog.p3.hq, {plan:1, beasts:1});
  prog.p3c.lv = 2; prog.p3c.req.trace = {a:1, r:1, s:[1,1,1]}; p3cFac().defense.done = 1;
  prog.chapter2.progress.p3f = p3fLoad({step:'main'});
  check(await regionTravel('kamishihi', P3F_SITE.tower, {force:true}), '上志比へ移動できない');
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
  inv.onigiri = 0; inv.bento = 0; f7Flush();
  await Promise.all(Object.values(WG.files).map(file => file.p));
  const t = P3F_SITE.tower;
  P.x = t.x - 3; P.z = t.z - 1.5;
  window.__seed(seed);
  if (window.__rngtrace) { const r0 = Math.random; window.__rt = {}; Math.random = () => { const st = (new Error().stack.split('\n')[2] || '').trim().replace(/\(.*:(\d+):\d+\)/, 'L$1'); window.__rt[st] = (window.__rt[st] || 0) + 1; (window.__rs = window.__rs || []).length < 30000 && window.__rs.push(st + '@' + S.time.toFixed(2) + (st.includes('ct ') ? ' ' + (new Error().stack.split('\n').slice(3,7).map(x=>x.trim().split(' ')[1]).join('<')) : '')); return r0(); }; }
  const foes = [];
  for (let i = 0; i < monkeys; i++) {
    const spot = stfSpot(t.x - 9 + i * 2.5, t.z - 4 - i * 1.5);
    const e = spawnEnemy('monkey', spot.x, spot.z, 'duel', {aggro:true});
    setState(e, 'kite'); e.atkT = 1.2 + i * 0.8; foes.push(e);
  }
  const m = window.__measure = {damage:0, minHp:P.hp, hitsTaken:0, landed:0, punish:0};
  const hp0 = P.hp;
  COMBAT_PROTO.whiffs = 0;
  const vulnerable = new Set(['stun','trapped','hurt','broken','recover']);
  const judged = new WeakMap();
  const distance = o => Math.hypot(o.x - P.x, o.z - P.z);
  let lastHurt = P.lastHurt ?? -99;
  function move(x, z) {
    const a = Math.atan2(x - P.x, z - P.z);
    for (const turn of [0,0.6,-0.6,1.15,-1.15,1.55,-1.55]) {
      const dx = Math.sin(a + turn), dz = Math.cos(a + turn);
      if (szWalkable(P.x + dx * 0.9, P.z + dz * 0.9) && szFree(P.x + dx * 0.9, P.z + dz * 0.9, P.r)) { window.__move = {x:dx, z:dz, mag:1}; return; }
    }
  }
  function think() {
    window.__move = {x:0, z:0, mag:0};
    const live = foes.filter(e => !e.removed && e.state !== 'dead');
    let best = null, bd = Infinity;
    for (const e of live) {
      const d = distance(e);
      // 構え（wind）を見たら半分ほどの確率で横へ回避する（防衛戦のボットと同じ）。
      // 人の反応に近づけて、構えが始まって0.25秒たってから判断する。連打型（mash）は回避しない。
      if (style === 'dodge' && e.state === 'wind' && e.st >= 0.25 && judged.get(e) !== e.sn && !P.atk && !P.dodge && d <= 3.7) {
        judged.set(e, e.sn);
        if (P.st >= 25 && Math.random() < 0.8) { move(P.x + (e.z - P.z), P.z - (e.x - P.x)); tryDodge(); return; }
      }
      const score = d - (vulnerable.has(e.state) ? 3 : 0);
      if (score < bd) { bd = score; best = e; }
    }
    if (!best) return;
    const reach = (WEAPONS[P.weapon]?.range ?? 1.45) + best.r;
    if (distance(best) > reach) { move(best.x, best.z); return; }
    if (!P.atk && !P.dodge) {
      P.facing = Math.atan2(best.x - P.x, best.z - P.z);
      const kind = vulnerable.has(best.state) ? 'heavy' : 'light';
      if (best.state === 'recover') m.punish++;
      tryAttack(kind, P.facing);
    }
  }
  for (let step = 1; step <= 2400; step++) {
    think();
    const hpBefore = foes.reduce((s, e) => s + Math.max(0, e.hp), 0);
    f11Sim(0.05);
    const hpAfter = foes.reduce((s, e) => s + Math.max(0, e.hp), 0);
    if (hpAfter < hpBefore) m.landed++;
    if ((P.lastHurt ?? -99) !== lastHurt) { lastHurt = P.lastHurt; m.hitsTaken++; }
    m.minHp = Math.min(m.minHp, P.hp);
    if (step % 20 === 0) m.trace = (m.trace || '') + foes.map(e => e.state.slice(0,3) + Math.round(e.hp)).join(',') + ';' + Math.round(P.hp) + '|';
    const done = foes.every(e => e.removed || e.state === 'dead');
    if (P.dead || done || step === 2400) {
      m.trace = (m.trace || '') + foes.map(e => e.state[0] + e.hp).join(',');
      return {...m, damage:hp0 - P.hp + (P.dead ? 0 : 0), result:P.dead ? 'lose' : done ? 'win' : 'timeout',
        time:step * 0.05, whiffs:COMBAT_PROTO.whiffs, rt:window.__rt||null, rs:window.__rs||null};
    }
    if (step % 300 === 0) await new Promise(resolve => setTimeout(resolve, 0));
  }
}
function seedRandom(seed) {
  let a = seed >>> 0;
  Math.random = () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ a >>> 15, a | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
async function main() {
  const {values} = parseArgs({options:{runs:{type:'string', default:'20'}, seed:{type:'string', default:'1'},
    monkeys:{type:'string', default:'1'}, proto:{type:'boolean'}, only:{type:'string'}, style:{type:'string', default:'dodge'}, atk:{type:'boolean'}, audio:{type:'boolean'}, fxoff:{type:'boolean'}, json:{type:'string'}, rngtrace:{type:'boolean'}}});
  const runs = Number(values.runs), seed = Number(values.seed), monkeys = Number(values.monkeys);
  let html = instrument(fs.readFileSync(process.env.SIM_HTML || path.join(root, 'index.html'), 'utf8'));
  const anchor = '// ================= NPC =================\n';
  html = html.replace(anchor, () => anchor + 'window.__duel=' + duel.toString() + ';\n');
  if (values.proto) {
    if (html.split('const COMBAT_PROTO={on:false,').length !== 2) throw new Error('COMBAT_PROTO が見つからない');
    html = html.replace('const COMBAT_PROTO={on:false,', 'const COMBAT_PROTO={on:true,');
  }
  if (values.atk) { // 鉈の一撃の比較試作（見た目と音だけ）。戦闘の結果が同じになることを確かめる
    if (html.split('const ATK_PROTO={on:false,').length !== 2) throw new Error('ATK_PROTO が見つからない');
    html = html.replace('const ATK_PROTO={on:false,', 'const ATK_PROTO={on:true,');
  }
  if (values.fxoff) { // 粒子を出さない（演出を止めた比較）
    html = html.replace('function spawnParticles(x,y,z,n,col,spd=5,owner=null){', 'function spawnParticles(x,y,z,n,col,spd=5,owner=null){ return;');
  }
  const {chromium} = require('playwright');
  const three = fs.readFileSync(process.env.THREE_JS || require.resolve('three/build/three.min.js'));
  const exe = fs.existsSync('/opt/pw-browsers/chromium') ? '/opt/pw-browsers/chromium' : undefined;
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || exe,
    args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']});
  const lines = ['|装備|サル|戦い方|動き|勝／試行|戦闘秒|被弾回数|被ダメージ|最低HP|当てた回数|空振りさせた|隙への反撃|',
    '|---|---|---|---|---|---|---|---|---|---|---|---|'];
  const allTrials = [];
  try {
    for (const [id, preset] of Object.entries(presets)) {
      if (values.only && !values.only.split(',').includes(id)) continue;
      const trials = [];
      for (let i = 0; i < runs; i++) {
        const page = await browser.newPage({viewport:{width:320, height:240}, serviceWorkers:'block'});
        try {
          const errors = [];
          page.on('pageerror', error => errors.push(error.message));
          await page.route('**/*', route => {
            const url = new URL(route.request().url());
            if (url.pathname.endsWith('/three.min.js')) return route.fulfill({body:three, contentType:'application/javascript'});
            if (url.origin !== 'http://game.local') return route.abort();
            if (url.pathname === '/') return route.fulfill({body:html, contentType:'text/html; charset=utf-8'});
            const file = path.resolve(root, '.' + decodeURIComponent(url.pathname));
            if (['data','assets','vendor'].some(dir => file.startsWith(path.join(root, dir) + path.sep)) && fs.existsSync(file))
              return route.fulfill({path:file});
            return route.fulfill({status:404, body:''});
          });
          await page.addInitScript('window.__seed=' + seedRandom.toString() + ';__seed(0)' + (values.rngtrace ? ';window.__rngtrace=1' : ''));
          await page.goto('http://game.local/', {timeout:240000});
          trials.push(await page.evaluate(args => window.__duel(args), {preset, monkeys, seed:seed + i, style:values.style, audio:!!values.audio}));
          if (errors.length) throw new Error(errors.join('\n'));
        } finally { await page.close(); }
      }
      allTrials.push(...trials.map(t => ({id, ...t})));
      const n = trials.length, mean = k => (trials.reduce((a, t) => a + t[k], 0) / n).toFixed(1);
      lines.push('|' + [id, monkeys + '体', values.style === 'mash' ? '連打（回避なし）' : '構えを見て回避', (values.proto ? 'サル試作' : 'サル現行') + (values.atk ? '・一撃試作' : ''), trials.filter(t => t.result === 'win').length + '/' + n,
        mean('time'), mean('hitsTaken'), mean('damage'), mean('minHp'), mean('landed'), mean('whiffs'), mean('punish')].join('|') + '|');
      console.error(id + ' ' + runs + '戦終了');
    }
  } finally { await browser.close(); }
  console.log(lines.join('\n'));
  if (values.json) fs.writeFileSync(values.json, JSON.stringify(allTrials));
}
main().catch(e => { console.error(e.message); process.exitCode = 1; });
