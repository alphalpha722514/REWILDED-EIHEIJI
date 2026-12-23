// 確認用：姿勢を測らず、変わらない形（肌・骨の逆行列・検査の格子・鞘）だけを治具から書き出す。168点は測らない
const fs=require('fs'),R=process.argv[2]; const {open,read}=require(R+'/tools/par-ar1/runtime.cjs');
const {evaluate}=open(R+'/.qa-cache/node_modules/three/build',{nataOutline:true}).scenario(.05);
const mesh=read('tools/qa/mesh-check.js'),at='  window.__meshCheckInfo=()=>{'; const keep="window.__k=[window.__meshCheck,window.__meshCheckInfo];";
evaluate("HOL.sheath.userData.wglb='sheath';"+keep+mesh.replace(at,()=>read('tools/par-arqa-r/diag-line.txt')+at)+";[window.__meshCheck,window.__meshCheckInfo]=window.__k;");
const r=evaluate(`(()=>{const D=window.__mcDiag,S=D.S(),g=pm.skin.geometry,vol=v=>({mn:Array.from(v.mn),dims:[v.nx,v.ny,v.nz],dist:Array.from(v.dist),tris:v.tris});
 HOL.sheath.updateMatrixWorld(true); const inv=new THREE.Matrix4().copy(HOL.sheath.matrixWorld).invert(), sh=[]; HOL.sheath.traverse(o=>{if(o.isMesh)sh.push({vis:o.visible,outline:!!o.userData.isOutline,m:new THREE.Matrix4().multiplyMatrices(inv,o.matrixWorld).toArray(),local:o.matrix.toArray(),p:Array.from(o.geometry.attributes.position.array),count:o.geometry.attributes.position.count});});
 return JSON.stringify({pos:Array.from(g.attributes.position.array),si:Array.from(g.attributes.skinIndex.array),sw:Array.from(g.attributes.skinWeight.array),bi:pm.skin.skeleton.boneInverses.map(m=>m.toArray()),bind:pm.skin.bindMatrix.toArray(),mode:pm.skin.bindMode,qv:S.qv,vols:Object.fromEntries(Object.entries(S.vols).map(([k,v])=>[k,vol(v)])),sheath:vol(D.sheathVol(HOL.sheath)),sh,chestRestY:S.chestRestY,parents:pm.skin.skeleton.bones.map(b=>pm.skin.skeleton.bones.indexOf(b.parent)),names:pm.skin.skeleton.bones.map(b=>b.name)});})()`);
fs.writeFileSync(process.argv[3],r); console.log(r.length);
