// AR-3：Node の土台。AR-2 の土台（鉈の輪郭線つき・KI-16 修正済みの検査）をそのまま使い、さらに「第三段を割り込ませない D」などの本編の記録を、同じ始め方の新しい治具で採る。
// AR-1・AR-2 の道具と記録は読むだけ。
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path'), vm=require('node:vm'), {createRequire}=require('node:module');
const lib=require('../par-ar2/lib.cjs'), {environment,read,clean,root,domain}=lib;
// runtime.cjs と同じ中身で、攻撃の記録（acquire）だけを自分の記録に替えた物。元のファイルは変えない
function recorder(data,extra=''){
  const file=path.join(root,'tools/par-ar1/runtime.cjs'), from='run:__ar1.acquire(AR1_SETUP.pressAt)', src=fs.readFileSync(file,'utf8'); assert.equal(src.split(from).length,2);
  const mod={exports:{}}; vm.runInThisContext('(function(require,module,__dirname){'+src.replace(from,()=>'run:null')+'\n})',{filename:file})(createRequire(file),mod,path.dirname(file));
  const G=mod.exports.open(data,{nataOutline:true});
  const run=job=>{ const s=G.scenario(0); s.evaluate(read('tools/par-ar3/record.js')); if(extra) s.evaluate(extra); run.last=s; return clean(s.evaluate('__ar3Record.run('+JSON.stringify(job)+')')); }; return run;
}
const JOBS={ // 本編の動きの記録（60Hz、平地、正面1.9mに固定した猿）
  D:{presses:[{after:'N1',t:.10}],frames:100}, N1:{frames:70},
  late:{presses:[{after:'N1',t:.10},{after:'N2',t:.32}],frames:130}, normal:{presses:[{after:'N1',t:.10},{after:'N2',t:.20}],frames:120}, early:{presses:[{after:'N1',t:.10},{after:'N2',t:.05}],frames:120},
  chain:{presses:[{after:'N1',t:.10},{after:'N2',t:.32},{after:'N3',t:.10}],frames:110},
  N1move:{frames:60,move:{after:0,x:0,z:1}}, Dmove:{presses:[{after:'N1',t:.10}],frames:90,move:{after:0,x:0,z:1}}, N3move:{presses:[{after:'N1',t:.10},{after:'N2',t:.32}],frames:120,move:{after:0,x:0,z:1}} };
module.exports={...lib,recorder,JOBS};
if(require.main===module){ const [data,out,...names]=process.argv.slice(2), rec=recorder(data), r={}; for(const n of names.length?names:Object.keys(JOBS)) r[n]=rec(JOBS[n]); fs.writeFileSync(out,JSON.stringify(r)); for(const [n,x] of Object.entries(r)) console.log(n,x.rows.length,JSON.stringify(x.starts),'残り',x.left); }
