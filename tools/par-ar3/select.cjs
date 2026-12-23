// AR-3 工程B：保存済みの振り抜き21姿勢を、時間の下限だけでなく「全身で振っているか・刃が前を通るか・連携に間に合うか」で比べる。めり込みは測らない（軽い計算だけ）。
// 使い方：node tools/par-ar3/select.cjs DATA 記録.json 出力.json
const fs=require('node:fs'), {environment,gz,domain}=require('./env.cjs'), [data,recFile,out]=process.argv.slice(2);
const env=environment(data), {c,api,G}=env, T=G.THREE, N=c.names, lim=domain.jointDegPerSec, rec=JSON.parse(fs.readFileSync(recFile,'utf8'));
const row=(r,id,t,last=true)=>{ const l=r.rows.filter(x=>x.clock?.id===id&&Math.abs(x.clock.t-t)<1e-6); return (last?l.at(-1):l[0]).pose; };
const entry=row(rec.D,'N2',.35), guard=c.guard, tail=rec.D.rows.find(x=>x.par?.tail&&x.par.b97t>.45).pose, wind=[.05,.0833333333333].map(t=>row(rec.N1,'N1',t)); // N1 の振りかぶり
const floor=(a,b)=>{ let m=[0,'']; for(const n of Object.keys(lim)){ const i=N.indexOf(n), v=c.angle(a.bones[i].q,b.bones[i].q)/lim[n]; if(v>m[0]) m=[v,n]; } return m; };
const yaw=p=>{ const q=new T.Quaternion(...p.bones[0].q).multiply(new T.Quaternion(...p.bones[1].q)), v=new T.Vector3(0,0,1).applyQuaternion(q); return Math.atan2(v.x,v.z)*180/Math.PI; }; // 胸の世界の向き（＋＝体の左）
const blade=p=>{ api.apply(p); const h=p.hero.p, o=api.observation, w=env.evaluate('__n3rMotion.endpoints()'); return w; };
const ends=env.evaluate('__n3rMotion.endpoints()').map(v=>v.clone());
const line=p=>{ api.apply(p); const m=env.evaluate('weaponMesh'); return ends.map(v=>m.localToWorld(v.clone()).toArray().map((x,i)=>x-p.hero.p[i])); };
const az=([b,t])=>Math.atan2((b[0]+t[0])/2,(b[2]+t[2])/2)*180/Math.PI, dir=([b,t])=>{ const d=t.map((x,i)=>x-b[i]), n=Math.hypot(...d); return d.map(x=>+(x/n).toFixed(2)); };
const rows=gz('docs/par/ar1/map.json.gz').states.filter(s=>s.role.finish).map(s=>{ const p=s.p, up=floor(entry,p), back=floor(p,guard), chain=wind.map(w=>floor(p,w)), sweep=Array.from({length:13},(_,i)=>{ const q=c.interpolate(entry,p,i/12), l=line(q); return {u:i/12,az:az(l),z:Math.min(l[0][2],l[1][2]),zTip:l[1][2],y:l[1][1]}; });
  const l=line(p), front=sweep.filter(x=>Math.abs(x.az)<30&&x.zTip>.5).length;
  return {id:s.id,reach:up[0],reachBy:up[1],back:back[0],backBy:back[1],toTail:floor(p,tail)[0],toN1:chain.map(x=>x[0]),chestYaw:yaw(p),torsoTurn:yaw(p)-yaw(entry),bladeAz:az(l),bladeTip:l[1].map(x=>+x.toFixed(2)),bladeDir:dir(l),frontSamples:front,bodyShare:(yaw(p)-yaw(entry))/(((az(l)-az(line(entry)))+360)%360||1),head:c.euler(p.bones[2].q).map(x=>+x.toFixed(0))}; }).sort((a,b)=>a.reach+a.back-b.reach-b.back);
const res={entry:{what:'D の時計 0.35秒（切替の瞬間）',chestYaw:yaw(entry),bladeAz:az(line(entry)),tip:line(entry)[1]},guard:{chestYaw:yaw(guard)},N1wind:wind.map(w=>({chestYaw:yaw(w),tip:line(w)[1]})),rows}; fs.writeFileSync(out,JSON.stringify(res,null,1)+'\n');
const f=(x,n=3)=>x.toFixed(n); console.log('入口 胸の向き',f(res.entry.chestYaw,0),'刃の方位',f(res.entry.bladeAz,0),'構えの胸',f(res.guard.chestYaw,0)); console.log('id   到達  復帰(構え) 計  →戻り途中 →N1振りかぶり 胸の向き 胴の回り 刃の方位 先 向き 前を通る点/13 頭');
for(const r of rows) console.log(r.id,f(r.reach),r.reachBy,f(r.back),f(r.reach+r.back),f(r.toTail),r.toN1.map(x=>f(x,2)).join('/'),f(r.chestYaw,0),f(r.torsoTurn,0),f(r.bladeAz,0),r.bladeTip.join(','),r.bladeDir.join(','),r.frontSamples,r.head.join(','));
