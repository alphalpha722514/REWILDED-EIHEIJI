// 第114〜116回と同じ治具で、本編の関数と初期服をメモリー上で使う。
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {createRequire} = require('node:module');
const {createHash} = require('node:crypto');
const root = path.resolve(__dirname, '../..');
const out = path.join(root, 'docs/par/ar1');
const read = name => fs.readFileSync(path.join(root, name), 'utf8');
const json = (dir, name) => JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8'));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const hash = '5bccb9230d429cef15508cf656c56a706fda703ccbd0b76229e491321a95ed0d';
const baseline = json(root, 'tools/par-n3/poses.json').baseline;
assert.deepEqual(baseline, {v:12, link:'B', connect:0.18, fx:4, gh:2, snd:2, hol:1});
const meshSource = read('tools/qa/mesh-check.js');
const index = read('index.html');
assert.equal(sha(index), hash);
assert(index.endsWith('</body></html>'));

// nataOutline（KI-17、2026-12-23）：true で、鉈に本編と同じ輪郭線のメッシュを付ける（検査の対象がゲームと同じになる）。
// 既定の false は AR-1・AR-QA・AR-QA-D の記録を作った時のままで、鉈と胴などの値がゲームより小さく出る。新しい測定では true にする。
function open(data, {nataOutline=false}={}) {
  process.env.THREE_JS = path.join(data, 'three.min.js');
  const file = path.join(root, 'tools/par-n3/analyze.cjs');
  const parts = fs.readFileSync(file, 'utf8').split('function scenario(');
  assert.equal(parts.length, 2);
  const mod = {exports:{}};
  vm.runInThisContext('(function(require,module,__dirname){'+parts[0]+
    '\nmodule.exports={measure,three,nata,sheath};\n})', {filename:file})(
    createRequire(file), mod, path.dirname(file));
  const {measure, three, nata: plainNata, sheath} = mod.exports;
  const outline = nataOutline ? require('./nata-outline.cjs')({root, three, nata:plainNata, index}) : null;
  const nata = outline ? outline.geometry : plainNata;
  const evalIn = (ctx, src) => vm.runInContext(src, ctx);
  function scenario(pressAt) {
    return measure(false, true, {soles:true, glb:true, distance:1.9, prepare({context}) {
      Object.assign(context, {window:context, AIM:{mode:'facing'}, F6:{debug:false},
        AR1_SETUP:{nata,sheath,baseline,pressAt}});
      const constants = index.match(/^const (?:CAM_FIX|CAM_CMP|ATK_SND|WPOISE)=.*$/gm);
      assert.equal(constants.length, 4);
      evalIn(context, constants.join('\n')+'\n'+index.match(/^function atk(?:Snd|Hit)P.*$/gm).join('\n'));
      if (outline) evalIn(context, outline.source); // 鉈を足す前に渡す。本編の parNataLook が輪郭線を作る
      evalIn(context, `
        const foe=enemies[0];foe.hp=9999;foe.poise=20;
        damageEnemy=(e,dmg)=>{e.hp-=dmg;};
        Object.assign(PAR_N2,AR1_SETUP.baseline);PAR.on=true;
        weaponPivot.rotation.x=-.85;
        weaponMesh.add(new THREE.Mesh(AR1_SETUP.nata,new THREE.MeshBasicMaterial()));
        weaponMesh.children[0].scale.setScalar(1.046);
        HOL.hip=new THREE.Group();HOL.hip.position.set(-.25,-.08+pm.legs[0].position.y,-.03);
        HOL.hip.rotation.set(-.5,0,-.1);pm.body.add(HOL.hip);
        HOL.sheath=new THREE.Group();HOL.hip.add(HOL.sheath);
        const sh=new THREE.Mesh(AR1_SETUP.sheath,new THREE.MeshBasicMaterial());
        sh.position.set(0,-.12,.10);sh.scale.set(1.2,1,1.25);HOL.sheath.add(sh);
      `);
      evalIn(context, [read('tools/par-n3r/motion.js'), read('tools/par-n3/measure.js'), meshSource,
        read('tools/par-ar1/probe.js')].join('\n'));
      evalIn(context, 'window.__meshC=.006');
      // 6mm の格子は境界感度の比較用。現行の 12mm 判定とは別に保持する。
      evalIn(context, meshSource);
      evalIn(context, 'window.__ar1.fine=window.__meshCheck;window.__meshCheck=window.__ar1.coarse;window.__meshC=.012');
      const result=evalIn(context, '({api:__ar1, run:__ar1.acquire(AR1_SETUP.pressAt), constants:{move:MOVES.N3,speeds:WSPD}})');
      return {...result,evaluate:source=>evalIn(context,source)};
    }});
  }
  return {THREE:three, scenario};
}

function argsFor(mode) {
  const flags = process.argv.slice(2);
  const i = flags.indexOf('--read');
  assert(i >= 0 && flags[i+1], '使用法: node tools/par-ar1/'+mode+' --read DATA');
  return {data:path.resolve(flags[i+1]), pilot:flags.includes('--pilot')};
}
function save(name, value) {
  fs.writeFileSync(path.join(out, name), JSON.stringify(value)+'\n');
}
module.exports = {open,argsFor,root,out,save,read,json,sha,hash,baseline};
