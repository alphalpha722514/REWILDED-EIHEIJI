// AR-5：場面（入力・移動・回避・のけぞり・画面の更新の速さ）を、本編の更新の順のまま流して、表示された姿勢を1コマずつ測る。Node の治具と Chromium の本編で同じ物を使う。
window.__ar5Flow=(()=>{
  const api=window.__ar1, names=pm.skin.skeleton.bones.map(b=>b.name), bones=pm.skin.skeleton.bones; let prev=null;
  const ang=(a,b)=>2*Math.acos(Math.min(1,Math.abs(a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3])))*180/Math.PI, r4=v=>+v.toFixed(4);
  function look(r,o){ const s=api.snap([P.x,groundH(P.x,P.z),P.z]), f=api.feetInfo(groundH(P.x,P.z)); r.hand=s.parents.pivot; r.sole=f.map(x=>r4(x.h)); const toe=f.map(x=>x.target); r.grip=r4(weaponMesh.getWorldPosition(new THREE.Vector3()).distanceTo(pm.armL.userData.hand.getWorldPosition(new THREE.Vector3())));
    if(prev){ r.dps=Object.fromEntries(names.map((n,i)=>[n,Math.round(ang(prev.s.bones[i].q,s.bones[i].q)/o.dt)]).filter(([,v])=>v>300)); r.step=toe.map((x,i)=>r4(Math.hypot(x[0]-prev.toe[i][0],x[2]-prev.toe[i][2]))); }
    if(o.limits){ const ex={}; s.bones.forEach((b,i)=>{ const q=new THREE.Euler().setFromQuaternion(new THREE.Quaternion(...b.q),'YXZ'), L=o.limits[names[i]]; if(L) [q.x,q.y,q.z].forEach((v,k)=>{ const d=v*180/Math.PI, e=Math.max(L[k][0]-d,d-L[k][1]); if(e>.01) ex[names[i]+'XYZ'[k]]=+e.toFixed(1); }); }); if(Object.keys(ex).length) r.joint=ex; }
    if(o.check){ const m=window.__meshCheck(); r.depth=Object.fromEntries(Object.entries(m).filter(([,v])=>v&&typeof v==='object'&&v.d>0).map(([k,v])=>[k,+v.d.toFixed(5)])); r.max=Math.max(0,...Object.values(r.depth)); r.over=Object.keys(r.depth).filter(k=>r.depth[k]>.012); }
    if(o.pose) r.pose=api.snap(); prev={s,toe}; return r; }
  // J：{press:[[後の攻撃,秒]…]（'N2+' は第二段の終わりからの秒）, foe, pin, move, moveAt（第何秒の後か）, dodge, hurt, hz（数か配列＝可変）, fine:{id,after,from,to,hz}, check:'third'|'all'|false, frames}
  function run(J){ const T=__ar5Stage, rows=[], ev=[]; prev=null; T.settle(60); prev=null; const s0=startAttack, d0=damageEnemy; startAttack=(...a)=>{ const was=P.atk&&[P.atk.id,r4(P.atk.t)], ok=s0(...a); if(ok) ev.push({start:P.atk.id,from:was}); return ok; }; damageEnemy=(...a)=>{ const r=d0(...a); ev.push({hit:P.atk?.id,t:P.atk&&r4(P.atk.t),dmg:a[1]}); return r; };
    const mv=J.move, plus=J.press.filter(p=>p[0].endsWith('+')), press=J.press.filter(p=>!p[0].endsWith('+')); let done=false, third=false, after=0, ended=null, k=0, time=0, nHz=0; const keep=inputWorld, hz=[].concat(J.hz||60);
    try{ T.begin(press,{none:J.none,foeTo:J.foeTo,pin:J.pin!==false,input:mv?()=>P.atk||T.left()||plus.length||(J.need&&!third)?{x:0,z:0,mag:0}:{x:mv[0],z:mv[1],mag:J.mag||1}:null});
      for(let i=0;i<(J.max||1500);i++){ const a=P.atk, L=__ar5Live.state(); if(a?.id==='N3') third=true; let dt=1/hz[nHz++%hz.length]; const F=J.fine; if(F&&(F.third?third:true)&&(a?a.id===F.id:F.id==='free')&&(F.id==='free'?true:a.t*a.sp>=F.from-1e-9&&a.t*a.sp<F.to-1e-9)) dt=1/F.hz;
        if(plus.length&&ended!=null&&time-ended>=plus[0][1]-1e-9){ tryAttack('light',P.facing); plus.shift(); }
        const at=(id,t)=>id==='tail'?third&&L.phase==='tail'&&L.t>=t-1e-6:a?.id===id&&a.t>=t-1e-6; for(const [w,fn] of [['dodge',()=>{ inputWorld=()=>({x:-1,z:0,mag:1}); tryDodge(); ev.push({dodge:!!P.dodge,at:a?r4(a.t):r4(L.t||0)}); }],['hurt',()=>{ hurtPlayer(10,P.x+Math.sin(P.facing),P.z+Math.cos(P.facing),2.5,enemies[0]); ev.push({hurt:true,stagger:P.stagger}); }]]) if(J[w]&&!done&&at(...J[w])){ done=true; fn(); }
        const r=T.step(dt); time+=dt; r.dt=r4(dt*1000)/1000; if(a&&a.id==='N2'&&!P.atk&&ended==null) ended=time; if(P.atk&&P.atk.id==='N3') third=true; r.dodge=!!P.dodge; r.stag=P.stagger>0; r.phase=__ar5Live.state().phase; r.entry=__ar5Live.state().entry;
        const ob=J.only, tn=r.id?r.t:null, want=ob?ob.some(o=>r.id===o[0]&&tn>=o[1]-1e-9&&tn<=o[2]+1e-9&&(o[0]!=='N1'||third||!o[3])):J.check==='all'||(J.check!==false&&(third||J.press.length<2)); look(r,{dt,check:want,limits:J.limits,pose:J.pose&&(J.pose==='all'||third)}); rows.push(r); if(!r.id&&!T.left()&&!plus.length&&(third||!J.need)&&(after+=dt)>(J.tailTime||.42)) break; }
    }finally{ startAttack=s0; damageEnemy=d0; inputWorld=keep; }
    return {rows,events:ev,log:__ar5Live.log()}; }
  return {look,run,reset(){ prev=null; }};
})();
