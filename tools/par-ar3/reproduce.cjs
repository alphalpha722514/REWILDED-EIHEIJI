// AR-3 工程A-2：AR-2 の reproduce.json が ok:false になった最後の桁の差（最大 1.7e-15）の切り分け。AR-1 の保存した姿勢を、入力の姿勢の作り方だけを替えて作り直して比べる（正式な検査は呼ばない）。
// 使い方：node tools/par-ar3/reproduce.cjs DATA 出力.json
const fs=require('node:fs'), {environment,maker,gz}=require('../par-ar2/lib.cjs'), {smooth,round,clean}=require('../par-ar2/lib.cjs'), env=environment(process.argv[2]), {c,api,G}=env, T=G.THREE, N=c.names, st=Object.fromEntries(gz('docs/par/ar1/map.json.gz').states.map(s=>[s.id,s.p])), R=gz('docs/par/ar1/replay.json.gz').paths, P=require('../par-ar2/paths.json'), out={};
const diff=(a,b)=>{ let m=0,at=null,n=0; a.bones.forEach((x,i)=>['p','q','s'].forEach(k=>x[k].forEach((v,j)=>{ const d=Math.abs(v-b.bones[i][k][j]); if(d>0) n++; if(d>m){ m=d; at=N[i]+'.'+k; } }))); return {max:m,at,count:n}; };
const norm=p=>{ const q=structuredClone(p); q.bones.forEach(b=>b.q=new T.Quaternion(...b.q).normalize().toArray()); return q; };
for(const [name,s] of Object.entries(P)){ const p=R[name], f=p.frames, D=p.duration, ends={ '保存した経路の端の姿勢':[f[0].pose,f.at(-1).pose] }; if(s.from) ends['地図の姿勢']=[st[s.from],st[s.to]]; for(const [k,[a,b]] of Object.entries({...ends})) ends[k+'＋もう一度正規化']=[norm(a),norm(b)];
  const o=out[name]={}; for(const [k,[a,b]] of Object.entries(ends)){ const fwd=maker(env,{p:a,id:s.from},{p:b,id:s.to},D,{inlet:!!s.inlet}); let w={max:0,count:0}, frames=0; for(const x of f){ const u=x.t/D, ticks=Math.max(1,Math.ceil(D*120-1e-8))*4, q=fwd.pose(Math.round(u*ticks)/ticks).pose, d=diff(q,x.pose); if(d.max>0) frames++; w={max:Math.max(w.max,d.max),at:d.max>w.max?d.at:w.at,count:w.count+d.count}; } o[k]={...w,frames,of:f.length}; }
  // 端の姿勢そのものの差（地図と、経路に保存した端）
  if(s.from) o['端の差（地図と経路）']=[diff(st[s.from],f[0].pose),diff(st[s.to],f.at(-1).pose)];
  // 四元数の長さの誤差
  o['長さの誤差の最大']=Math.max(...f.flatMap(x=>x.pose.bones.map(b=>Math.abs(Math.hypot(...b.q)-1)))); }
fs.writeFileSync(process.argv[3],JSON.stringify(out,null,1)+'\n'); console.log(JSON.stringify(out,null,1));
