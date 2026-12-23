// AR-QA-F：Node と Chromium で同じこのコードを流し、鉈の検査の全段階を、検査する全頂点について書き出す（補助の診断。合否は正式な mesh-check.js で決める）。
// 前に tools/par-arqa-d/mesh-check-diag.js（正式な道具の写し＋内部の関数を出す1行）を読んでおく。数は丸めずに Float64 のまま出す。
window.__arqaF=(withArrays)=>{
  const D=window.__mcDiag, S=D.S(), C=D.C, vol=S.vols.torso;
  if(C!==0.012) throw Error('1.2cm の格子ではない');
  const B='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  const b64=a=>{ const u=new Uint8Array(a.buffer,a.byteOffset,a.byteLength); let s=[]; for(let i=0;i<u.length;i+=3){ const n=(u[i]<<16)|((u[i+1]||0)<<8)|(u[i+2]||0);
    s.push(B[n>>18]+B[(n>>12)&63]+(i+1<u.length?B[(n>>6)&63]:'=')+(i+2<u.length?B[n&63]:'=')); } return s.join(''); };
  const m=o=>o.matrixWorld.toArray(), trs=o=>({p:o.position.toArray(),q:o.quaternion.toArray(),s:o.scale.toArray()});
  pm.g.updateMatrixWorld(true); weaponRig.updateMatrixWorld(true); weaponMesh.updateMatrixWorld(true);
  const hdR=D.wp(pm.armR.userData.hand), hdL=D.wp(pm.armL.userData.hand);
  const all=[]; weaponMesh.traverse(o=>{ if(o.isMesh) all.push(o); });
  // 点の配列は、1つにまとめた配列（InterleavedBufferAttribute）でも別々でも同じになるよう、getX/Y/Z で同じ順に取り出す
  const vec=a=>{ const f=new Float32Array(a.count*3); for(let i=0;i<a.count;i++){ f[i*3]=a.getX(i); f[i*3+1]=a.getY(i); f[i*3+2]=a.getZ(i); } return f; };
  const meshes=all.map((o,k)=>{ const g=o.geometry, P=g.attributes.position, I=g.index; let q=o, chain=true; while(q){ if(!q.visible) chain=false; if(q===weaponMesh) break; q=q.parent; }
    const step=Math.max(1,Math.floor(P.count/1200)), r={k, parent:o.parent===weaponMesh?'weaponMesh':all.indexOf(o.parent), children:o.children.length, visible:o.visible, visibleChain:chain, isOutline:!!o.userData.isOutline, parLook:!!o.userData.parLook,
      side:o.material.side, vertices:P.count, indices:I?I.count:0, drawRange:[g.drawRange.start,g.drawRange.count===Infinity?null:g.drawRange.count], interleaved:!!P.isInterleavedBufferAttribute, step, local:trs(o), world:m(o)};
    if(withArrays) r.arrays={position:b64(vec(P)), normal:g.attributes.normal?b64(vec(g.attributes.normal)):null, index:I?b64(Uint32Array.from({length:I.count},(_,i)=>I.getX(i))):null};
    if(o.visible){ const n=Math.ceil(P.count/step), id=new Uint32Array(n), F=new Float64Array(n*18); const l=new THREE.Vector3(), w=new THREE.Vector3(); let j=0;
      for(let i=0;i<P.count;i+=step,j++){ id[j]=i; l.fromBufferAttribute(P,i); w.copy(l).applyMatrix4(o.matrixWorld); const p=[w.x,w.y,w.z];
        const hand=D.near(p,hdR,0.08)||D.near(p,hdL,0.08), c=D.toRest(p,D.BN.chest).clone(), b=D.toRest(p,D.BN.body).clone(), up=c.y>=S.chestRestY, low=b.y<S.chestRestY, x=up?c:b;
        F.set([l.x,l.y,l.z, w.x,w.y,w.z, hand?1:0, c.x,c.y,c.z, b.x,b.y,b.z, (up?1:0)+(low?2:0), Math.round((x.x-vol.mn[0])/C),Math.round((x.y-vol.mn[1])/C),Math.round((x.z-vol.mn[2])/C), D.inside('torso',p)],j*18); }
      r.points={ids:b64(id), stages:b64(F), fields:18}; }
    return r; });
  return {revision:THREE.REVISION, bones:pm.skin.skeleton.bones.map(b=>({n:b.name,...trs(b),world:m(b)})), hero:{g:m(pm.g),root:m(pm.root),skin:m(pm.skin)},
    gear:{pivot:m(weaponPivot),weapon:m(weaponMesh),rig:m(weaponRig),hip:m(HOL.hip),sheath:m(HOL.sheath),sheathParent:HOL.sheath.parent===HOL.hip?'hip':'other', hipParent:HOL.hip.parent===pm.body?'body':'other', wglb:weaponMesh.userData.wglb,
      weaponParent:weaponMesh.parent===weaponPivot?'pivot':weaponMesh.parent===weaponRig?'rig':'other', pivotParent:weaponPivot.parent===pm.armL.userData.hand?'right':'other', weaponVisible:weaponMesh.visible},
    hands:{hdR,hdL}, chestRestY:S.chestRestY, grid:{C,mn:vol.mn,dims:[vol.nx,vol.ny,vol.nz],tris:vol.tris,dist:b64(vol.dist)},
    meshes, official:window.__meshCheck(), officialGrid:__ar1.calibrationSignature().grid, diagCopy:window.__arqaFdiag()};
};
