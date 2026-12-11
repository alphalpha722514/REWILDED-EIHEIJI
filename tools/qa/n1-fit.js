// 第96回の仕上げ（Claude）：1段目の主要ポーズの腕・手首・胸・腰の回りを、見える刃（刃元・刃先）が判定の曲線の通り道に近づくように探す（QA 用。本編には結果の表だけを入れる）
(()=>{
const D=Math.PI/180, vb=new THREE.Vector3(), vt=new THREE.Vector3();
function frame(){ const f=P.facing; return {fx:Math.sin(f),fz:Math.cos(f),rx:-Math.cos(f),rz:Math.sin(f)}; }
function rel(p){ const F=frame(), dx=p.x-P.x, dz=p.z-P.z; return [dx*F.fx+dz*F.fz, dx*F.rx+dz*F.rz, p.y-groundH(P.x,P.z)]; }
// 攻撃の時計を t に止めて姿勢を作り、見える刃と判定の刃元・刃先（主人公の前・体の右・上）を返す
function evalAt(t){ const a=P.atk; a.t=t; S.hitstop=0; animatePlayer(1e-4,0); pm.g.updateMatrixWorld(true); parN1Trail(vb,vt); const s=swingPts(a,t);
  return {vis:[rel(vb),rel(vt)],hit:[rel(s[1]),rel(s[2])]}; }
function err(t,k,orig,W){ const r=evalAt(t); let e=0; for(let j=0;j<3;j++){ const o=(W.off&&W.off[t.toFixed(4)])||[0,0,0]; e+=W.tip*(r.vis[1][j]-r.hit[1][j]-o[j])**2+W.root*(r.vis[0][j]-r.hit[0][j]-o[j])**2; }
  const key=PAR_N1_KEYS[k][1]; let g=0; for(const j of W.cols) g+=((key[j]-orig[j])/40)**2; let L=0; if(W.lim) for(const [j,[lo,hi]] of Object.entries(W.lim)){ const v=key[+j]; if(v<lo) L+=((lo-v)/5)**2; if(v>hi) L+=((v-hi)/5)**2; } let M=0; if(W.meshT&&W.meshT.some(x=>Math.abs(x-t)<1e-4)&&window.__meshCheck){ const m=window.__meshCheck(); for(const [k2,v] of Object.entries(m)) if(v&&v.d>0.012&&k2!=='sheath_gap') M+=(v.d-0.012)*(W.meshW||40); } return e+W.reg*g+L+M; }
// 1つのキーを座標降下で探す
function fitKey(k,W){ const key=PAR_N1_KEYS[k][1], t=PAR_N1_KEYS[k][0], orig=key.slice(); let best=err(t,k,orig,W);
  for(let step=24; step>=0.75; step/=2){ let improved=true, it=0; while(improved&&it<12){ improved=false; it++;
    for(const j of W.cols){ for(const s of [1,-1]){ const v0=key[j]; key[j]=v0+s*step; const e=err(t,k,orig,W); if(e<best-1e-6){ best=e; improved=true; } else key[j]=v0; } } } }
  return {t,err:+best.toFixed(4),key:key.map(x=>+x.toFixed(1)),orig}; }
// 補間の途中のキーを足す（今の補間の姿を初期値に）
function insertKey(t){ const P_=PAR_N1_KEYS; if(P_.some(k=>Math.abs(k[0]-t)<1e-4)) return; let i=0; while(i<P_.length&&P_[i][0]<t) i++;
  const prev=P_[i-1], next=P_[i]; const u=(t-prev[0])/(next[0]-prev[0]); P_.splice(i,0,[t,prev[1].map((x,j)=>x+(next[1][j]-x)*u)]); }
window.__n1fit=(opts)=>{ const W=Object.assign({tip:1,root:.5,reg:.02,cols:[3,4,5,6,7,8,12,13,14,15,26,27,28,29]},opts||{});
  // 攻撃を始めて、最初のコマで入りの姿勢を決める
  if(W.reset){ for(const [t,v] of W.reset){ const k=PAR_N1_KEYS.find(x=>Math.abs(x[0]-t)<1e-4); if(k) for(const [j,val] of Object.entries(v)) k[1][+j]=val; } }
  joy.id=null; P.lastMv=null; P.lastMvEnd=-9; P.buffer=null; tryAttack('light',P.facing); f11Sim(1/60);
  for(const t of (W.insert||[])) insertKey(t);
  const out=[]; for(const t of W.times){ const k=PAR_N1_KEYS.findIndex(x=>Math.abs(x[0]-t)<1e-4); out.push(fitKey(k,W)); }
  const check=[]; for(let t=0.10;t<=0.2501;t+=1/60){ const r=evalAt(t); check.push([+t.toFixed(3),r.vis[1].map(x=>+x.toFixed(2)),r.hit[1].map(x=>+x.toFixed(2))]); }
  const mesh=[]; if(window.__meshCheck) for(let t=0.10;t<=0.32;t+=1/60){ evalAt(t); const m=window.__meshCheck(); const o={}; for(const [k2,v] of Object.entries(m)) if(v&&v.d>0.012&&k2!=='sheath_gap') o[k2]=v.d; mesh.push([+t.toFixed(3),o]); }
  while(P.atk){ P.atk.t=P.atk.dur+1; f11Sim(1/60); }
  return {fits:out,keys:PAR_N1_KEYS.map(k=>[k[0],k[1].map(x=>+x.toFixed(1))]),check,mesh}; };
})();
