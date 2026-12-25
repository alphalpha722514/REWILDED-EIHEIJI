// AR-7：KI-18（斬撃の流線 SLASH が、古い側の約3分の1しか描かれない）だけを直す、独立した研究用の部品。第三段の候補・KI-15 とは関係なく、単独で入れ切りできる。本編のファイルは変えない。
// 原因：本編の slashDraw は、番号つきの三角形（1区間＝番号6個）に、描く数として「頂点の数」（列×2）を渡す。正しくは（列−1）×6。
// 使い方：api の後、live.js の前に読む。__ki18.set('off'｜'range'｜'fix'｜'art')。
//   range＝描く数だけを直す。　fix＝描く数に加えて、別の攻撃の点とつなげない（描く数を直すと、前の攻撃の終わりと次の攻撃の始まりをまたぐ帯も見えてしまうため）。
//   art＝fix に加えて、武器ごとに帯の見た目を整える（AR-7 の美術の案。入れ切りは直しと別）。①刃の側を一番明るく、古い側へ消す（今は刃の側の端が0まで暗くなり、刃とつながって見えない） ②内側（刃元）を暗くし、幅を刃先の側だけにする ③強攻撃と斧の大きな縦の光を弱く・短く ④鱗の武器の命中の破片を半分・短く。
// 第一段（N1）・第二段（D）の弧は別の仕組み SLF なので触らない。音・色・明るさ・消える速さ・点の数の上限（24）も変えない。
window.__ki18=(()=>{ "use strict"; const O={draw:slashDraw,tick:slashTick,damageEnemy,spawnParticles}; let mode='off', last=null, look=null, thin=0;
  const rows=()=>SLASH.lin?SLASH.cnt:SLASH.cnt*2-1, want=()=>Math.max(0,(rows()-1)*6);
  // 見た目の表（暫定）：k＝明るさ、w＝幅（刃先の側からの割合）、in＝内側の明るさ、f＝消える速さの倍率
  const LOOK={heavy:{k:.7,w:.62,in:.18,f:1.4},axe:{k:.72,w:.64,in:.2,f:1.3},club:{k:.65,w:.6,in:.22,f:1.2},thrust:{k:.7,w:.6,in:.22,f:1.1},nata:{k:.95,w:.85,in:.35,f:1}}; // 独立審査の後に1回だけ調整：斧・強攻撃は「描く数だけの直し」と最初の案の中間、鉈は「描く数だけの直し」に近く
  const group=a=>{ const id=P.weapon||''; return a.kind==='heavy'?LOOK.heavy:/axe/i.test(id)?LOOK.axe:/club/i.test(id)?LOOK.club:/spear|bamboo/i.test(id)?LOOK.thrust:LOOK.nata; };
  function paint(){ if(!look||!SLASH.mesh.visible) return; const p=SLASH.geo.attributes.position.array, c=SLASH.geo.attributes.color.array, R=rows(); for(let r=0;r<R;r++){ const f=R>1?r/(R-1):1, now=Math.pow(f,.9)*(.25+.75*f)*look.k; for(let i=0;i<3;i++){ const b=r*6+i, t=b+3, base=look.c[i]; p[b]=p[t]+(p[b]-p[t])*look.w; c[t]=base*now; c[b]=base*now*look.in; } } SLASH.geo.attributes.position.needsUpdate=true; SLASH.geo.attributes.color.needsUpdate=true; }
  slashDraw=()=>{ O.draw(); if(mode!=='off'&&SLASH.mesh.visible){ SLASH.geo.setDrawRange(0,want()); if(mode==='art'&&!SLASH.comet&&!window.__ar7Live?.state().phase) paint(); /* 第三段の候補の帯は変えない（比べる物を増やさない） */ } };
  slashTick=(atk,dt,held)=>{ if(mode==='art'&&atk&&atk!==last) look={...group(atk),c:atk.kind==='heavy'?[1,.8,.42]:[1,.95,.8]}; if((mode!=='fix'&&mode!=='art')||!SLASH.geo) return O.tick(atk,dt,held); const n=SLASH.cnt, h=SLASH.head, o=SLASH.mat.opacity, fresh=atk&&atk!==last, r=O.tick(atk,dt,held); if(fresh&&SLASH.head!==h){ if(n>0){ SLASH.cnt=1; slashDraw(); } last=atk; } if(mode==='art'&&look&&SLASH.head===h&&SLASH.mat.opacity<o){ SLASH.mat.opacity=Math.max(0,SLASH.mat.opacity-dt*3.5*(look.f-1)); if(SLASH.mat.opacity<=.02){ SLASH.cnt=0; SLASH.mesh.visible=false; } } return r; }; // 新しい攻撃の最初の点を足した時に、前の攻撃の点を捨てる（それまでは、前の帯は今までどおり薄くなって消える）
  spawnParticles=(x,y,z,n,col,spd,owner,lifeK)=>thin?O.spawnParticles(x,y,z,Math.ceil(n*.5),col,spd,owner,(lifeK??1)*.7):O.spawnParticles(x,y,z,n,col,spd,owner,lifeK);
  damageEnemy=(e,dmg,kind,ang,info)=>{ thin=mode==='art'&&info&&WEAPONS[info.weapon]?.scale?1:0; try{ return O.damageEnemy(e,dmg,kind,ang,info); }finally{ thin=0; } };
  return {set(m='fix'){ mode=m; last=null; look=null; },mode:()=>mode,rows,want,LOOK};
})();
