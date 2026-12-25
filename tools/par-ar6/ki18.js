// AR-6：KI-18（斬撃の流線 SLASH が、古い側の約3分の1しか描かれない）だけを直す、独立した研究用の部品。第三段の候補・KI-15 とは関係なく、単独で入れ切りできる。本編のファイルは変えない。
// 原因：本編の slashDraw は、番号つきの三角形（1区間＝番号6個）に、描く数として「頂点の数」（列×2）を渡す。正しくは（列−1）×6。
// 使い方：api の後、live.js の前に読む。__ki18.set('off'｜'range'｜'fix')。
//   range＝描く数だけを直す。　fix＝描く数に加えて、別の攻撃の点とつなげない（描く数を直すと、前の攻撃の終わりと次の攻撃の始まりをまたぐ帯も見えてしまうため）。
// 第一段（N1）・第二段（D）の弧は別の仕組み SLF なので触らない。音・色・明るさ・消える速さ・点の数の上限（24）も変えない。
window.__ki18=(()=>{ "use strict"; const O={draw:slashDraw,tick:slashTick}; let mode='off', last=null;
  const rows=()=>SLASH.lin?SLASH.cnt:SLASH.cnt*2-1, want=()=>Math.max(0,(rows()-1)*6);
  slashDraw=()=>{ O.draw(); if(mode!=='off'&&SLASH.mesh.visible) SLASH.geo.setDrawRange(0,want()); };
  slashTick=(atk,dt,held)=>{ if(mode!=='fix'||!atk||atk===last||!SLASH.geo) return O.tick(atk,dt,held); const n=SLASH.cnt, h=SLASH.head, r=O.tick(atk,dt,held); if(SLASH.head!==h){ if(n>0){ SLASH.cnt=1; slashDraw(); } last=atk; } return r; }; // 新しい攻撃の最初の点を足した時に、前の攻撃の点を捨てる（それまでは、前の帯は今までどおり薄くなって消える）
  return {set(m='fix'){ mode=m; last=null; },mode:()=>mode,rows,want};
})();
