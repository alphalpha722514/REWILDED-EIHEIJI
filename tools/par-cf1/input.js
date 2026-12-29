// CF-1：入力の受付。三連撃の「次を押す時刻」を1コマずつずらし、次の技が出るか・いつ出るかを A・B・C と敵の数で比べる。押し方は本編と同じ入口（canvas の pointerdown）
window.__input=(()=>{ "use strict"; const L=window.__lab, click=window.__run.click;
  function one({mode,n,lay,press,stop}){ __cf1.set(mode); __ar7Fx.set({fx:!!stop,stop:!!stop,bal:'A'}); L.start(); L.skip(true); const Y=L.reset(n,lay||'fan'); for(let i=0;i<30;i++){ L.put(Y); L.step(1000/60); } L.clear(); const t0=L.now(); click(); let k=1, sw=L.swings(), at=[], lost=0; const order=[]; let pend=null;
    for(let i=0;i<220;i++){ if(L.swings()!==sw){ sw=L.swings(); if(P.atk){ L.put(Y); order.push(P.atk.id); at.push(+(L.now()-t0).toFixed(1)); } } const T=L.now()-t0; if(k<press.length+1&&T>=press[k-1]-1e-6){ click(); k++; } L.step(1000/60); if(k>press.length&&!P.atk&&T>press.at(-1)+400) break; } const G=L.log(); L.skip(false); return {mode,n,press,order,at,stuck:G.F.slice(-12).every(f=>f.frozen>f.ms/2000),freeze:+(G.F.reduce((s,f)=>s+f.frozen,0)*1000).toFixed(1)}; }
  function sweep({modes,ns}){ const out=[]; for(const mode of modes) for(const n of ns) for(let g=3;g<=48;g+=1){ const ms=g*1000/60; out.push(one({mode,n,press:[ms,ms*2]})); } return out; }
  return {one,sweep};
})();
