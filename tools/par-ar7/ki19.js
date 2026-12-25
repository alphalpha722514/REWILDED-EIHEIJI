// AR-7：KI-19（攻撃の途中で武器を持ち替えると、第一段の足の計算 p98Feet が、まだ決まっていない着地点 b.rLand を読んで例外になる）の、研究用の保護。本編のファイルは変えない。
// 直し方：着地点が無い時だけ、踏み込みの始まりの時刻で1回計算して着地点を決めてから、今の時刻を計算する。着地点がある時（ふつうの操作）は何も変えない
window.__ar7Ki19=(()=>{ "use strict"; const O=p98Feet; let on=true, n=0;
  p98Feet=(s,b,t)=>{ if(on&&t>=P98_PLAN.R.lift[1]&&!b.land[0]&&!b.rLand){ n++; O(s,b,P98_PLAN.R.lift[0]); } return O(s,b,t); };
  return {set:v=>{ on=!!v; },count:()=>n};
})();
