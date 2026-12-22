(()=>{ const F=__AR0F; const N=Object.keys(F[0].q); const bone={}; pm.root.traverse(n=>{ if(N.includes(n.name)&&!bone[n.name]) bone[n.name]=n; });
 const res={}; const v=new THREE.Vector3();
 for(const f of Object.keys(F)){
   for(const k of N){ bone[k].quaternion.fromArray(F[f].q[k]); bone[k].position.fromArray(F[f].p[k]); }
   pm.root.updateMatrixWorld(true); renderer.render(scene,camera);
   const inv=bone.body.matrixWorld.clone().invert(); let worst=0,wk='';
   for(const k of N){ bone[k].getWorldPosition(v).applyMatrix4(inv); const d=v.distanceTo(new THREE.Vector3().fromArray(F[f].rel[k])); if(d>worst){worst=d;wk=k;} }
   const mc=window.__meshCheck(); const over={}; for(const k in mc){ if(mc[k]&&mc[k].d>0.012) over[k]=mc[k].d; }
   res[f]={worstMm:+(worst*1000).toFixed(4),bone:wk,meshOver:over};
 }
 // 胸の下の小さな箱（24頂点）
 const box=[]; pm.root.traverse(o=>{ if(o.isMesh&&!o.isSkinnedMesh&&o.geometry.attributes.position.count===24){ let p=o.parent,c=[]; while(p&&p!==pm.root){c.push(p.name||p.type);p=p.parent;} box.push({path:c,visible:o.visible,matVisible:o.material&&o.material.visible,colorWrite:o.material&&o.material.colorWrite,opacity:o.material&&o.material.opacity,transparent:o.material&&o.material.transparent,type:o.material&&o.material.type,layers:o.layers.mask,userData:Object.keys(o.userData||{}),geomType:o.geometry.type}); } });
 res.box=box; return res; })()
