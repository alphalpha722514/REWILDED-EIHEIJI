// AR-3：候補の姿勢を、60Hz のゲームの時計で引ける表にする（film.py 用）。使い方：node tools/par-ar3/table.cjs DATA 候補.json 出力.json.gz [記録.json（N1 への連携・移動の出口も作る）]
const fs=require('node:fs'), zlib=require('node:zlib'), {environment,read,clean}=require('./env.cjs'), {builder}=require('./motion.cjs');
const [data,file,out,rec]=process.argv.slice(2), env=environment(data), entries=JSON.parse(read('docs/par/ar3/entries.json')), J=JSON.parse(fs.readFileSync(file,'utf8')), m=builder(env,entries)(J.motion), T={};
for(let i=0;i<28;i++) T['N3:'+(i/60).toFixed(4)]=m.at(Math.min(i/60,.46)).pose; for(let i=1;i<=30;i++) T['tail:'+(.45+i/60).toFixed(4)]=m.at(Math.min(.45+i/60,m.duration)).pose;
if(rec){ const {exits}=require('./exits.cjs'), x=exits(env,m,JSON.parse(fs.readFileSync(rec,'utf8'))); for(let i=0;i<22;i++) T['N1b:'+(i/60).toFixed(4)]=x.chain(i/60).pose; for(let i=1;i<=30;i++) T['move:'+(.45+i/60).toFixed(4)]=x.move((i-1)/60).pose; }
fs.writeFileSync(out,zlib.gzipSync(JSON.stringify(clean(T)))); console.log(out,Object.keys(T).length);
