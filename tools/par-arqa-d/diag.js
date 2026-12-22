// AR-QA-D 診断：鉈（weaponMesh）の下のメッシュの構成と、検査点の各処理段階（局所→世界→握りの除外→胸・腰の休みへの逆変換→分け目→格子→深さ）。
window.__arqaD=(caseName)=>{
  const D=window.__mcDiag, S=D.S(), C=D.C, tmp=new THREE.Vector3();
  const h=a=>{ let x=2166136261>>>0; const u=new Uint8Array(a.buffer,a.byteOffset,a.byteLength); for(let i=0;i<u.length;i++){ x^=u[i]; x=Math.imul(x,16777619)>>>0; } return x.toString(16); };
  pm.g.updateMatrixWorld(true); if(typeof weaponRig!=='undefined') weaponRig.updateMatrixWorld(true);
  const hdR=D.wp(pm.armR.userData.hand), hdL=D.wp(pm.armL.userData.hand);
  const meshes=[]; let k=0;
  const pathOf=o=>{ const p=[]; let q=o; while(q&&q!==weaponMesh){ p.push(q.name||q.type); q=q.parent; } return p.reverse().join('/'); };
  const parentsVisible=o=>{ let q=o.parent; while(q){ if(!q.visible) return false; if(q===weaponMesh) break; q=q.parent; } return true; };
  weaponMesh.updateMatrixWorld(true);
  weaponMesh.traverse(o=>{ if(!o.isMesh) return; const P=o.geometry.attributes.position, I=o.geometry.index, step=Math.max(1,Math.floor(P.count/1200));
    const used=o.visible; // meshPts の条件：o.isMesh && o.visible（親の可視性は traverse で見ない）
    const info={i:k++,path:pathOf(o),visible:o.visible,parentsVisible:parentsVisible(o),isOutline:!!o.userData.isOutline,material:o.material&&o.material.type,side:o.material&&o.material.side,
      attr:{interleaved:!!P.isInterleavedBufferAttribute,itemSize:P.itemSize,arrayType:P.array.constructor.name,arrayLength:P.array.length,normalized:!!P.normalized,attributes:Object.keys(o.geometry.attributes).sort()},
      sampledLocalHash:(()=>{ const f=new Float32Array(Math.ceil(P.count/step)*3); let j=0; const v=new THREE.Vector3(); for(let i=0;i<P.count;i+=step){ v.fromBufferAttribute(P,i); f[j++]=Math.round(v.x*1e6)/1e6; f[j++]=Math.round(v.y*1e6)/1e6; f[j++]=Math.round(v.z*1e6)/1e6; } return h(f); })(),
      vertices:P.count,indices:I?I.count:0,positionHash:h(P.array),drawRange:[o.geometry.drawRange.start,o.geometry.drawRange.count],step,used,
      local:o.matrix.toArray().map(x=>+x.toFixed(6)),world:o.matrixWorld.toArray().map(x=>+x.toFixed(6)),
      relWeapon:new THREE.Matrix4().copy(weaponMesh.matrixWorld).invert().multiply(o.matrixWorld).toArray().map(x=>+x.toFixed(6))};
    if(used){ const pts=[]; let inHand=0, n=0, w=0, at=null;
      for(let i=0;i<P.count;i+=step){ const l=new THREE.Vector3().fromBufferAttribute(P,i); tmp.copy(l).applyMatrix4(o.matrixWorld); const p=[tmp.x,tmp.y,tmp.z];
        const hand=D.near(p,hdR,0.08)||D.near(p,hdL,0.08); if(hand){ inHand++; continue; }
        const r1=D.toRest(p,D.BN.chest).clone(), r0=D.toRest(p,D.BN.body).clone();
        const useChest=r1.y>=S.chestRestY, r=useChest?r1:r0, vol=S.vols.torso;
        const g=[Math.round((r.x-vol.mn[0])/C),Math.round((r.y-vol.mn[1])/C),Math.round((r.z-vol.mn[2])/C)];
        const d=D.inside('torso',p);
        if(d>0.01) n++; if(d>w){ w=d; at=i; }
        if(d>0) pts.push({v:i,local:[l.x,l.y,l.z].map(x=>+x.toFixed(6)),world:p.map(x=>+x.toFixed(6)),branch:useChest?'chest':'body',rest:[r.x,r.y,r.z].map(x=>+x.toFixed(6)),grid:g,d:+d.toFixed(3)}); }
      Object.assign(info,{sampled:Math.ceil(P.count/step),inHand,afterHand:Math.ceil(P.count/step)-inHand,torsoMax:+w.toFixed(3),torsoN:n,maxVertex:at,hitPoints:pts}); }
    meshes.push(info); });
  const used=meshes.filter(m=>m.used);
  const objs=[]; weaponMesh.traverse(o=>{ if(o.isMesh&&o.visible) objs.push(o); });
  let pair=null; for(const o of objs) if(o.userData.isOutline&&o.parent&&o.parent.isMesh){ const A=o.geometry.attributes.position, B=o.parent.geometry.attributes.position; let mx=0,mn=9; const a=new THREE.Vector3(), b=new THREE.Vector3();
    for(let i=0;i<A.count;i++){ a.fromBufferAttribute(A,i); b.fromBufferAttribute(B,i); const d=a.distanceTo(b); mx=Math.max(mx,d); mn=Math.min(mn,d); }
    pair={sameCount:A.count===B.count,minLocal:+mn.toFixed(6),maxLocal:+mx.toFixed(6),scale:+new THREE.Vector3().setFromMatrixScale(o.matrixWorld).x.toFixed(6)}; }
  const vol=S.vols.torso;
  return {outlineVsParent:pair,case:caseName,chestRestY:+S.chestRestY.toFixed(6),hands:{hdR,hdL},torsoGrid:{mn:vol.mn,dims:[vol.nx,vol.ny,vol.nz],tris:vol.tris,distHash:h(vol.dist)},weaponWorld:weaponMesh.matrixWorld.toArray().map(x=>+x.toFixed(6)),
    weaponChildren:weaponMesh.children.map(c=>c.type+':'+(c.name||'')),meshes,official:window.__meshCheck().weapon_torso};
};
