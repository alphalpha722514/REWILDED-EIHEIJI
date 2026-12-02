// 各条件3戦。本編の差し込み・集計と実Chromiumでの勝敗・設備・回復・上限を確認する。
const assert = require('node:assert/strict');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const root = path.resolve(__dirname,'..');
const output = execFileSync(process.execPath, ['tools/p3f-battle-sim.cjs','--runs','3'], {
  cwd:root, encoding:'utf8', stdio:['ignore','pipe','inherit'],
});
const rows = output.trim().split('\n').filter(line => /^\|[ABCD]\|/.test(line));
assert.equal(rows.length,8);
const conditions = new Set();
for (const row of rows) {
  const [id, prep, count, rate, ...metrics] = row.slice(1,-1).split('|');
  const match = /^([0-3])\/3$/.exec(count);
  assert(match && ['無策','あり'].includes(prep));
  assert.equal(rate,(Number(match[1])*100/3).toFixed(1)+'%');
  conditions.add(id+prep);
  assert.equal(metrics.length,10);
  assert(metrics.every(v => v.trim() && Number.isFinite(Number(v)) && Number(v) >= 0));
  const [timeouts,time,damage,hp,food,gate,left,right,downs,peak] = metrics.map(Number);
  assert.equal(timeouts,0,'600秒で勝敗がつかない '+id+prep);
  assert(time>0 && hp<=110 && gate<=120 && left<=100 && right<=100);
  assert(food<=4 && downs<=3 && Number.isInteger(peak) && peak>=1 && peak<=4);
  if (prep==='無策') assert(food===0 && downs===0);
}
assert.equal(conditions.size,8);
console.log('合格　4装備×2条件×3戦・勝敗・装備別の測定値・同時上限');
