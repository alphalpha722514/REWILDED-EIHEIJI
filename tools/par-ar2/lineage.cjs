// AR-2：1.2cm を超えためり込みを、検査点で追って分ける。部位の名前が同じだけでは「引き継ぎ」としない。
// inherited＝最初の点から途切れず続く／worse＝引き継ぎのうち、部位の深さが入口より深くなった点／new＝入口に無かった／recurrence＝いったん 1.2cm 以下に戻った後、また超えた／unknown＝続いているが、点の重なりも近さ（部位から見て 2.5cm 以内）も無く、同じ物か分からない
module.exports=function lineage(rows,fromEntry){
  const live={}, ended={}, events=[], count={inherited:0,worse:0,new:0,recurrence:0,unknown:0}, order=[];
  const close=(a,b)=>{ const s=new Set(a.map(x=>x[0])); if(b.some(x=>s.has(x[0]))) return 'same'; const vol=x=>x[0].split('/')[1]; return a.some(x=>b.some(y=>vol(x)===vol(y)&&Math.hypot(x[2]-y[2],x[3]-y[3],x[4]-y[4])<.025/.9))?'near':'none'; };
  rows.forEach((r,i)=>{ const now=r.deep||{}, kinds=new Set();
    for(const k of Object.keys(live)) if(!now[k]){ live[k].resolved=r.t; ended[k]=live[k]; delete live[k]; }
    for(const [k,p] of Object.entries(now)){ const d=Math.max(...p.map(x=>x[1])); let e=live[k];
      if(!e){ const kind=i===0&&fromEntry?'inherited':ended[k]?'recurrence':'new'; e=live[k]={part:k,kind,first:r.t,firstDepth:d,peak:d,peakAt:r.t,points:p.length,maxPoints:p.length,resolved:null,worse:0,unknown:0,samples:0}; events.push(e); }
      else { const c=close(e.last,p); if(c==='none'){ e.unknown++; } }
      e.last=p; e.samples++; if(d>e.peak){ e.peak=d; e.peakAt=r.t; } e.maxPoints=Math.max(e.maxPoints,p.length);
      let kind=e.unknown?'unknown':e.kind; if(kind==='inherited'&&d>e.firstDepth+1e-9){ kind='worse'; e.worse++; } kinds.add(kind); }
    for(const k of kinds) count[k]++; order.push([...kinds]); });
  for(const e of events) delete e.last;
  return {summary:{...count,events:events.length,cleanFrom:(()=>{ let t=null; for(let i=rows.length-1;i>=0;i--){ if(Object.keys(rows[i].deep||{}).length) break; t=rows[i].t; } return t; })()},events,kinds:order};
};
