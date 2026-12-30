// CF-1-F：鍛えた鉈の強攻撃（NH0 振り下ろし・NH1 踏み込み斬り・NH2 回転斬り）の姿を、改良版（第87〜92回。AR-7 までの試遊版で出ていた物）へ戻す、独立した部品。本編・AR-7・CF-1 の部品は変えない。
// 原因：改良版は比較試作 ATK_PROTO の中にある。AR-7-F で「主人公の姿を作る間は ATK_PROTO を切る」ようにした時（旧第三段・見切り反撃への混入を止めるため）、強攻撃の改良版まで一緒に切れた。CF-1 はそのまま引き継いだ
// 直し：強攻撃の3つの技を描く間だけ ATK_PROTO を入れる。ほかの技・構え・歩き・走りは、CF-1 と同じく切ったまま。当たり・時計・威力・スタミナ・入力・移動は、もともと ATK_PROTO の外で決まるので変わらない
window.__cf1f=(()=>{ "use strict"; let mode='fix', run=false, was=null, drawn=null, seen=null; const HV=a=>!!a&&!a.chop&&/^NH[012]$/.test(a.id), able=()=>!P.dead&&!P.dodge&&P.stagger<=0;
  // 別の切り替え（始めは切）：走り・歩きから出す第一段の、足の引き継ぎ（KI-20）。AR-7 の版までは、描かれていた足の位置を試作の処理が写し、第一段がそこから始めていた。試作を切ると写しが無くなり、離れた古い足の位置から始めるので、腰が沈む。入にすると、AR-7 と同じ写しだけを渡す（第一段の動きの表は変えない）
  const F0=parN1Feet, feet=()=>pm.legs.map((l,i)=>{ const f=l.userData.shin.children[0]; f.updateWorldMatrix(true,false); const toe=f.localToWorld(new THREE.Vector3(0,-.075,.14)), d=new THREE.Vector3(0,0,1).applyQuaternion(f.getWorldQuaternion(new THREE.Quaternion())); return {toe,yaw:Math.atan2(d.x,d.z)}; });
  parN1Feet=(s,a,...r)=>{ const W=pm.motion47; if(!run||!seen||seen.a!==a||s.strike===a&&s.entryPose||!W||W.feet) return F0(s,a,...r); W.feet=seen.feet; try{ return F0(s,a,...r); }finally{ W.feet=null; } };
  return {set(m,o={}){ if(m!=='fix'&&m!=='cf1') throw new Error('強攻撃は fix か cf1'); mode=m; run=!!o.run; },mode:()=>mode,run:()=>run,last:()=>drawn, // drawn＝直前に描いた強攻撃が、どちらの動きだったか
    // 主人公の姿を作る処理 f を、正しい条件で呼ぶ
    draw(weapon,f){ const a=P.atk, keep=ATK_PROTO.on; if(P.weapon!==weapon){ was=null; return f(); } const on=mode==='fix'&&HV(a), W=pm.motion47;
      // 第一段・第二段から移る時、改良版は「前の技」を見て、姿勢と左手をつなぐ。前の技の間は試作を切っているので、前の技だけを渡す（AR-7 の版と同じ条件にする）
      if(on&&a!==was&&was&&W&&!W.nataMove&&able()) W.nataMove=was;
      seen=run&&a&&a!==was&&a.id==='N1'&&!a.chop&&pm.classic&&able()?{a,feet:feet()}:seen&&seen.a===a?seen:null;
      ATK_PROTO.on=on; try{ return f(); }finally{ ATK_PROTO.on=keep; was=able()?a:null; if(HV(a)) drawn=on?'fix':'cf1'; } }};
})();
