// AR-7：比べる設定（第三段の候補・演出・集団戦・帯）を、動きの途中で入れ替えて壊さないための部品。頼まれた切り替えは、攻撃・回避・よろけ・第三段の戻りが全部終わった次のコマの始めに、1回だけ行う。
window.__ar7Switch=(()=>{ "use strict"; const O=animatePlayer; let q=[], done=0; const calm=()=>!P.atk&&!P.dodge&&!(P.stagger>0)&&!P.dead&&!__ar7Live.state().phase&&!P.buffer;
  const flush=()=>{ if(q.length&&calm()){ const f=q; q=[]; for(const g of f) g(); done++; } };
  animatePlayer=(...a)=>{ flush(); return O(...a); };
  return {ask(f,key){ if(key) q=q.filter(g=>g.key!==key); f.key=key; q.push(f); },pending:()=>q.length,done:()=>done,calm};
})();
