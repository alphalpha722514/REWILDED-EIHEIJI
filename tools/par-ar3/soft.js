// AR-3：探索のための安い当たりの目安（正式な検査ではない。合否には使わない）。正式な道具と同じ格子・除外で、点を間引いて重なりの深さの和を出す。
window.__ar3Soft=(()=>{
  const D=window.__mcDiag, S=D.S(), C=D.C, sk=pm.skin, bones=sk.skeleton.bones, inv=sk.skeleton.boneInverses, bind=sk.bindMatrix, v=new THREE.Vector3(), M=new THREE.Matrix4(), I=new THREE.Matrix4();
  const FR={body:0,chest:1,head:2,thighL:9,shinL:10,thighR:12,shinR:13,uarmL:3,farmL:4,uarmR:6,farmR:7}, LEGS=['thighL','thighR','shinL','shinR'], ARMS=['farmL','farmR','uarmL','uarmR'], every=(l,n)=>l.filter((_,i)=>i%n===0), Q={upL:S.qv.upL,loL:S.qv.loL,upR:every(S.qv.upR,3),loR:every(S.qv.loR,3)};
  const gear=root=>{ const r=[]; root.traverse(o=>{ if(o.isMesh&&o.visible){ const P=o.geometry.attributes.position, st=Math.max(1,Math.floor(P.count/1200))*7; for(let i=0;i<P.count;i+=st) r.push([o,new THREE.Vector3().fromBufferAttribute(P,i)]); } }); return r; };
  const W=gear(weaponMesh), H=gear(HOL.sheath), sv=D.sheathVol(HOL.sheath), bladeLocal=W.map(([o,p])=>{ const q=p.clone(); let x=o; while(x!==weaponMesh){ x.updateMatrix(); q.applyMatrix4(x.matrix); x=x.parent; } return q.y< -.25; });
  // 格子の目の数を、まわりの8つの目の平均で滑らかに読む（正式な道具は最も近い1つの目。ここは探索の勾配を出すための目安）
  const look=(vol,x,y,z)=>{ const fx=(x-vol.mn[0])/C,fy=(y-vol.mn[1])/C,fz=(z-vol.mn[2])/C,a=Math.floor(fx),b=Math.floor(fy),c=Math.floor(fz); if(a<0||b<0||c<0||a+1>=vol.nx||b+1>=vol.ny||c+1>=vol.nz) return 0; const u=fx-a,v=fy-b,w=fz-c,D2=vol.dist,Y=vol.ny,Z=vol.nz,g=(i,j,k)=>D2[(i*Y+j)*Z+k]; return (1-u)*((1-v)*((1-w)*g(a,b,c)+w*g(a,b,c+1))+v*((1-w)*g(a,b+1,c)+w*g(a,b+1,c+1)))+u*((1-v)*((1-w)*g(a+1,b,c)+w*g(a+1,b,c+1))+v*((1-w)*g(a+1,b+1,c)+w*g(a+1,b+1,c+1))); };
  return function(){ // 前に姿勢を入れて updateMatrixWorld しておく
    const F={}; for(const [k,b] of Object.entries(FR)) F[k]=I.multiplyMatrices(bones[b].matrixWorld,inv[b]).multiply(bind).invert().elements.slice(); F.sheath=I.copy(HOL.sheath.matrixWorld).invert().elements.slice();
    const at=(m,p)=>[m[0]*p.x+m[4]*p.y+m[8]*p.z+m[12],m[1]*p.x+m[5]*p.y+m[9]*p.z+m[13],m[2]*p.x+m[6]*p.y+m[10]*p.z+m[14]], out={}; let sum=0;
    const add=(k,n)=>{ if(n>.7){ const e=n-.7; sum+=e*e; out[k]=Math.max(out[k]||0,n); } }, torso=p=>{ let q=at(F.chest,p); if(q[1]>=S.chestRestY) return look(S.vols.torso,...q); q=at(F.body,p); return q[1]<S.chestRestY?look(S.vols.torso,...q):0; }, vol=(k,p)=>look(S.vols[k],...at(F[k],p));
    const wp=o=>o.getWorldPosition(new THREE.Vector3()), shL=wp(pm.armL), shR=wp(pm.armR), hd=wp(pm.armL.userData.hand), P={}; for(const k in Q) P[k]=Q[k].map(i=>sk.boneTransform(i,new THREE.Vector3()).applyMatrix4(sk.matrixWorld));
    for(const p of P.upL){ if(p.distanceTo(shL)>=.12) add('upL_torso',torso(p)); add('upL_head',vol('head',p)); } for(const p of P.upR){ if(p.distanceTo(shR)>=.12) add('upR_torso',torso(p)); add('upR_head',vol('head',p)); }
    for(const p of P.loL){ add('loL_torso',torso(p)); add('loL_head',vol('head',p)); add('cross',Math.max(vol('uarmR',p),vol('farmR',p))); } for(const p of P.loR){ add('loR_torso',torso(p)); add('loR_head',vol('head',p)); for(const k of LEGS) add('loR_legs',vol(k,p)); }
    W.forEach(([o,q],i)=>{ const p=v.copy(q).applyMatrix4(o.matrixWorld); if(p.distanceTo(hd)>=.08){ add('weapon_torso',torso(p)); add('weapon_head',vol('head',p)); for(const k of LEGS) add('weapon_legs',vol(k,p)); } if(bladeLocal[i]) for(const k of ARMS) add('blade_arms',vol(k,p)); add('weapon_sheath',look(sv,...at(F.sheath,p))); });
    for(const [o,q] of H){ const p=v.copy(q).applyMatrix4(o.matrixWorld); add('sheath_torso',torso(p)); for(const k of LEGS) add('sheath_legs',vol(k,p)); for(const k of ARMS) add('sheath_arms',vol(k,p)); }
    return {sum,parts:out,points:{...Object.fromEntries(Object.entries(Q).map(([k,l])=>[k,l.length])),weapon:W.length,sheath:H.length}}; };
})();
