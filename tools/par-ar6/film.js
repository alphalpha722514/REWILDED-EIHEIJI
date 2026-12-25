// AR-6（AR-4 の写し）：本編の画面をそのまま撮る（game＝落ち着かせた戦闘カメラの全画面、crop＝その拡大、front・side・back＝補助の視点）。fx=false の時だけ、斬撃の帯・印・破片を隠す。
window.__ar6Film=(()=>{
  const V=(...a)=>new THREE.Vector3(...a), dirs={front:[.35,1],side:[1,.12],left:[-1,.12],back:[0,-1]};
  function shot(view,o={}){ const fx=o.fx===false?[typeof trail2!=='undefined'?trail2:null,typeof SLASH!=='undefined'?SLASH.mesh:null,...parts.map(p=>p.m)].filter(Boolean):[], hide=[...fx,...(o.foe===false?enemies.filter(e=>!e.removed).map(e=>e.m.g):[])], old=hide.map(x=>x.visible); hide.forEach(x=>x.visible=false); let cam=camera, data;
    if(dirs[view]){ const [x,z]=dirs[view], F=P.facing, fw=V(Math.sin(F),0,Math.cos(F)), rt=V(-fw.z,0,fw.x), c=V(P.x,groundH(P.x,P.z),P.z).addScaledVector(fw,.2); cam=camera.clone(); const l=Math.hypot(x,z); cam.position.copy(c).addScaledVector(rt,5*x/l).addScaledVector(fw,5*z/l); cam.position.y+=1.35; cam.lookAt(c.clone().add(V(0,.95,0))); cam.fov=34; cam.updateProjectionMatrix(); cam.updateMatrixWorld(true); }
    renderer.render(scene,cam); const s=renderer.domElement, c=document.createElement('canvas'), W=s.width, H=s.height, k=W/innerWidth; let r=[0,0,W,H]; if(dirs[view]){ const q=Math.min(W,H); r=[(W-q)/2,(H-q)/2,q,q]; } if(view==='crop'){ const p=pm.skin.skeleton.bones[2].getWorldPosition(V()).project(camera), q=Math.min(W,H*(innerWidth>innerHeight?.56:.42)); r=[Math.max(0,Math.min(W-q,(p.x+1)*W/2-q/2)),Math.max(0,Math.min(H-q,(1-p.y)*H/2+H*.05-q/2)),q,q]; }
    const w=o.w||Math.round(r[2]), h=Math.round(w*r[3]/r[2]); c.width=w; c.height=h; c.getContext('2d').drawImage(s,...r,0,0,w,h); data=c.toDataURL('image/jpeg',.88).split(',')[1]; hide.forEach((x,i)=>x.visible=old[i]); return data; }
  return {shot};
})();
