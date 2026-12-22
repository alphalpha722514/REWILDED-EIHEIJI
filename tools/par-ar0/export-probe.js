(async()=>{
 if(!THREE.GLTFExporter){ await new Promise((res,rej)=>{ const s=document.createElement('script'); s.src='/.qa-cache/node_modules/three/examples/js/exporters/GLTFExporter.js'; s.onload=res; s.onerror=rej; document.head.appendChild(s); }); }
 pm.root.updateMatrixWorld(true);
 const rigid=[]; let i=0;
 pm.root.traverse(o=>{ if(!o.visible) return; if(o.isMesh&&!o.isSkinnedMesh){ o.name='rig'+(i++)+'_'+(o.name||''); let p=o.parent,path=[]; while(p&&p!==pm.root){ path.push(p.name||p.type); p=p.parent; }
   o.geometry.computeBoundingBox(); const bb=o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld);
   rigid.push({name:o.name,path,verts:o.geometry.attributes.position.count,min:bb.min.toArray(),max:bb.max.toArray(),mw:o.matrixWorld.toArray()}); } });
 const inv=pm.root.matrixWorld.clone().invert();
 for(const r of rigid){ const m=new THREE.Matrix4().fromArray(r.mw); r.mwRoot=inv.clone().multiply(m).toArray(); }
 const ex=new THREE.GLTFExporter(); const buf=await new Promise(res=>ex.parse(pm.root,res,{binary:true,onlyVisible:true}));
 const b=new Uint8Array(buf); let s=''; for(let k=0;k<b.length;k+=0x8000) s+=String.fromCharCode.apply(null,b.subarray(k,k+0x8000));
 return {size:b.length,b64:btoa(s),rigid,rootMW:pm.root.matrixWorld.toArray(),skinned:(()=>{let n=0;pm.root.traverse(o=>{if(o.isSkinnedMesh&&o.visible)n++;});return n;})()};
})()
