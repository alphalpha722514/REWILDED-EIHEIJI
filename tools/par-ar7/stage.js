// AR-7（AR-4 の写し）：本編の中で、カメラを落ち着かせてから、入力どおりに攻撃を続ける部品。
window.__ar7Stage=(()=>{
  const cam0=window.__ar7Camera; window.__ar7Fx?.manual(true); let foes=[], q=[], F=0, base=[0,0,0], rows=[], hits=[], pin=true, aim=true, frame=0, input=null; const input0=inputWorld;
  const camInfo=()=>({distance:Math.hypot(camera.position.x-P.x,camera.position.z-P.z),height:camera.position.y-groundH(P.x,P.z),fov:camera.fov});
  const place=()=>{ if(pin) for(const [e,x,z] of foes) if(!e.removed&&e.state!=='dead'){ e.x=x; e.z=z; } };
  function tick(dt=1/60){ place(); f11Sim(dt); cam0(dt); frame++; }
  // 治具を始めた直後の PC の画面では、カメラが25mほど離れた所から毎秒2mで寄ってくる。落ち着く（1秒で1mm以上動かない）まで待つ
  function settle(max=1500){ for(let i=0;i<60&&(P.atk||P.lastMv);i++) tick(); foes=enemies.filter(e=>!e.removed&&e.state!=='dead'&&Math.hypot(e.x-P.x,e.z-P.z)<12).map(e=>[e,e.x,e.z]); const from=camInfo(); let n=0, was=from; while(n<max){ for(let i=0;i<60;i++) tick(); n+=60; const c=camInfo(); if(Math.abs(c.distance-was.distance)<.001&&Math.abs(c.height-was.height)<.001) break; was=c; } P.st=100; P.lastMv=P.buffer=null; P.lastMvEnd=-9; return {from,to:camInfo(),frames:n}; }
  function begin(presses,o={}){ q=presses.map(([after,t,type])=>({after,t,type:type||'light'})); F=P.facing; rows=[]; hits=[]; frame=0; pin=o.pin??true; aim=o.aim!==false; input=o.input||null; base=[P.x,groundH(P.x,P.z),P.z]; P.st=100; if(o.foeTo) foes.forEach(f=>{ f[1]=P.x+Math.sin(F)*o.foeTo; f[2]=P.z+Math.cos(F)*o.foeTo; }); if(!o.none) tryAttack('light',F); }
  function press(){ const a=P.atk; if(q.length&&a&&a.id===q[0].after&&a.t>=q[0].t-1e-9){ tryAttack(q[0].type,aim?F:null); q.shift(); /* aim:false＝押した時の向きを決めず、移動の入力で向きを変えられる（本編の普通の操作） */ } }
  function step(dt=1/60){ press(); inputWorld=input?()=>input(P.atk,rows.at(-1))||{x:0,z:0,mag:0}:input0; tick(dt); const a=P.atk, L=window.__ar7Live?.state(); const r={i:frame,id:a?.id||null,t:a?a.t*a.sp:null,phase:L?.phase||null,lt:L?.phase?L.t:null,stop:S.hitstop,p:[P.x-base[0],P.z-base[2]],key:a?a.id+':'+(a.t*a.sp).toFixed(4):L?.phase==='tail'?'tail:'+L.t.toFixed(4):null}; rows.push(r); return r; }
  return {settle,begin,step,tick,camInfo,rows:()=>rows,foes:()=>foes,left:()=>q.length,base:()=>base,setInput:f=>input=f};
})();
