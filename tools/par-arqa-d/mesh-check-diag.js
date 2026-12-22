// AR-QA-D：tools/qa/mesh-check.js（6f37e8f）の診断用の写し。違いは window.__mcDiag を出す1行だけ。検査の結果は本物と同じ。
// QA 専用（本編には入れない）：表示しているモデルの面（肌・服）で、体・武器・鞘の貫通と浮きを測る（2026-12-06、PA-R の監査）。
// 関節のカプセルの近似（pose-metrics.py の self_collision）は胴を太さ15cm の棒で代え、上腕と胴・手・見た目の武器を測っていなかった。
// 方法：休みの姿勢（バインドの形）で、胴・頭・腿・すねの部位ごとに中身の詰まった格子（1.2cm）を作る（各列で面の最初と最後の交点の間を中とする）。
//   各コマで、前腕・手・上腕・武器・鞘の点を、その部位の骨の動き（描画と同じ骨の行列）の逆で休みの姿勢へ戻し、格子の中なら貫通とする。
//   深さは格子の中で外までの距離（格子の目の数×大きさ、目安）。意図した接触（肩の付け根から 12cm・手の中の柄 8cm）は除く。
// 使い方：pose-capture.py が POSE_MESH=1 の時に読み込み、各コマで window.__meshCheck() を呼ぶ。
(()=>{
  const C=window.__meshC||0.012; // 格子の大きさ。浅い重なりを見る時は window.__meshC=0.006（2026-12-08）
  const BN={body:0,chest:1,head:2,armL:3,foreL:4,handL:5,armR:6,foreR:7,handR:8,legL:9,shinL:10,footL:11,legR:12,shinR:13,footR:14};
  const VOL={torso:[0,1],head:[2],thighL:[9],shinL:[10],thighR:[12],shinR:[13],uarmL:[3],farmL:[4,5],uarmR:[6],farmR:[7,8]}; // 中身を作る部位（主な骨）。腕は 2026-12-08 から（腕どうし・刃と手）
  const QRY={upL:[3],loL:[4,5],upR:[6],loR:[7,8]};
  let S=null;
  const v=new THREE.Vector3(), M=new THREE.Matrix4(), Mi=new THREE.Matrix4(), Mb=new THREE.Matrix4();
  function domBone(geo,i){ const SI=geo.attributes.skinIndex.array, SW=geo.attributes.skinWeight.array; let b=0,w=-1; for(let k=0;k<4;k++){ if(SW[i*4+k]>w){ w=SW[i*4+k]; b=SI[i*4+k]; } } return b; }
  function buildVol(geo,tris,bones){
    const P=geo.attributes.position.array, set=new Set(bones), T=[];
    for(const [a,b,c] of tris){ if(set.has(domBone(geo,a))&&set.has(domBone(geo,b))&&set.has(domBone(geo,c))) T.push([a,b,c]); }
    return buildVolTris(P,T);
  }
  // 2026-12-11（第96回の準備）：骨の無い模型（鞘）にも使えるように、点の列と三角形から中身の格子を作る所を分けた（中身の決め方は同じ）
  function buildVolTris(P,T){
    let mn=[9e9,9e9,9e9], mx=[-9e9,-9e9,-9e9]; for(const t of T) for(const i of t) for(let k=0;k<3;k++){ mn[k]=Math.min(mn[k],P[i*3+k]); mx[k]=Math.max(mx[k],P[i*3+k]); }
    mn=mn.map(x=>x-C); const nx=Math.ceil((mx[0]-mn[0])/C)+2, ny=Math.ceil((mx[1]-mn[1])/C)+2, nz=Math.ceil((mx[2]-mn[2])/C)+2;
    const occ=new Uint8Array(nx*ny*nz), lo=new Float32Array(ny*nz).fill(9e9), hi=new Float32Array(ny*nz).fill(-9e9);
    // 各三角形を、x の向きの列（y,z の格子点）と交わらせ、列ごとの最初と最後の交点を残す（服の重なりがあっても外側の殻で中を決める）
    for(const [a,b,c] of T){ const A=[P[a*3],P[a*3+1],P[a*3+2]], B=[P[b*3],P[b*3+1],P[b*3+2]], D=[P[c*3],P[c*3+1],P[c*3+2]];
      const y0=Math.max(0,Math.floor((Math.min(A[1],B[1],D[1])-mn[1])/C)), y1=Math.min(ny-1,Math.ceil((Math.max(A[1],B[1],D[1])-mn[1])/C));
      const z0=Math.max(0,Math.floor((Math.min(A[2],B[2],D[2])-mn[2])/C)), z1=Math.min(nz-1,Math.ceil((Math.max(A[2],B[2],D[2])-mn[2])/C));
      const d=(B[2]-D[2])*(A[1]-D[1])+(D[1]-B[1])*(A[2]-D[2]); if(Math.abs(d)<1e-12) continue;
      for(let yi=y0;yi<=y1;yi++) for(let zi=z0;zi<=z1;zi++){ const y=mn[1]+yi*C, z=mn[2]+zi*C;
        const l1=((B[2]-D[2])*(y-D[1])+(D[1]-B[1])*(z-D[2]))/d, l2=((D[2]-A[2])*(y-D[1])+(A[1]-D[1])*(z-D[2]))/d, l3=1-l1-l2;
        if(l1<-1e-6||l2<-1e-6||l3<-1e-6) continue; const x=l1*A[0]+l2*B[0]+l3*D[0], j=yi*nz+zi; if(x<lo[j]) lo[j]=x; if(x>hi[j]) hi[j]=x; } }
    for(let yi=0;yi<ny;yi++) for(let zi=0;zi<nz;zi++){ const j=yi*nz+zi; if(hi[j]<lo[j]) continue; const x0=Math.max(0,Math.ceil((lo[j]-mn[0])/C)), x1=Math.min(nx-1,Math.floor((hi[j]-mn[0])/C)); for(let xi=x0;xi<=x1;xi++) occ[(xi*ny+yi)*nz+zi]=1; }
    // 外までの距離（6近傍の幅優先。目の数）
    const N6=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]], dist=new Uint8Array(nx*ny*nz), q=[];
    for(let i=0;i<occ.length;i++) if(occ[i]){ const xi=Math.floor(i/(ny*nz)), yi=Math.floor(i/nz)%ny, zi=i%nz; let edge=xi===0||yi===0||zi===0||xi===nx-1||yi===ny-1||zi===nz-1; if(!edge) for(const [dx,dy,dz] of N6) if(!occ[((xi+dx)*ny+yi+dy)*nz+zi+dz]){ edge=true; break; } if(edge){ dist[i]=1; q.push(i); } }
    for(let h=0;h<q.length;h++){ const i=q[h], xi=Math.floor(i/(ny*nz)), yi=Math.floor(i/nz)%ny, zi=i%nz; for(const [dx,dy,dz] of N6){ const X=xi+dx,Y=yi+dy,Z=zi+dz; if(X<0||Y<0||Z<0||X>=nx||Y>=ny||Z>=nz) continue; const k=(X*ny+Y)*nz+Z; if(occ[k]&&!dist[k]){ dist[k]=Math.min(255,dist[i]+1); q.push(k); } } }
    return {mn,nx,ny,nz,dist,tris:T.length};
  }
  function setup(){
    const sk=pm.skin, geo=sk.geometry, idx=geo.index.array, dr=geo.drawRange, end=Math.min(idx.length,dr.start+dr.count);
    const used=new Uint8Array(geo.attributes.position.count), tris=[]; for(let i=dr.start;i+2<end;i+=3){ tris.push([idx[i],idx[i+1],idx[i+2]]); used[idx[i]]=used[idx[i+1]]=used[idx[i+2]]=1; }
    const vols={}; for(const [k,b] of Object.entries(VOL)) vols[k]=buildVol(geo,tris,b);
    const qv={}; for(const k in QRY) qv[k]=[]; for(let i=0;i<used.length;i+=2){ if(!used[i]) continue; const b=domBone(geo,i); for(const [k,bs] of Object.entries(QRY)) if(bs.includes(b)) qv[k].push(i); }
    // 胴は body と chest の2本の骨。休みの姿勢で chest の骨より上は chest、下は body の動きで戻す
    // 2026-12-22（KI-16）：three r128 の SkinnedMesh は updateMatrixWorld のたびに bindMatrixInverse を「今の matrixWorld の逆」で上書きする（bindMode 'attached'）。
    // そのため旧式（bindMatrixInverse を掛ける）は主人公の今の位置・向きに左右され、上志比では -5.784 になり分け目が体の外へ出ていた。
    // 骨の休みの位置（boneInverses の逆＝バインドした時の世界）をジオメトリの座標へ戻すには、バインドした時の行列 bindMatrix の逆を使う。
    const chestRestY=new THREE.Vector3().setFromMatrixPosition(new THREE.Matrix4().copy(sk.skeleton.boneInverses[1]).invert()).applyMatrix4(new THREE.Matrix4().copy(sk.bindMatrix).invert()).y;
    S={sk,geo,vols,qv,chestRestY};
  }
  // 世界の点を、骨 b の動きの逆で休みの姿勢（ジオメトリの座標）へ戻す
  function toRest(p,b){ const sk=S.sk; Mb.multiplyMatrices(sk.skeleton.bones[b].matrixWorld,sk.skeleton.boneInverses[b]); M.multiplyMatrices(sk.matrixWorld,sk.bindMatrixInverse).multiply(Mb).multiply(sk.bindMatrix); Mi.copy(M).invert(); return v.set(p[0],p[1],p[2]).applyMatrix4(Mi); }
  function look(vol,r){ const xi=Math.round((r.x-vol.mn[0])/C), yi=Math.round((r.y-vol.mn[1])/C), zi=Math.round((r.z-vol.mn[2])/C); if(xi<0||yi<0||zi<0||xi>=vol.nx||yi>=vol.ny||zi>=vol.nz) return 0; return vol.dist[(xi*vol.ny+yi)*vol.nz+zi]*C; }
  function inside(name,p){ if(name==='torso'){ const r1=toRest(p,BN.chest); const d1=r1.y>=S.chestRestY?look(S.vols.torso,r1):0; const r0=toRest(p,BN.body); const d0=r0.y<S.chestRestY?look(S.vols.torso,r0):0; return Math.max(d0,d1); }
    const b={head:BN.head,thighL:BN.legL,shinL:BN.shinL,thighR:BN.legR,shinR:BN.shinR,uarmL:BN.armL,farmL:BN.foreL,uarmR:BN.armR,farmR:BN.foreR}[name]; return look(S.vols[name],toRest(p,b)); }
  function worst(name,pts,skip){ let w=0,at=null,cnt=0; for(const p of pts){ if(skip&&skip(p)) continue; const d=inside(name,p); if(d>0.01) cnt++; if(d>w){ w=d; at=p; } } return {d:+w.toFixed(3),n:cnt,at:at&&at.map(x=>+x.toFixed(3))}; }
  function worstAny(names,pts,skip){ let best={d:0,n:0,at:null}; for(const n of names){ const r=worst(n,pts,skip); if(r.d>best.d) best={...r,n:Math.max(best.n,r.n)}; else best.n=Math.max(best.n,r.n); } return best; }
  const tmp=new THREE.Vector3();
  function skinPts(list){ const sk=S.sk, out=[]; for(const i of list){ sk.boneTransform(i,tmp); tmp.applyMatrix4(sk.matrixWorld); out.push([tmp.x,tmp.y,tmp.z]); } return out; }
  // 鉈の刃だけ（武器の模型の局所で y < -0.25：柄と口金を除く。ゲーム用の鉈は「握る所が原点・先端 −y」）
  function bladePts(m){ const out=[]; if(!m||!m.visible) return out; m.updateMatrixWorld(true); const inv=new THREE.Matrix4().copy(m.matrixWorld).invert(), w=new THREE.Vector3();
    m.traverse(o=>{ if(!o.isMesh||!o.visible) return; const P=o.geometry.attributes.position; const step=Math.max(1,Math.floor(P.count/1200)); for(let i=0;i<P.count;i+=step){ w.fromBufferAttribute(P,i).applyMatrix4(o.matrixWorld); tmp.copy(w).applyMatrix4(inv); if(tmp.y< -0.25) out.push([w.x,w.y,w.z]); } }); return out; }
  function meshPts(obj){ const out=[]; if(!obj||!obj.visible) return out; obj.updateMatrixWorld(true); obj.traverse(o=>{ if(!o.isMesh||!o.visible) return; const P=o.geometry.attributes.position; const step=Math.max(1,Math.floor(P.count/1200)); for(let i=0;i<P.count;i+=step){ tmp.fromBufferAttribute(P,i).applyMatrix4(o.matrixWorld); out.push([tmp.x,tmp.y,tmp.z]); } }); return out; }
  const wp=o=>{ o.getWorldPosition(tmp); return [tmp.x,tmp.y,tmp.z]; };
  // 鞘の中身の格子（鞘の根の局所で、子の模型の三角形をまとめて作る。鞘は形が変わらないので1回だけ）
  const SV=new Map();
  function sheathVol(root){ if(!root) return null; if(SV.has(root.uuid)) return SV.get(root.uuid); root.updateMatrixWorld(true); const inv=new THREE.Matrix4().copy(root.matrixWorld).invert(), Mo=new THREE.Matrix4(), q=new THREE.Vector3(); const P=[], T=[];
    root.traverse(o=>{ if(!o.isMesh||!o.geometry||!o.geometry.attributes.position) return; Mo.multiplyMatrices(inv,o.matrixWorld); const A=o.geometry.attributes.position, base=P.length/3; for(let i=0;i<A.count;i++){ q.fromBufferAttribute(A,i).applyMatrix4(Mo); P.push(q.x,q.y,q.z); }
      const I=o.geometry.index; if(I){ for(let i=0;i+2<I.count;i+=3) T.push([base+I.getX(i),base+I.getX(i+1),base+I.getX(i+2)]); } else { for(let i=0;i+2<A.count;i+=3) T.push([base+i,base+i+1,base+i+2]); } });
    const vol=T.length?buildVolTris(P,T):null; SV.set(root.uuid,vol); return vol; }
  function worstIn(vol,root,pts){ root.updateMatrixWorld(true); const inv=new THREE.Matrix4().copy(root.matrixWorld).invert(), q=new THREE.Vector3(); let w=0,at=null,cnt=0;
    for(const p of pts){ q.set(p[0],p[1],p[2]).applyMatrix4(inv); const d=look(vol,q); if(d>0.01) cnt++; if(d>w){ w=d; at=p; } } return {d:+w.toFixed(3),n:cnt,at:at&&at.map(x=>+x.toFixed(3))}; }
  const near=(a,b,r)=>(a[0]-b[0])**2+(a[1]-b[1])**2+(a[2]-b[2])**2<r*r;
  window.__meshCheck=()=>{
    if(!S) setup();
    pm.g.updateMatrixWorld(true); if(typeof weaponRig!=='undefined') weaponRig.updateMatrixWorld(true);
    const Q={}; for(const k in S.qv) Q[k]=skinPts(S.qv[k]);
    const shL=wp(pm.armL), shR=wp(pm.armR), hdR=wp(pm.armR.userData.hand), hdL=wp(pm.armL.userData.hand);
    const out={};
    out.loR_torso=worst('torso',Q.loR); out.loL_torso=worst('torso',Q.loL);
    out.upR_torso=worst('torso',Q.upR,p=>near(p,shR,0.12)); out.upL_torso=worst('torso',Q.upL,p=>near(p,shL,0.12));
    out.armR_head=worst('head',Q.upR.concat(Q.loR)); out.armL_head=worst('head',Q.upL.concat(Q.loL));
    out.loR_legs=worstAny(['thighL','thighR','shinL','shinR'],Q.loR);
    const wpn=(typeof weaponMesh!=='undefined'&&weaponMesh)?meshPts(weaponMesh):[]; const inHand=p=>near(p,hdR,0.08)||near(p,hdL,0.08);
    out.weapon_torso=worst('torso',wpn,inHand); out.weapon_head=worst('head',wpn,inHand); out.weapon_legs=worstAny(['thighL','thighR','shinL','shinR'],wpn,inHand);
    const hol=(typeof HOL!=='undefined'&&HOL.hip&&HOL.hip.visible)?(HOL.sheath&&HOL.sheath.visible?HOL.sheath:HOL.hipBox):null; const sh=meshPts(hol);
    // 2026-12-08：腕どうし（コードの L＝体の右、R＝体の左。前腕・手と、反対の腕）。肘どうしが触れる程度の 1 目は拾う
    out.arms_cross=worstAny(['uarmR','farmR'],Q.loL); { const r=worstAny(['uarmL','farmL'],Q.loR); if(r.d>out.arms_cross.d) out.arms_cross=r; }
    // 刃（柄と口金を除いた刃の部分）が、手・前腕・上腕に入る（刃と手の不適切な重なり）。柄が拳を通るのは意図した接触なので数えない
    out.blade_arms=worstAny(['farmL','farmR','uarmL','uarmR'],(typeof weaponMesh!=='undefined'&&weaponMesh)?bladePts(weaponMesh):[]);
    if(sh.length){ out.sheath_legs=worstAny(['thighL','thighR','shinL','shinR'],sh);
      // 鞘と腕・手（鞘の口に手が入る・腕が鞘を突き抜ける）
      out.sheath_arms=worstAny(['farmL','farmR','uarmL','uarmR'],sh);
      // 鞘の離れの目安：鞘のいちばん上の点（吊るす所）から腰の中心へ水平に 1cm ずつ近づけ、胴か腿の中に入るまでの距離
      let top=sh[0]; for(const p of sh) if(p[1]>top[1]) top=p; const c=wp(pm.body); const L=Math.hypot(top[0]-c[0],top[2]-c[2])||1; let gap=0.3;
      for(let s=0;s<=30;s++){ const t=s*0.01, p=[top[0]-(top[0]-c[0])/L*t,top[1],top[2]-(top[2]-c[2])/L*t]; if(inside('torso',p)>0||inside('thighL',p)>0||inside('thighR',p)>0){ gap=t; break; } } out.sheath_gap=+gap.toFixed(3); }
    // 2026-12-11（第96回の準備）：鞘と胴（鞘が背中に入る。取り付けの接触は 1 目以内）と、手に持つ鉈と鞘（刃や柄が鞘の中身に入る）
    if(sh.length){ out.sheath_torso=worst('torso',sh); const sv=sheathVol(hol); if(sv){ out.weapon_sheath=worstIn(sv,hol,wpn); } }
    return out;
  };
  if(C===0.012) window.__mcDiag={inside,toRest,look,meshPts,near,wp,C,BN,S:()=>{ if(!S) setup(); return S; }}; // AR-QA-D 診断用の写しだけ（本物の道具には無い。1.2cm の格子の側だけ出す）
  window.__meshCheckInfo=()=>{ if(!S) setup(); const o={}; for(const [k,vv] of Object.entries(S.vols)) o[k]={tris:vv.tris,grid:[vv.nx,vv.ny,vv.nz]}; o.chestRestY=+S.chestRestY.toFixed(3); for(const k in S.qv) o['q_'+k]=S.qv[k].length; return o; };
})();
