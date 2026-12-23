// AR-QA-R：Node と Chromium で同じこのコードを流し、1測定点の検査の対象・途中の段階・結果をまとめて取り出す（補助の診断。合否は正式な mesh-check.js の値で決める）。
// 前に読むもの：正式な mesh-check.js（1.2cm の側が window.__meshCheck）、診断の写し（正式な道具＋diag-line.txt の1行）、tools/par-arqa-f/stages.js。
window.__arqaR=(name,pose,withVolumes)=>{
  const time=[S.time,S.mode,F11.hold,P.atk?P.atk.id:'none'];
  const frame=__ar1Browser.frame(name,pose,false,false,false); // 骨と装備へ保存した値をそのまま入れ、正式な検査を呼ぶ（撮影・実地点への移動はしない）
  const stage=__arqaF(true), D=window.__mcDiag, V=D.S().vols, B='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  const b64=a=>{ const u=new Uint8Array(a.buffer,a.byteOffset,a.byteLength), s=[]; for(let i=0;i<u.length;i+=3){ const n=(u[i]<<16)|((u[i+1]||0)<<8)|(u[i+2]||0);
    s.push(B[n>>18]+B[(n>>12)&63]+(i+1<u.length?B[(n>>6)&63]:'=')+(i+2<u.length?B[n&63]:'=')); } return s.join(''); };
  const flat=p=>Float64Array.from(p.flat()), same=(a,b)=>{ if(a.length!==b.length||!a.length) throw Error('点の数が正式な道具と違う'); a.forEach((p,i)=>p.forEach((x,k)=>{ if(x!==b[i][k]) throw Error('点の座標が正式な道具と違う'); })); };
  const hands=[stage.hands.hdR,stage.hands.hdL], inHand=p=>hands.some(h=>D.near(p,h,0.08)), limit=0.012+1e-9;
  // 部品別（本体・輪郭線）。拾い方は正式な meshPts・bladePts と同じで、つないだ点が正式な点と1つも違わないことを確かめる
  const objs=[]; weaponMesh.traverse(o=>{ if(o.isMesh&&o.visible) objs.push(o); });
  const inv=new THREE.Matrix4().copy(weaponMesh.matrixWorld).invert();
  const pts=objs.map(o=>{ const A=o.geometry.attributes.position, step=Math.max(1,Math.floor(A.count/1200)), out=[], w=new THREE.Vector3(); for(let i=0;i<A.count;i+=step){ w.fromBufferAttribute(A,i).applyMatrix4(o.matrixWorld); out.push([w.x,w.y,w.z]); } return out; });
  const blade=pts.map(list=>list.filter(p=>new THREE.Vector3(...p).applyMatrix4(inv).y< -0.25));
  same(pts.flat(),D.meshPts(weaponMesh)); same(blade.flat(),D.bladePts(weaponMesh));
  const over=(f,list,skip)=>list.reduce((n,p)=>n+(!(skip&&skip(p))&&f(p)>limit?1:0),0);
  const vol=(v,list,skip)=>{ const r=D.worst(v,list,skip); return {d:r.d,n:r.n,over:over(p=>D.inside(v,p),list,skip)}; };
  const hol=HOL.sheath, sv=D.sheathVol(hol), hi=new THREE.Matrix4().copy(hol.matrixWorld).invert(), q=new THREE.Vector3();
  const weapon=objs.map((o,k)=>({isOutline:!!o.userData.isOutline, sampled:pts[k].length, bladePoints:blade[k].length,
    weapon_torso:{torso:vol('torso',pts[k],inHand)}, weapon_head:{head:vol('head',pts[k],inHand)},
    weapon_legs:Object.fromEntries(['thighL','thighR','shinL','shinR'].map(v=>[v,vol(v,pts[k],inHand)])),
    blade_arms:Object.fromEntries(['farmL','farmR','uarmL','uarmR'].map(v=>[v,vol(v,blade[k])])),
    weapon_sheath:{sheath:(()=>{ const r=D.worstIn(sv,hol,pts[k]); return {d:r.d,n:r.n,over:over(p=>D.look(sv,q.set(...p).applyMatrix4(hi)),pts[k])}; })()}}));
  const qv=D.S().qv, sheath=D.meshPts(hol), volume=v=>({mn:v.mn,dims:[v.nx,v.ny,v.nz],tris:v.tris,dist:b64(v.dist)}), g=pm.skin.geometry;
  const inputs={arms:Object.fromEntries(Object.entries(qv).map(([k,l])=>[k,{count:l.length,ids:b64(Uint32Array.from(l)),points:b64(flat(D.skinPts(l)))}])), sheath:{count:sheath.length,points:b64(flat(sheath))}};
  const volumes=withVolumes?{body:Object.fromEntries(Object.entries(V).map(([k,v])=>[k,volume(v)])),sheath:volume(sv),
    skin:{vertices:g.attributes.position.count,drawRange:[g.drawRange.start,g.drawRange.count],...Object.fromEntries(['position','skinIndex','skinWeight'].map(k=>[k,b64(Float32Array.from(g.attributes[k].array))])),index:b64(Uint32Array.from(g.index.array))}}:'なし';
  const snap=__ar1.snap(), after=[S.time,S.mode,F11.hold,P.atk?P.atk.id:'none'];
  return {time,after,snap,frame,stage,weapon,inputs,volumes};
};
