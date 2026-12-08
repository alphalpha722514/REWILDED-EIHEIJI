// カメラの遮りの走査（2026-12-08、PA-R 第95回の最終仕上げ。QA 専用で本編に入れない）。
// tests/p3f-combat-ui-browser.py の「試作のカメラ」の測定が時々失敗する原因を調べた式。左柵の近くの立ち位置で、
// カメラの向きを −1.75〜−1.25 rad で変え、主人公からカメラへの線をさえぎる当たり（camObstruct）を1つずつ調べる。
// 使い方：ゲームを「設備とスズキの近くで戦う」で始め、window.__ev(この式) を評価する（tests/p3f-combat-ui-browser.py と同じ読み込み）。
(()=>{ const out=[]; const L=P3F_SITE.left; const px=L.x+1.4, pz=L.z+1.2; const gy=groundH(px,pz);
 const D=CAM.dist+0.15*2.4+0.35, Hh=CAM.h+0.045-0.125, shR=CAM.shoulder;
 for(let yaw=-1.75; yaw<=-1.25001; yaw+=0.025){ const fx=Math.sin(yaw), fz=Math.cos(yaw); const sx=-fz*shR, sz=fx*shR;
   const bx=px-fx*D+sx, bz=pz-fz*D+sz, by=gy+Hh; const t=camObstruct(px,gy+1.3,pz,bx,by,bz);
   const hits=[]; if(t<1){ const list=gridQuery(Math.min(px,bx)-0.5,Math.max(px,bx)+0.5,Math.min(pz,bz)-0.5,Math.max(pz,bz)+0.5); const gq=gridQuery;
     for(const b of list){ gridQuery=()=>[b]; const tb=camObstruct(px,gy+1.3,pz,bx,by,bz); gridQuery=gq; if(tb<1){ const o={}; for(const k of Object.keys(b)) if(typeof b[k]!=='object'&&typeof b[k]!=='function') o[k]=typeof b[k]==='number'?+b[k].toFixed(2):b[k]; o.t=+tb.toFixed(3); hits.push(o);} } }
   out.push({yaw:+yaw.toFixed(3),t:+t.toFixed(3),hits}); }
 return {px,pz,D,Hh,shR,site:{x:L.x,z:L.z},out}; })()
