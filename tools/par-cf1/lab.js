// CF-1：集団戦の停止の原因を切り分ける計測の部品。試遊版の HTML をそのまま使い、画面の時計を1コマずつ進めて、停止（S.hitstop）への全部の書き込み・命中・入力・音・描画の処理時間を記録する。ゲームの処理は変えない。
window.__lab=(()=>{ "use strict";
  const now0=performance.now.bind(performance), raf0=window.requestAnimationFrame.bind(window); let on=false, t=0, q=[], id=1, skip=false;
  window.requestAnimationFrame=f=>{ if(!on) return raf0(f); q.push(f); return id++; }; performance.now=()=>on?t:now0();
  const R0=renderer.render.bind(renderer); renderer.render=(s,c)=>{ if(skip) scene.updateMatrixWorld(); else R0(s,c); };
  // ---- 停止への書き込み（誰が・いつ・何秒にしたか）。減る方（時計の処理）は合計だけ
  let hs=S.hitstop, W=[], frame=0, swing=null, swings=0, target=null, cur=null;
  const who=()=>{ const L=new Error().stack.split('\n').slice(3,9).map(x=>(x.match(/at (?:Object\.|window\.)?([\w$.]+) /)||[])[1]||'').filter(x=>x&&!/^eval$/.test(x)); return L.slice(0,4).join('<'); };
  Object.defineProperty(S,'hitstop',{configurable:true,enumerable:true,get:()=>hs,set:v=>{ if(v>=hs&&!(v===0&&hs===0)) W.push({frame,t:+t.toFixed(2),gt:+S.time.toFixed(4),from:+hs.toFixed(4),to:+v.toFixed(4),atk:P.atk?.id||null,sw:swings,foe:target,who:who()}); hs=v; }});
  const D0=damageEnemy; let H=[]; damageEnemy=(e,d,k,a,info)=>{ const pre=e.hp; target=e.labId??e.id; const r=D0(e,d,k,a,info); H.push({frame,t:+t.toFixed(2),gt:+S.time.toFixed(4),at:P.atk?+(P.atk.t*(P.atk.sp||1)).toFixed(4):null,atk:P.atk?.id||null,sw:swings,foe:target,dmg:+(pre-e.hp).toFixed(3),by:info?.sz?'suzuki':'player'}); return r; };
  const SW0=sweepHits; sweepHits=(...a)=>{ try{ return SW0(...a); }finally{ target=null; } };
  let A=[]; const X0=sfx; sfx=(n,...a)=>{ A.push({frame,t:+t.toFixed(2),n}); return X0(n,...a); };
  let pc=0; const SP0=spawnParticles; spawnParticles=(x,y,z,n,...a)=>{ pc+=n; return SP0(x,y,z,n,...a); };
  let F=[], prev=null, seq=0; const tip=new THREE.Vector3();
  function step(ms){ frame++; const gt=S.time, js=now0(); t+=ms; const L=q; q=[]; for(const f of L) f(t); const cost=now0()-js; const a=P.atk; if(a!==prev){ if(a) swings++; prev=a; }
    const vis=parts.reduce((n,p)=>n+(p.m.visible?1:0),0); const r={i:frame,ms:+ms.toFixed(3),t:+t.toFixed(2),gt:+S.time.toFixed(5),frozen:+(ms/1000-(S.time-gt)).toFixed(5),hs:+hs.toFixed(4),atk:a?.id||null,at:a?+(a.t*(a.sp||1)).toFixed(4):null,sw:swings,buf:P.buffer?.k||null,js:+cost.toFixed(2),pc,vis,mode:S.mode,hp:P.hp,stg:+(P.stagger||0).toFixed(3)}; pc=0; F.push(r); return r; }
  // ---- 敵の置き方。labId＝番号。動かない（気絶のまま）・体力 9999
  const D=Math.PI/180; let foes=[], base=null;
  const LAY={same:n=>Array.from({length:n},(_,i)=>[0,1.7]),fan:n=>n===1?[[0,1.7]]:Array.from({length:n},(_,i)=>[60-120*i/(n-1),1.7]),tight:n=>n===1?[[0,1.7]]:Array.from({length:n},(_,i)=>[25-50*i/(n-1),1.7]),line:n=>Array.from({length:n},(_,i)=>[0,1.1+i*.35]),far:n=>Array.from({length:n},(_,i)=>[60-120*i/Math.max(1,n-1),5])};
  function put(L){ foes.forEach((e,i)=>{ const w=P.facing+L[i][0]*D; e.x=P.x+Math.sin(w)*L[i][1]; e.z=P.z+Math.cos(w)*L[i][1]; e.px=e.x; e.pz=e.z; }); }
  function reset(n,lay,type='monkey',o={}){ for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); base??=[P.x,P.z,P.facing]; [P.x,P.z,P.facing]=o.at||base; P.atk=null; P.buffer=P.lastMv=null; P.lastMvEnd=-9; P.st=100; P.hp=P.maxHp; P.stagger=0; P.dodge=null; hs=0; S.shake=S.slowmo=0; P.full=100; if(P.weapon) P.dur=WEAPONS[P.weapon].maxDur; const L=LAY[lay](n);
    foes=L.map(([a,d],i)=>{ const w=P.facing+a*D, e=spawnEnemy(type,P.x+Math.sin(w)*d,P.z+Math.cos(w)*d,'duel',{aggro:true}); e.labId=i; if(!o.live){ e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=1e6; } return e; }); return L; }
  return {start(){ if(!on){ t=now0(); on=true; } },stop(){ on=false; const L=q; q=[]; for(const f of L) raf0(f); },step,reset,put,LAY,foes:()=>foes,skip:v=>{ skip=v; },clear(){ F=[]; W=[]; H=[]; A=[]; pc=0; },log:()=>({F,W,H,A}),now:()=>t,swings:()=>swings,info:()=>({programs:renderer.info.programs?.length,tex:renderer.info.memory.textures,geo:renderer.info.memory.geometries,calls:renderer.info.render.calls,tri:renderer.info.render.triangles})};
})();
