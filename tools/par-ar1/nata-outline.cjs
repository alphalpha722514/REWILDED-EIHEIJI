// KI-17（2026-12-23、AR-QA-F）：Node の治具の鉈に、本編と同じ輪郭線を付けるための補助。
// 輪郭線の作り方はここに書かない。本編の inkGeo・inkFor・inkMat を index.html からそのまま取り出して渡し、
// 本編の parNataLook（治具でも動いている）に作らせる。治具に足りなかったのは、この関数と、GLB の法線（NORMAL）だけ。
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const FILE = 'assets/models/weapons/normal/nata/game/nata_normal.glb'; // 本編の WGLB_FILE.normalNata と同じ形

// GLB の VEC3・float の属性を、バイトの間隔（byteStride）と位置（byteOffset）を守って読む。値の加工・計算し直しはしない。
function readVec3(data, name) {
  assert.equal(data.readUInt32LE(0), 0x46546c67, 'GLB ではない');
  assert.equal(data.readUInt32LE(4), 2);
  const jsonSize = data.readUInt32LE(12);
  assert.equal(data.readUInt32LE(16), 0x4e4f534a);
  const glb = JSON.parse(data.subarray(20, 20 + jsonSize));
  const binAt = 20 + jsonSize;
  assert.equal(data.readUInt32LE(binAt + 4), 0x004e4942);
  const bin = data.subarray(binAt + 8, binAt + 8 + data.readUInt32LE(binAt));
  assert.equal(glb.meshes.length, 1);
  assert.equal(glb.meshes[0].primitives.length, 1);
  const node = glb.nodes.find(n => n.mesh === 0); // 節に変換があると、形の座標だけでは本編と同じにならない
  assert(node && !node.matrix && !node.translation && !node.rotation && !node.scale, '節に変換がある');
  const a = glb.accessors[glb.meshes[0].primitives[0].attributes[name]];
  assert(a, name + ' が無い');
  assert.equal(a.type, 'VEC3');
  assert.equal(a.componentType, 5126);
  assert(!a.sparse && !a.normalized);
  const view = glb.bufferViews[a.bufferView];
  assert.equal(view.buffer, 0);
  const stride = view.byteStride ?? 12, start = (view.byteOffset || 0) + (a.byteOffset || 0);
  assert(stride >= 12 && (a.byteOffset || 0) + (a.count - 1) * stride + 12 <= view.byteLength);
  const out = new Float32Array(a.count * 3);
  for (let i = 0; i < a.count; i++) for (let j = 0; j < 3; j++) out[i * 3 + j] = bin.readFloatLE(start + i * stride + j * 4);
  return out;
}

// 本編の関数を1字も変えずに取り出す。同じ名前が2つある・形が変わった時は止める。
function gameSource(index) {
  const line = re => { const m = index.match(re); assert.equal(m?.length, 1, String(re)); return m[0]; };
  const from = 'function inkGeo(geo,d){', to = '\nfunction inkInst(';
  assert.equal(index.split(from).length, 2);
  assert.equal(index.split(to).length, 2);
  const body = index.slice(index.indexOf(from), index.indexOf(to));
  assert.equal(body.match(/^function /gm).length, 2); // inkGeo と inkFor だけ
  assert(body.includes('\nfunction inkFor(mesh,d){'));
  return [line(/^const INKC=.*$/gm), line(/^const inkMat=.*$/gm), body].join('\n');
}

// nata：治具が今まで使っていた形（位置と番号だけ）。元は変えず、写しに法線を足して返す。
module.exports = function nataOutline({root, three, nata, index}) {
  const data = fs.readFileSync(path.join(root, FILE));
  const p = readVec3(data, 'POSITION'), n = readVec3(data, 'NORMAL'), now = nata.attributes.position;
  assert.equal(p.length, now.array.length);
  assert(p.every((x, i) => x === now.array[i]), '頂点の順序が治具の形と違う');
  assert.equal(n.length, p.length);
  const geometry = nata.clone();
  geometry.setAttribute('normal', new three.BufferAttribute(n, 3));
  return {geometry, source: gameSource(index)};
};
