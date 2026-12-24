// AR-5（AR-4 の写し）：計測の回数を自動で記録する（docs/par/ar5/ledger.jsonl）。失敗・中断した道具の分も、終わる時に書く。
const fs=require('node:fs'), path=require('node:path'), file=path.join(__dirname,'../../docs/par/ar5/ledger.jsonl');
function ledger(tool,note=''){ const e={tool,note,environment:'node',start:new Date().toISOString(),officialPoints:0,light:0}; let done=false; const end=code=>{ if(done) return; done=true; e.end=new Date().toISOString(); e.exit=code; fs.appendFileSync(file,JSON.stringify(e)+'\n'); }; process.on('exit',end); process.on('SIGTERM',()=>{ end('SIGTERM'); process.exit(143); });
  e.watch=env=>{ e.officialPoints+=3; const f=env.c.measure; env.c.measure=(...a)=>{ e.officialPoints++; return f(...a); }; return env; }; return e; } // 治具の起動で正式な検査を3回呼ぶ
module.exports={ledger};
