// AR-6（AR-4 の写し）：設計のための見え方の目安（合否には使わない。合否は vis.js の画素の数）。戦闘カメラ（右後方25°。落ち着いた時の実測：水平5.8〜6.9m・高さは水平の0.54倍）から鉈の点へ引いた線が、頭・胴・腕の玉にどれだけ重なるか。
const CAM={yaw:.3967,d:6.2,h:3.34};
function hidden(T,bones,mesh,h){ const cam=new T.Vector3(h[0]-Math.sin(CAM.yaw)*CAM.d,h[1]+CAM.h,h[2]-Math.cos(CAM.yaw)*CAM.d), at=(b,x,y,z)=>bones[b].localToWorld(new T.Vector3(x,y,z)), wp=b=>bones[b].getWorldPosition(new T.Vector3());
  const hd=at(2,0,.17,0), ch=wp(1), sl=wp(6), sr=wp(3), el=wp(7), hl=wp(8), er=wp(4), pel=wp(0), neck=wp(2), O=[[hd,.255],[neck.clone().lerp(ch,.35),.19],[ch,.21],[ch.clone().lerp(pel,.5),.2],[sl,.12],[sl.clone().lerp(el,.6),.09],[el.clone().lerp(hl,.5),.08],[sr,.12],[sr.clone().lerp(er,.6),.09]];
  return [-.2,-.42,-.58,-.75,-.92].map((y,i)=>{ const p=mesh.localToWorld(new T.Vector3(0,y,0)), d=p.clone().sub(cam), L=d.length(); d.divideScalar(L); let out=0; for(const [c,r] of O){ const v=c.clone().sub(cam), along=v.dot(d); if(along>L-.03) continue; const q=Math.sqrt(Math.max(0,v.lengthSq()-along*along)); out=Math.max(out,Math.max(0,r+.04-q)/(r+.04)); } return out*(i?1:.6); }); }
module.exports={hidden,CAM};
