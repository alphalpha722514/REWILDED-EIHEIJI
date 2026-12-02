// 各条件3戦。本編の差し込み・集計と実Chromiumでの勝敗・設備・回復・上限を確認する。
const assert = require('node:assert/strict');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const root = path.resolve(__dirname,'..');
const {table,targetScore} = require('../tools/p3f-battle-sim.cjs');
// プレイヤーに近い交戦中の猿と、その奥で入口を叩く猿を取り違えない。
const nearFoe = {p3fPastFence:true,p3fEngaged:true,state:'kite'};
const gateFoe = {p3fPastFence:true,p3fEngaged:false,state:'idle'};
const scoreNear = condition=>targetScore(condition,nearFoe,1,4);
const scoreGate = condition=>targetScore(condition,gateFoe,4,1.5);
assert(scoreNear('無策') > scoreGate('無策'));
for (const condition of ['入口守備','入口守備＋回復食','準備あり']) assert(scoreGate(condition) > scoreNear(condition));
assert.equal(scoreGate('入口守備'),scoreGate('入口守備＋回復食'));
assert(scoreGate('入口守備') > targetScore('入口守備',{...gateFoe,state:'stun'},1,1.5));
// 実戦で時間切れが出ない場合も、異なる3原因を対応する列に数える。
const results = ['win','hp','hp','p3fGate','p3fGate','p3fGate','timeout'];
const fixture = results.map(result=>({result,time:1,damage:0,minHp:0,food:0,gate:0,left:0,right:0,downs:0,peak:1}));
assert.match(table([{id:'B',condition:'入口守備',trials:fixture}]), /\|B\|入口守備\|1\/7\|14\.3%\|2\|3\|1\|/);
function checkShortRun(output) {
  const rows = output.trim().split('\n').filter(line => /^\|[ABCD]\|/.test(line));
  assert.equal(rows.length,16);
  const conditions = new Set();
  for (const row of rows) {
    const [id, prep, count, rate, ...metrics] = row.slice(1,-1).split('|');
    const match = /^([0-3])\/3$/.exec(count);
    assert(match && ['無策','入口守備','入口守備＋回復食','準備あり'].includes(prep));
    assert.equal(rate,(Number(match[1])*100/3).toFixed(1)+'%');
    conditions.add(id+prep);
    assert.equal(metrics.length,12);
    assert(metrics.every(v => v.trim() && Number.isFinite(Number(v)) && Number(v) >= 0));
    const [hpLoss,gateLoss,timeouts,time,damage,hp,food,gate,left,right,downs,peak] = metrics.map(Number);
    assert([hpLoss,gateLoss,timeouts].every(Number.isInteger));
    assert.equal(Number(match[1])+hpLoss+gateLoss+timeouts,3);
    assert.equal(timeouts,0,'600秒で勝敗がつかない '+id+prep);
    assert(time>0 && hp<=110 && gate<=120 && left<=100 && right<=100);
    assert(food<=4 && downs<=3 && Number.isInteger(peak) && peak>=1 && peak<=4);
    if (prep==='準備あり' && ['B','C'].includes(id)) assert(Number(match[1])>0,'Lv2・鋼材なしの初勝利 '+id);
    if (prep!=='準備あり') assert.equal(downs,0);
    if (prep==='無策'||prep==='入口守備') assert.equal(food,0);
    if (id==='D'&&prep==='入口守備＋回復食') assert(food>0,'入口守備で回復食を使う');
  }
  assert.equal(conditions.size,16);
}

if (require.main === module) {
  const output = execFileSync(process.execPath, ['tools/p3f-battle-sim.cjs','--runs','3'], {
    cwd:root, encoding:'utf8', stdio:['ignore','pipe','inherit'],
  });
  checkShortRun(output);
  console.log('合格　4装備×4条件×3戦・勝敗と敗因・装備別の測定値・同時上限');
}
module.exports = {checkShortRun};
