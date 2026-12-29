// CF-1：集団戦の命中の感じを比べる、独立した部品。本編・AR-7 の部品は変えず、外から包むだけ。
// A＝今のまま（何もしない）
// B＝一振り（多段の技は当たりの窓ごと）で世界が止まるのは、最初の命中の1回だけ。2体目からの命中では、残りの停止を延ばさない・張り直さない。1体だけに当たった時は A と完全に同じ
// C＝B に、①敵ごとの見た目の反応（当たった所で一瞬食い込んで震え、刃の向きへ流れる。段ごとに強さを変える）②2体目からの打撃音を小さく・敵のいる向きから・重なる音はまとめる ③2体目からの火花と破片を減らす、を足す。①〜③は別々に切れる
// 変えない物：威力・当たり・攻撃の時計・受付・よろけや行動不能の時間・敵の本当の位置（e.x・e.z）・押し出し・カメラ。C の①は、描く模型の位置と傾きだけを動かす
window.__cf1=(()=>{ "use strict"; const V3=THREE.Vector3, O={sweepHits,swingPts,spawnParticles,nataHitSound,updateEnemies,f11Sim}; let mode='A', part={react:true,sound:true,spark:true}, hit=null, rep=null, sndT=-9, still=false, look=false, at=0; const on=k=>mode==='C'&&part[k];
  const GAIN={N1:.8,N2:1,N3:1.45}, HOLD={N1:.034,N2:.042,N3:.06}, SLIDE=.10, NEAR=[0,1,.5,.36,.28,.24,.2]; // GAIN＝流れる強さ、HOLD＝食い込む時間（秒、ゲームの時計。見た目だけ）、NEAR＝何体目かで音・火花を小さくする割合。どれも暫定
  const own=a=>{ const w=a.wi??0; if(!a.cf1||a.cf1.w!==w) a.cf1={w,n:0}; return a.cf1; };
  swingPts=(a,t,...r)=>{ if(look) at=t; return O.swingPts(a,t,...r); }; // 当たりを調べている時の、刃の時刻（当たった瞬間の刃の向きを知るため。値は変えない）
  sweepHits=(a,t0,t1,cb)=>{ look=true; try{ return O.sweepHits(a,t0,t1,(e,x,y,z)=>{ const s=own(a), s0=S.hitstop, x0=e.x, z0=e.z, hp=e.hp, t=at; look=false; s.n++; if(s.n===1) rep={id:a.id,n:0,ms:0,stops:0}; if(rep) rep.n++; hit={n:s.n,a,e}; try{ cb(e,x,y,z); }finally{ hit=null; } if(mode!=='A'&&s.n>1) S.hitstop=s0; if(on('react')&&e.hp!==hp) strike(e,a,x0,z0,t); /* かわされた時は反応させない */ look=true; }); }finally{ look=false; } };
  // ---- 止まった長さの記録（画面の表示と検査が読む。ゲームには使わない）
  f11Sim=raw=>{ const t=S.time, slow=S.slowmo>0; const r=O.f11Sim(raw); const f=Math.min(raw,F11D.rawMax)-(S.time-t); if(rep&&!slow&&P.stagger<=0){ if(f>1e-4){ rep.ms+=f*1000; if(!still) rep.stops++; still=S.hitstop>0; /* 遅い画面では、1コマの途中で停止が終わる */ } else still=false; } return r; };
  // ---- C①：敵ごとの反応
  const tip=(a,t)=>swingPts(a,Math.max(0,t),[0,0,0,0].map(()=>new V3()))[2].clone();
  function strike(e,a,x0,z0,t){ if(!e.m||!e.m.g) return; const d=tip(a,t+.008).sub(tip(a,t-.008)); /* 当たった瞬間の刃の動き。コマの終わりの時刻で取ると、振り終わりの向きになり、遅い画面や強攻撃で敵が手前へ傾いた（独立審査の指摘） */ d.y=0; if(d.lengthSq()<1e-6) d.set(Math.sin(P.facing),0,Math.cos(P.facing)); d.normalize(); const w=new V3(e.x-P.x,0,e.z-P.z); if(w.lengthSq()<1e-6) w.set(Math.sin(P.facing),0,Math.cos(P.facing)); w.normalize(); d.multiplyScalar(.8).addScaledVector(w,.45); { const k=d.dot(w); if(k<.35) d.addScaledVector(w,.35-k); } d.normalize(); // 刃の動く向き＋主人公から離れる向き。必ず主人公から離れる側へ
    const k=(GAIN[a.id]||(a.kind==='heavy'?1.5:1))*(e.type==='bear'||e.type==='boss'?.35:e.type==='mutant'?.7:1); undo(e); e.cf1={t:0,h:HOLD[a.id]||.05,x:x0,z:z0,d,k,i:0}; e.pk=0; /* 試作の弾み（一瞬で動いて戻る）の代わり */ if(e.h36){ e.h36.vx+=d.x*11*k; e.h36.vz+=d.z*11*k; } }
  const undo=e=>{ const c=e.cf1, g=e.m?.g; if(c&&c.r&&g){ g.rotation.set(...c.r); c.r=null; } }; // 足した傾きを、次の計算の前に必ず戻す（積み重ならないように）
  updateEnemies=dt=>{ for(const e of enemies) if(e.cf1) undo(e); O.updateEnemies(dt); for(const e of enemies){ const c=e.cf1, g=e.m?.g; if(!c) continue; c.t+=dt; c.i++; const u=(c.t-c.h)/SLIDE; if(e.removed||!g||u>=2.2){ e.cf1=null; continue; } const s=u<=0?1:u>=1?0:(1-u)**3, ox=c.x-e.x, oz=c.z-e.z; if(s>0&&Math.hypot(ox,oz)<2.2) /* 強攻撃の押し出しは 1.6m */{ g.position.x+=ox*s; g.position.z+=oz*s; } // 食い込んでいる間は当たった所に見せ、その後 0.1秒で本当の位置へ滑らせる
      if(u<=0){ const j=.035*c.k*(c.i%2?1:-1); g.position.x+=c.d.x*j; g.position.z+=c.d.z*j; } const L=.20*c.k*(u<=0?.45:Math.sin(Math.min(1,.18+u*.45)*Math.PI)*.95); c.r=[g.rotation.x,g.rotation.y,g.rotation.z]; g.rotateOnWorldAxis(new V3(c.d.z,0,-c.d.x),L); } };
  // ---- C②：2体目からの打撃音。1体目は今の音のまま
  nataHitSound=(heavy=false)=>{ if(!on('sound')||heavy||!hit||!AC) return O.nataHitSound(heavy); const now=AC.currentTime; if(hit.n===1){ sndT=now; return O.nataHitSound(heavy); } if(now-sndT<.03) return; /* ほぼ同時の音は、鳴っている音にまとめる */ sndT=now; const keep=master; let p=null; if(AC.createStereoPanner){ const v=new V3(hit.e.x-camera.position.x,0,hit.e.z-camera.position.z).normalize(), r=new V3(1,0,0).applyQuaternion(camera.quaternion); p=AC.createStereoPanner(); p.pan.value=Math.max(-.6,Math.min(.6,v.dot(r)*1.1)); p.connect(master); master=p; } try{ (P.atk?.id==='N3'&&__ar7Fx.opt().fx&&NATA_SND.C3?NATA_SND.C3:p2On(P.atk)&&PAR_N2.snd?NATA_SND[['C','C2s','C2h'][PAR_N2.snd]]:NATA_SND.C).hit(NEAR[Math.min(hit.n,6)],true); }finally{ master=keep; } };
  // ---- C③：2体目からの火花・破片
  spawnParticles=(x,y,z,n,...r)=>O.spawnParticles(x,y,z,on('spark')&&hit&&hit.n>1?Math.max(1,Math.round(n*NEAR[Math.min(hit.n,6)])):n,...r);
  return {set(m,q={}){ if(!/^[ABC]$/.test(m)) throw new Error('候補は A・B・C'); mode=m; part={react:true,sound:true,spark:true,...q}; if(!on('react')) for(const e of enemies) if(e.cf1){ undo(e); e.cf1=null; } },mode:()=>mode,part:()=>({...part}),last:()=>rep&&{...rep}};
})();
