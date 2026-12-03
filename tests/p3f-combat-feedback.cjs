// 案Cが作る音源と、案内用の交戦距離を本編の関数で確かめる。
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../index.html'), 'utf8');
function section(start, end) {
  const a = html.indexOf(start), b = html.indexOf(end, a);
  assert(a >= 0 && b > a, start);
  return html.slice(a, b);
}

const P = {x: 0, z: 0}, S = {time: 3};
const foe = {x: 0, z: 0, aggro: true};
const engaged = vm.runInNewContext(section('function combatEngaged()', 'function interactables()') + 'combatEngaged',
  {P, S, enemies: [foe], dist: (x, z, u, v) => Math.hypot(x-u, z-v)});
for (const [state, limit] of [['dash', 10], ['charge', 10], ['chase', 7]]) {
  Object.assign(foe, {state, x: limit});
  assert.equal(engaged(), true, state);
  foe.x += 0.01;
  assert.equal(engaged(), false, state);
}
foe.x = 2;
for (const mode of ['duel', 'p3f', 'field']) {
  for (const state of ['stun', 'hurt', 'broken', 'trapped']) {
    Object.assign(foe, {mode, state});
    assert.equal(engaged(), false, mode + ' ' + state);
  }
}
// 自分の攻撃・回避・直前の傷は、動ける獣が10m 以内にいる時だけ交戦（木を切る・屋内に入った直後は交戦にしない）
Object.assign(foe, {mode: 'field', state: 'idle', aggro: false, x: 9});
for (const key of ['atk', 'dodge', 'lastHurt']) {
  P[key] = key === 'lastHurt' ? S.time - 1 : {};
  assert.equal(engaged(), true, key);
  foe.x = 10.5; assert.equal(engaged(), false, key + ' far');
  foe.x = 9; Object.assign(foe, {state: 'stun'}); assert.equal(engaged(), false, key + ' stun');
  foe.state = 'idle';
  delete P[key];
}

let sources = 0;
const noop = () => {};
function param() {
  return {setValueAtTime: noop, linearRampToValueAtTime: noop, exponentialRampToValueAtTime: noop};
}
const AC = {
  currentTime: 0, sampleRate: 48000,
  createBuffer: (_, n) => ({getChannelData: () => new Float32Array(n)}),
  createBufferSource() { sources++; return {connect: noop, start: noop, stop: noop}; },
  createBiquadFilter: () => ({frequency: param(), Q: {}, connect: noop}),
  createGain: () => ({gain: param(), connect: noop})
};
const {hit, mute} = vm.runInNewContext(
  'Math.random=()=>{throw Error("演出が戦闘の乱数を使用")};\n' +
  section('const FX_RNG=', '// three.js') + section('let noiseBuf=null;', 'function sfx(') +
  '({hit:nataHitSound, mute:NATA_MUTE})', {AC, S, master: {}, ATK_PROTO: {snd: 'C'}});
function countHit(time) {
  AC.currentTime = time;
  sources = 0;
  hit();
  return sources;
}
assert.equal(countHit(0), 5);
assert.equal(countHit(0.01), 2);
assert.equal(countHit(1), 5);
const layers = {cut: 1, core: 2, body: 1, tail: 1};
for (const [only, count] of Object.entries(layers)) {
  for (const layer of Object.keys(layers)) mute[layer] = layer !== only;
  assert.equal(countHit(AC.currentTime + 1), count, only);
}
console.log('合格　交戦距離・行動不能・主人公の交戦条件、案Cの音源数・層別ミュート・音の乱数');
