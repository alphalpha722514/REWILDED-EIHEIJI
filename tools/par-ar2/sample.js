// AR-2：Node と Chromium で同じこのコードを流し、いま骨に入っている姿勢の検査の対象と結果を取り出す。
// 前に、正式な mesh-check.js（window.__meshCheck）と診断の写し（tools/par-arqa-r/diag-line.txt の1行を足した物、window.__mcDiag）を読んでおく。合否は正式な道具の値だけで決める。
window.__ar2=(()=>{
  const D=window.__mcDiag, S=D.S(), C=D.C, V3=THREE.Vector3;
  if(C!==0.012) throw Error('1.2cm の格子ではない');
  const bones=pm.skin.skeleton.bones, inverses=pm.skin.skeleton.boneInverses, bind=pm.skin.bindMatrix, sheath=HOL.sheath, sv=D.sheathVol(sheath);
  const FRAME={body:0,chest:1,head:2,thighL:9,shinL:10,thighR:12,shinR:13,uarmL:3,farmL:4,uarmR:6,farmR:7};
  const LEGS=['thighL','thighR','shinL','shinR'], ARMS=['farmL','farmR','uarmL','uarmR'];
  // どの点を、どの部位の動きから見るか（正式な検査の組と同じ）
  const PAIRS={upL:['body','chest','head'],upR:['body','chest','head'],loL:['body','chest','head','uarmR','farmR'],loR:['body','chest','head','uarmL','farmL',...LEGS],
    weapon:['body','chest','head',...LEGS,...ARMS,'sheath'],sheath:['body','chest',...LEGS,...ARMS]};
  // 2つの 32bit を混ぜるハッシュ（Float64 のビットのまま）
  const hash=list=>{ let a=0xdeadbeef,b=0x41c6ce57; for(const f of list){ const u=new Uint32Array(f.buffer,f.byteOffset,f.byteLength/4); for(let i=0;i<u.length;i++){ a=Math.imul(a^u[i],2654435761); b=Math.imul(b^u[i],1597334677); a^=b>>>15; } } a=Math.imul(a^(a>>>16),2246822507)^Math.imul(b^(b>>>13),3266489909); b=Math.imul(b^(b>>>16),2246822507)^Math.imul(a^(a>>>13),3266489909); return (b>>>0).toString(16).padStart(8,'0')+(a>>>0).toString(16).padStart(8,'0'); };
  const flat=list=>{ const f=new Float64Array(list.length*3); list.forEach((p,i)=>{ f[i*3]=p[0]; f[i*3+1]=p[1]; f[i*3+2]=p[2]; }); return f; };
  // 1.2cm を超えたと数えられる目（2目以上）までの距離。近い所だけを正確に測り、遠い所は far を返す
  const FAR=.036, bad=new Map();
  function badCells(vol){ let r=bad.get(vol); if(r) return r; const near=new Uint8Array(vol.dist.length), {nx,ny,nz}=vol, R=3;
    for(let x=0;x<nx;x++) for(let y=0;y<ny;y++) for(let z=0;z<nz;z++) if(vol.dist[(x*ny+y)*nz+z]>=2) for(let a=Math.max(0,x-R);a<=Math.min(nx-1,x+R);a++) for(let b=Math.max(0,y-R);b<=Math.min(ny-1,y+R);b++) for(let c=Math.max(0,z-R);c<=Math.min(nz-1,z+R);c++) near[(a*ny+b)*nz+c]=1;
    bad.set(vol,near); return near; }
  function toBad(vol,x,y,z){ const near=badCells(vol), q=[(x-vol.mn[0])/C,(y-vol.mn[1])/C,(z-vol.mn[2])/C], i=q.map(Math.round), {nx,ny,nz}=vol;
    if(i[0]<0||i[1]<0||i[2]<0||i[0]>=nx||i[1]>=ny||i[2]>=nz||!near[(i[0]*ny+i[1])*nz+i[2]]) return FAR;
    let best=FAR/C; best*=best; for(let a=Math.max(0,i[0]-3);a<=Math.min(nx-1,i[0]+3);a++) for(let b=Math.max(0,i[1]-3);b<=Math.min(ny-1,i[1]+3);b++) for(let c=Math.max(0,i[2]-3);c<=Math.min(nz-1,i[2]+3);c++) if(vol.dist[(a*ny+b)*nz+c]>=2){
      const u=Math.max(0,Math.abs(q[0]-a)-.5), v=Math.max(0,Math.abs(q[1]-b)-.5), w=Math.max(0,Math.abs(q[2]-c)-.5), d=u*u+v*v+w*w; if(d<best) best=d; } return Math.sqrt(best)*C; }
  const M=new THREE.Matrix4();
  function state(){
    pm.g.updateMatrixWorld(true); weaponRig.updateMatrixWorld(true); weaponMesh.updateMatrixWorld(true); sheath.updateMatrixWorld(true);
    const frames={}; for(const [k,b] of Object.entries(FRAME)) frames[k]=new THREE.Matrix4().multiplyMatrices(bones[b].matrixWorld,inverses[b]).multiply(bind).invert().elements.slice();
    frames.sheath=new THREE.Matrix4().copy(sheath.matrixWorld).invert().elements.slice();
    const objs=[]; weaponMesh.traverse(o=>{ if(o.isMesh&&o.visible) objs.push(o); });
    const parts=objs.map(o=>D.meshPts(Object.assign(Object.create(o),{traverse:f=>f(o),updateMatrixWorld(){}})));
    const pts={weapon:flat(parts.flat()),sheath:flat(D.meshPts(sheath))}; for(const k of ['upL','loL','upR','loR']) pts[k]=flat(D.skinPts(S.qv[k]));
    const wp=o=>D.wp(o), hdR=wp(pm.armR.userData.hand), hdL=wp(pm.armL.userData.hand), shL=wp(pm.armL), shR=wp(pm.armR), mask=(p,f)=>{ const u=new Uint8Array(p.length/3); for(let i=0;i<p.length;i+=3) u[i/3]=f([p[i],p[i+1],p[i+2]])?1:0; return u; };
    const inv=new THREE.Matrix4().copy(weaponMesh.matrixWorld).invert().elements;
    const skip={weapon:mask(pts.weapon,p=>D.near(p,hdR,.08)||D.near(p,hdL,.08)),upL:mask(pts.upL,p=>D.near(p,shL,.12)),upR:mask(pts.upR,p=>D.near(p,shR,.12))}, blade=mask(pts.weapon,p=>at(inv,p,0)[1]< -.25);
    return {frames,pts,objs,parts,skip,blade};
  }
  const at=(m,p,i)=>{ const x=p[i],y=p[i+1],z=p[i+2]; return [m[0]*x+m[4]*y+m[8]*z+m[12],m[1]*x+m[5]*y+m[9]*z+m[13],m[2]*x+m[6]*y+m[10]*z+m[14]]; };
  // 2つの時刻の間に、検査の点が相手の部位から見て動く距離の最大（休みの姿勢の座標。世界の 1/0.9 倍）
  function step(a,b){ let best=0, who=''; for(const [q,list] of Object.entries(PAIRS)){ const p=a.pts[q], r=b.pts[q]; for(const f of list){ const m=a.frames[f], n=b.frames[f];
      for(let i=0;i<p.length;i+=3){ const x=m[0]*p[i]+m[4]*p[i+1]+m[8]*p[i+2]+m[12]-n[0]*r[i]-n[4]*r[i+1]-n[8]*r[i+2]-n[12], y=m[1]*p[i]+m[5]*p[i+1]+m[9]*p[i+2]+m[13]-n[1]*r[i]-n[5]*r[i+1]-n[9]*r[i+2]-n[13], z=m[2]*p[i]+m[6]*p[i+1]+m[10]*p[i+2]+m[14]-n[2]*r[i]-n[6]*r[i+1]-n[10]*r[i+2]-n[14], d=x*x+y*y+z*z; if(d>best){ best=d; who=q+'/'+f; } } } } return {m:Math.sqrt(best),who}; }
  // 区間の検査。各点が相手の部位から見て動く距離 d と、両端での「1.2cm を超える目」までの近さ ca・cb から、余裕 ca+cb−1.2d を出す。
  // 道のりが弦の 1.2倍以内なら、余裕が正の点は、区間の途中で 1.2cm を超える目に届かない（幾何の目安。連続の衝突検査の証明ではない）。
  const boxes=new Map();
  function box(vol,lo,hi){ const key=vol.uuid2||(vol.uuid2=Math.random()), k=key+':'+lo+':'+hi; let b=boxes.get(k); if(b) return b; const {nx,ny,nz}=vol; b=[1/0,1/0,1/0,-1/0,-1/0,-1/0];
    for(let x=0;x<nx;x++) for(let y=0;y<ny;y++){ const c=vol.mn[1]+y*C; if(c+C/2<lo||c-C/2>hi) continue; for(let z=0;z<nz;z++) if(vol.dist[(x*ny+y)*nz+z]>=2){ const q=[vol.mn[0]+x*C,c,vol.mn[2]+z*C]; for(let i=0;i<3;i++){ b[i]=Math.min(b[i],q[i]-C/2); b[i+3]=Math.max(b[i+3],q[i]+C/2); } } }
    boxes.set(k,b); return b; }
  function near(vol,lo,hi,x,y,z){ const b=box(vol,lo,hi), u=Math.max(0,b[0]-x,x-b[3]), v=Math.max(0,b[1]-y,y-b[4]), w=Math.max(0,b[2]-z,z-b[5]), d=Math.sqrt(u*u+v*v+w*w); if(d>=FAR) return d; return Math.max(d,toBad(vol,x,y,z)); }
  const VOL={body:'torso',chest:'torso'};
  function span(a,b){ const Y=S.chestRestY; let step=0,who='',safe=1/0,risk='';
    for(const [q,list] of Object.entries(PAIRS)){ const p=a.pts[q], r=b.pts[q], sa=a.skip[q], sb=b.skip[q]; for(const f of list){ const m=a.frames[f], n=b.frames[f], vol=f==='sheath'?sv:S.vols[VOL[f]||f], lo=f==='chest'?Y:-1/0, hi=f==='body'?Y:1/0, arm=q==='weapon'&&ARMS.includes(f), torso=f==='body'||f==='chest'||f==='head'||LEGS.includes(f);
      for(let i=0,j=0;i<p.length;i+=3,j++){ const ax=m[0]*p[i]+m[4]*p[i+1]+m[8]*p[i+2]+m[12], ay=m[1]*p[i]+m[5]*p[i+1]+m[9]*p[i+2]+m[13], az=m[2]*p[i]+m[6]*p[i+1]+m[10]*p[i+2]+m[14], bx=n[0]*r[i]+n[4]*r[i+1]+n[8]*r[i+2]+n[12], by=n[1]*r[i]+n[5]*r[i+1]+n[9]*r[i+2]+n[13], bz=n[2]*r[i]+n[6]*r[i+1]+n[10]*r[i+2]+n[14];
        // 正式な検査で数えない点は飛ばす（握り・肩の付け根・刃ではない所と腕）。両端とも除外の時だけ
        if(sa&&sb){ if(q==='weapon'){ if(arm?!a.blade[j]:(torso&&sa[j]&&sb[j])) continue; } else if(torso&&f!=='head'&&sa[j]&&sb[j]) continue; }
        const d=Math.sqrt((ax-bx)**2+(ay-by)**2+(az-bz)**2); if(d>step){ step=d; who=q+'/'+f; }
        const lim=(safe+1.2*d); let ca=near(vol,lo,hi,ax,ay,az); if(ca>=lim) continue; const cb=near(vol,lo,hi,bx,by,bz), room=ca+cb-1.2*d; if(room<safe){ safe=room; risk=q+'/'+f; } } } }
    return {step,who,safe,risk}; }
  // 本体・輪郭線の内訳（正式な道具と同じ拾い方・除外）と、1.2cm を超える目までの近さ
  function detail(s,official){ const wp=o=>D.wp(o), hdR=wp(pm.armR.userData.hand), hdL=wp(pm.armL.userData.hand), shL=wp(pm.armL), shR=wp(pm.armR), inHand=p=>D.near(p,hdR,.08)||D.near(p,hdL,.08);
    const inv=new THREE.Matrix4().copy(weaponMesh.matrixWorld).invert().elements, isBlade=p=>at(inv,p,0)[1]< -.25;
    const weapon=s.objs.map((o,k)=>{ const p=s.parts[k], b=p.filter(isBlade), sum=(names,list,skip)=>{ const r=names.map(v=>D.worst(v,list,skip)); return {d:Math.max(...r.map(x=>x.d)),n:Math.max(...r.map(x=>x.n))}; };
      if(official&&['weapon_torso','weapon_head','weapon_legs','blade_arms','weapon_sheath'].every(k=>official[k].d===0)){ const z=()=>({d:0,n:0}); return {isOutline:!!o.userData.isOutline,weapon_torso:z(),weapon_head:z(),weapon_legs:z(),blade_arms:z(),weapon_sheath:z()}; } // 正式な値が全部 0 なら内訳も 0
      const w=D.worstIn(sv,sheath,p); return {isOutline:!!o.userData.isOutline,weapon_torso:sum(['torso'],p,inHand),weapon_head:sum(['head'],p,inHand),weapon_legs:sum(LEGS,p,inHand),blade_arms:sum(ARMS,b),weapon_sheath:{d:w.d,n:w.n}}; });
    // 近さ：正式な検査で数える点だけを見る
    let clear=FAR, tight=''; const see=(name,vol,m,p,skip,y)=>{ for(let i=0;i<p.length;i+=3){ const r=at(m,p,i); if(y&&!y(r[1])) continue; const d=toBad(vol,r[0],r[1],r[2]); if(d<clear&&!(skip&&skip([p[i],p[i+1],p[i+2]]))){ clear=d; tight=name; } } };
    const F=s.frames, P=s.pts, Y=S.chestRestY, W=S.vols, torso=(n,p,skip)=>{ see(n+'/torso',W.torso,F.chest,p,skip,y=>y>=Y); see(n+'/torso',W.torso,F.body,p,skip,y=>y<Y); }, many=(n,names,p,skip)=>names.forEach(v=>see(n+'/'+v,W[v],F[v],p,skip));
    torso('loR',P.loR); torso('loL',P.loL); torso('upR',P.upR,p=>D.near(p,shR,.12)); torso('upL',P.upL,p=>D.near(p,shL,.12)); for(const k of ['upR','loR','upL','loL']) many(k,['head'],P[k]); many('loR',LEGS,P.loR); many('loL',['uarmR','farmR'],P.loL); many('loR',['uarmL','farmL'],P.loR);
    torso('weapon',P.weapon,inHand); many('weapon',['head',...LEGS],P.weapon,inHand); many('blade',ARMS,flat(s.parts.flat().filter(isBlade))); many('sheath',LEGS,P.sheath); many('sheath',ARMS,P.sheath); torso('sheath',P.sheath); see('weapon/sheath',sv,F.sheath,P.weapon);
    return {weapon,clear,tight,outlines:s.objs.filter(o=>o.userData.isOutline).length,visible:s.objs.length,chestRestY:Y,hash:hash([P.weapon,P.sheath,P.upL,P.loL,P.upR,P.loR,...Object.values(F).map(m=>Float64Array.from(m))])}; }
  const fixed=()=>({C,chestRestY:S.chestRestY,torso:{mn:S.vols.torso.mn,dims:[S.vols.torso.nx,S.vols.torso.ny,S.vols.torso.nz]},grids:Object.fromEntries([...Object.entries(S.vols),['sheath',sv]].map(([k,v])=>{ const u=new Uint8Array(Math.ceil(v.dist.length/4)*4); u.set(v.dist); return [k,hash([u,Float64Array.from(v.mn)])]; })),
    shapes:(()=>{ const r={}; weaponMesh.traverse(o=>{ if(!o.isMesh||!o.visible) return; const p=o.geometry.attributes.position, f=new Float64Array(p.count*3); for(let i=0;i<p.count;i++){ f[i*3]=p.getX(i); f[i*3+1]=p.getY(i); f[i*3+2]=p.getZ(i); } r[o.userData.isOutline?'outline':'body']=hash([f]); }); const g=pm.skin.geometry; r.skin=hash(['position','skinIndex','skinWeight'].map(k=>Float64Array.from(g.attributes[k].array))); return r; })()});
  // 1.2cm を超えた部位だけ、超えた検査点の番号と深さを出す（引き継ぎ・新規・悪化・再発を、部位名ではなく点で追うため）
  function deep(s,official){ const wp=o=>D.wp(o), hdR=wp(pm.armR.userData.hand), hdL=wp(pm.armL.userData.hand), shL=wp(pm.armL), shR=wp(pm.armR), inHand=p=>D.near(p,hdR,.08)||D.near(p,hdL,.08), P=s.pts, out={};
    const list=(q,vols,skip,only)=>{ const r=[]; for(let i=0,j=0;i<P[q].length;i+=3,j++){ const p=[P[q][i],P[q][i+1],P[q][i+2]]; if(skip&&skip(p)||only&&!only(j)) continue; for(const v of vols){ const d=D.inside(v,p); if(d>.012+1e-9){ const f=v==='torso'?(at(s.frames.chest,p,0)[1]>=S.chestRestY?'chest':'body'):v; r.push([q+':'+j+'/'+v,+d.toFixed(3),...at(s.frames[f],p,0).map(x=>+x.toFixed(4))]); } } } return r; };
    const near=(c,r)=>p=>D.near(p,c,r), RULE={loR_torso:()=>list('loR',['torso']),loL_torso:()=>list('loL',['torso']),upR_torso:()=>list('upR',['torso'],near(shR,.12)),upL_torso:()=>list('upL',['torso'],near(shL,.12)),armR_head:()=>[...list('upR',['head']),...list('loR',['head'])],armL_head:()=>[...list('upL',['head']),...list('loL',['head'])],
      loR_legs:()=>list('loR',LEGS),weapon_torso:()=>list('weapon',['torso'],inHand),weapon_head:()=>list('weapon',['head'],inHand),weapon_legs:()=>list('weapon',LEGS,inHand),arms_cross:()=>[...list('loL',['uarmR','farmR']),...list('loR',['uarmL','farmL'])],blade_arms:()=>list('weapon',ARMS,null,j=>s.blade[j]),
      sheath_legs:()=>list('sheath',LEGS),sheath_arms:()=>list('sheath',ARMS),sheath_torso:()=>list('sheath',['torso']),weapon_sheath:()=>{ const r=[]; for(let i=0,j=0;i<P.weapon.length;i+=3,j++){ const q=at(s.frames.sheath,P.weapon,i), d=D.look(sv,new V3(...q)); if(d>.012+1e-9) r.push(['weapon:'+j+'/sheath',+d.toFixed(3),...q.map(x=>+x.toFixed(4))]); } return r; }};
    for(const [k,f] of Object.entries(RULE)) if(official[k].d>.012){ const r=f(), top=Math.max(...r.map(x=>x[1])); if(Math.abs(top-official[k].d)>1e-9) throw Error('超えた点の深さが正式な値と違う '+k); out[k]=r; } return out; }
  return {state,step,span,detail,fixed,deep};
})();
