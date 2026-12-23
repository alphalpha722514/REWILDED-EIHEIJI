// AR-3：隔離した研究用の再生。本編をそのまま 1/60秒ずつ進め（入力・時計・移動・命中・停止・カメラは本編の物）、第三段の間と戻りの間だけ、主人公の骨・足・装備を候補の姿勢に置き換えて描く。本編のファイルは変えない。
window.__ar3Film=(()=>{
  const liveCamera=updateCamera, api=()=>window.__ar1, V=(...p)=>new THREE.Vector3(...p); let base, table, foe=null, last=null, tailT=0, chained=false, hid=[], rows=[], third=false, second=false, q=[], F;
  function begin(t,presses){ base=[P.x,groundH(P.x,P.z),P.z]; table=t; foe=enemies.filter(e=>!e.removed&&e.state!=='dead').map(e=>[e,e.x,e.z]); q=presses.slice(); F=P.facing; rows=[]; last=null; chained=false; tailT=0; }
  const views={front:[.35,1],side:[1,.12],back:[0,-1],left:[-1,.12]};
  function step(move){
    const a=P.atk; if(q.length&&a&&a.id===q[0].after&&a.t>=q[0].t-1e-9){ tryAttack('light',F); q.shift(); }
    if(move&&!P.atk&&last==='N3'){ inputWorld=()=>({x:Math.sin(F),z:Math.cos(F),mag:1}); }
    const n3=P.atk?.id==='N3'; for(const [e,x,z] of foe){ e.x=x; e.z=z; } /* 猿は AR-1 と同じ正面1.9mに置き直す */ f11Sim(1/60); liveCamera(1/60);
    const b=P.atk; if(b?.id==='N3'){ last='N3'; tailT=0; } else if(b&&last==='N3'){ chained=true; last='N1b'; } else if(!b&&last==='N3'){ tailT=tailT?tailT+1/60:b0(n3)+1/60; }
    let key=null; if(table&&(last==='N3'||last==='N1b')) key=b?(last==='N1b'?'N1b:'+b.t.toFixed(4):'N3:'+b.t.toFixed(4)):last==='N3'?(move?'move:':'tail:')+tailT.toFixed(4):null;
    let used=null, gap=null; if(key){ const p=table[key]; if(p){ gap=Math.hypot(p.hero.p[0]-(P.x-base[0]),p.hero.p[2]-(P.z-base[2])); api().apply(p,base); used=key; } }
    const r={id:b?.id||null,t:b?.t??null,tail:last==='N3'&&!b?tailT:null,key,used:!!used,gap,stop:S.hitstop,p:[P.x-base[0],P.z-base[2]],hit:S.shake,parent:api().snap().parents.pivot}; rows.push(r); return r; }
  let t0=.45; const b0=n3=>{ return .45; }; // 60Hz で最後に見えた N3 の時計（0.45秒）の次のコマから戻りの続き
  function shot(view,w){ const fx=[typeof trail2!=='undefined'?trail2:null,typeof SLASH!=='undefined'?SLASH.mesh:null].filter(Boolean), old=fx.map(o=>o.visible); if(last==='N3') fx.forEach(o=>o.visible=false); let cam=camera; if(view!=='game'){ const [x,z]=views[view], fw=V(Math.sin(F),0,Math.cos(F)), rt=V(-fw.z,0,fw.x), c=V(P.x,groundH(P.x,P.z),P.z).addScaledVector(fw,.25); cam=camera.clone(); cam.position.copy(c).addScaledVector(rt,4.6*x/Math.hypot(x,z)).addScaledVector(fw,4.6*z/Math.hypot(x,z)); cam.position.y+=1.25; cam.lookAt(c.clone().add(V(0,1.05,0))); cam.fov=36; cam.updateProjectionMatrix(); cam.updateMatrixWorld(true); }
    const foe=enemies.filter(e=>!e.removed), fv=foe.map(e=>e.m.g.visible); if(view!=='game') foe.forEach(e=>e.m.g.visible=false); const bits=view==='game'||typeof parts==='undefined'?[]:parts.map(p=>p.m).filter(m=>m.visible); bits.forEach(m=>m.visible=false); renderer.render(scene,cam); const s=renderer.domElement.toDataURL('image/jpeg',.9).split(',')[1]; foe.forEach((e,i)=>e.m.g.visible=fv[i]); bits.forEach(m=>m.visible=true); fx.forEach((o,i)=>o.visible=old[i]); return s; }
  return {begin,step,shot,rows:()=>rows};
})();
