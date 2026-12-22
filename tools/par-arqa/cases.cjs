// AR-QA：比べる保存済みの姿勢（作業の前に決めたもの。新しい姿勢は作らない）
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const root=path.resolve(__dirname,'../..');
const gz=f=>JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(root,f))));
module.exports=function cases(){
  const rep=gz('docs/par/ar1/replay.json.gz'), map=gz('docs/par/ar1/map.json.gz');
  const n1=map.states.find(s=>s.id==='p0001'&&s.source==='N1-0');
  const cal=rep.calibration.find(r=>r.name==='n3r-early-0667');
  return [
    {name:'N1-0',kind:'N1',src:'docs/par/ar1/map.json.gz p0001（AR-1 の参照 N1-0）',t:0,pose:n1.p},
    {name:'D-early',kind:'D',src:'docs/par/ar1/replay.json.gz paths.inlet-early.frames[0]（最後に表示した D）',t:rep.paths['inlet-early'].frames[0].t,pose:rep.paths['inlet-early'].frames[0].pose},
    {name:'D-normal',kind:'D',src:'docs/par/ar1/replay.json.gz paths.inlet-normal.frames[0]',t:rep.paths['inlet-normal'].frames[0].t,pose:rep.paths['inlet-normal'].frames[0].pose},
    {name:'D-late',kind:'D',src:'docs/par/ar1/replay.json.gz paths.inlet-late.frames[0]',t:rep.paths['inlet-late'].frames[0].t,pose:rep.paths['inlet-late'].frames[0].pose},
    {name:'N3R-early-0667',kind:'不合格例',src:'docs/par/ar1/replay.json.gz calibration.n3r-early-0667',t:cal.t,pose:cal.pose},
  ];
};
