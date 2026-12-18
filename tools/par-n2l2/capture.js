// 第113回の静止画専用。本体の攻撃を進め、撮影時だけ左腕の表示骨を差し替える。
window.__n2l2 = (() => {
  const rad = Math.PI / 180;
  const pt = o => o.getWorldPosition(new THREE.Vector3());
  const qWorld = o => o.getWorldQuaternion(new THREE.Quaternion());
  const round = (x, digits = 6) => Number(x.toFixed(digits));
  const array = v => v.toArray().map(n => round(n));
  const check = (ok, message) => { if (!ok) throw new Error(message); };
  let foe, origin, fps, frames;
  const freeNames = ['armR', 'foreR', 'handR'];
  // studio97.py と同じ方位。開始位置から前へ 0.45 m を中心とする。
  const viewAxes = {front: [0, 1], side: [1, 0], back: [0, -1]};
  const updateReviewCamera = updateCamera;

  function placeFoe() {
    foe.x = P.x + Math.sin(origin.facing) * 1.9;
    foe.z = P.z + Math.cos(origin.facing) * 1.9;
  }

  function step() {
    f11Sim(1 / fps);
    updateReviewCamera(1 / fps);
    frames++;
    placeFoe();
  }

  async function start(design) {
    check(THREE.REVISION === '128', 'three.js r128 が必要です');
    check(!P2_SET[15], '予約 v15 と既存候補が衝突しています');
    fps = design.fps;
    frames = 0;
    F11.hold = true;
    // RAF によるカメラの補間と揺れの進行を止め、既存カメラを step で呼ぶ。
    updateCamera = dt => { if (!F11.hold) updateReviewCamera(dt); };
    startNew();
    dlgQueue.length = 0;
    dlgOnEnd = null;
    nextDialog();
    const t = P3F_SITE.tower;
    origin = {x: t.x + 2, z: t.z - 24, facing: Math.PI / 2};
    check(await regionTravel('kamishihi', origin, {force: true}), '上志比を読み込めません');
    check(S.mode === 'playing', '試験用の開始状態を作れません');
    prog.arms.nata2 = WEAPONS.nata2.maxDur;
    equipArm('nata2');
    await Promise.all([wglbFile('normalNata'), wglbFile('sheath')]);
    check(weaponMesh?.userData.wglb === 'nata2' && HOL.sheath?.visible &&
      HOL.sheath.userData.wglb === 'sheath', '鍛えた鉈または鞘の GLB が未表示です');
    check(pm.classic && pm.skin && PAR.on && PAR_BODYE.on, 'PA-R の初期服を用意できません');
    Object.assign(PAR_N2, design.baseline);
    ATK_PROTO.move = false;
    CAM_CMP.yawOff = 25;
    S.slowmo = S.hitstop = S.shake = 0;

    for (const e of enemies.slice()) {
      if (!e.removed && Math.hypot(e.x - P.x, e.z - P.z) < 25) removeEnemy(e);
    }
    foe = spawnEnemy('monkey', P.x + Math.sin(origin.facing) * 1.9,
      P.z + Math.cos(origin.facing) * 1.9, 'duel', {aggro: true});
    foe.rot = P.facing + Math.PI;
    foe.hp = foe.maxHp = 9999;
    setState(foe, 'stun');
    foe.stunT = 99;
    setCam(origin.facing);
    for (let i = 0; i < fps; i++) step();
    origin = {x: P.x, z: P.z, facing: P.facing};
    P.st = 100;
    P.lastMv = P.buffer = null;
    P.lastMvEnd = -9;
    // 初段を入力。6 コマ後に追加入力を予約し、つなぎ B と命中停止は本体で処理する。
    frames = 0;
    tryAttack('light', P.facing);
    check(P.atk?.id === 'N1', '第一段の入力が通りません');
    for (let i = 0; i < 6; i++) step();
    tryAttack('light', P.facing);
    check(P.buffer?.k === 'light', '第二段の予約が通りません');
  }

  function n2() {
    const b = pm.par93?.b97;
    return b?.a.id === 'N2' ? b : null;
  }

  function advance(tick) {
    const t = tick / fps;
    while ((!n2() || n2().t < t - 1e-8) && frames < 120) step();
    const b = n2();
    check(b && Math.abs(b.t - t) < 1e-8, `第二段 ${t} 秒の姿勢が取得できません`);
    check(b.n2 === P2_SET[12], 'D の姿勢が使われていません');
    if (tick === 10) check(S.hitstop > 0 && b.a.landed, 'P2 が命中停止の開始コマに一致しません');
    return {seconds: round(b.t), tick, simFrame: frames, tail: Boolean(b.tail),
      attackId: P.atk?.id ?? null, attackSeconds: P.atk ? round(P.atk.t) : null,
      attackSpeed: b.a.sp, priorAttackId: b.prevId ?? null,
      priorPoseSeconds: b.prevT == null ? null : round(b.prevT),
      hitstop: round(Math.max(0, S.hitstop))};
  }

  function cameraFor(view) {
    const c = camera.clone();
    if (view !== 'game') {
      const [ox, oz] = viewAxes[view], f = origin.facing;
      const fw = new THREE.Vector3(Math.sin(f), 0, Math.cos(f));
      const rt = new THREE.Vector3(-fw.z, 0, fw.x);
      const center = new THREE.Vector3(origin.x, groundH(origin.x, origin.z), origin.z)
        .addScaledVector(fw, .45);
      c.position.copy(center).addScaledVector(rt, 3.9 * ox).addScaledVector(fw, 3.9 * oz);
      c.position.y += 1.12;
      c.lookAt(center.add(new THREE.Vector3(0, .89, 0)));
      c.fov = 40;
      c.updateProjectionMatrix();
    }
    c.updateMatrixWorld(true);
    return c;
  }

  function cameraInfo(c) {
    return {position: array(c.position), quaternion: array(c.quaternion), fovDeg: c.fov};
  }

  // 関節点から、表示中の装備の三角形への最近接距離。PA-05 の貫通深度は別に測る。
  function distancesToMesh(points, root) {
    const distances = points.map(() => Infinity);
    const triangle = new THREE.Triangle(), closest = new THREE.Vector3();
    root.traverse(o => {
      if (!o.isMesh || !o.geometry?.attributes.position || o.userData.isOutline) return;
      for (let a = o; a !== root; a = a.parent) if (!a.visible) return;
      const g = o.geometry, p = g.attributes.position, index = g.index;
      const end = Math.min(index?.count ?? p.count, g.drawRange.start + g.drawRange.count);
      const read = (v, i) => v.fromBufferAttribute(p, index ? index.getX(i) : i).applyMatrix4(o.matrixWorld);
      for (let i = g.drawRange.start; i + 2 < end; i += 3) {
        read(triangle.a, i);
        read(triangle.b, i + 1);
        read(triangle.c, i + 2);
        points.forEach((point, j) => {
          triangle.closestPointToPoint(point, closest);
          distances[j] = Math.min(distances[j], closest.distanceToSquared(point));
        });
      }
    });
    check(distances.every(Number.isFinite), '装備の面が見つかりません');
    return distances.map(d => round(Math.sqrt(d)));
  }

  function measure(bones, cameras) {
    scene.updateMatrixWorld(true);
    const points = bones.map(pt);
    const basis = qWorld(pm.chest).invert(), chest = pt(pm.chest);
    const chestPoints = points.map(p => p.clone().sub(chest).applyQuaternion(basis));
    const upper = points[1].clone().sub(points[0]), lower = points[2].clone().sub(points[1]);
    const jointDistances = object => points.map(p => round(p.distanceTo(pt(object))));
    const shoes = pm.legs.map(leg => pt(leg.userData.shin.children.find(child => child.isBone)));
    const boundsPoints = [...points, ...shoes, pt(pm.head), pt(pm.armL.userData.hand), ...weaponWorld()];
    const views = Object.fromEntries(Object.entries(cameras).map(([name, c]) => {
      const project = p => {
        const v = p.clone().project(c);
        return new THREE.Vector2((v.x + 1) * innerWidth / 2, (1 - v.y) * innerHeight / 2);
      };
      const pixels = points.map(project);
      const u = pixels[1].clone().sub(pixels[0]), v = pixels[2].clone().sub(pixels[1]);
      const angle = Math.acos(THREE.MathUtils.clamp(u.dot(v) / (u.length() * v.length()), -1, 1)) / rad;
      const bounds = new THREE.Box2().setFromPoints(boundsPoints.map(project));
      return [name, {jointsPx: pixels.map(array), upperPx: round(u.length()), forePx: round(v.length()),
        bendDeg: Number.isFinite(angle) ? round(angle) : null, boundsPx: [...array(bounds.min), ...array(bounds.max)]}];
    }));
    return {
      local: Object.fromEntries(bones.map(b => [b.name, {
        xyzDeg: new THREE.Euler().setFromQuaternion(b.quaternion, 'XYZ').toArray().slice(0, 3).map(x => round(x / rad)),
        quaternion: array(b.quaternion),
      }])),
      jointsWorldM: points.map(array), jointsChestM: chestPoints.map(array),
      chestWorldQuat: array(qWorld(pm.chest)), bonesLengthM: [round(upper.length()), round(lower.length())],
      bendDeg: round(upper.angleTo(lower) / rad),
      elbowPlaneNormalChest: array(upper.clone().cross(lower).normalize().applyQuaternion(basis)),
      distanceM: {weaponSurface: distancesToMesh(points, weaponMesh), rightWrist: jointDistances(pm.armL.userData.hand),
        headJoint: jointDistances(pm.head), sheathSurface: distancesToMesh(points, HOL.sheath)},
      views, mesh: window.__meshCheck()
    };
  }

  function otherMatrices() {
    const other = pm.par93.bones.filter(({bone}) => !freeNames.includes(bone.name)).map(({bone}) => bone);
    return JSON.stringify([...other, pm.g, pm.root, weaponMesh, HOL.sheath].map(o => o.matrixWorld.elements));
  }

  function png(view, c) {
    const hide = [SLF.mesh, SLF.xray, SLF.gh?.mesh, SLF.gh?.xray, SLF.acc?.g, SLASH.mesh,
      foe.ind, foe.stars, ...parts.map(p => p.m)];
    if (view !== 'game') hide.push(foe.m.g);
    const states = new Map(hide.filter(Boolean).map(o => [o, o.visible]));
    try {
      for (const o of states.keys()) o.visible = false;
      renderer.render(scene, c);
      // WebGL の描画バッファが保持されている render と同じ呼び出し内で取得する。
      return renderer.domElement.toDataURL('image/png').split(',')[1];
    } finally {
      for (const [o, visible] of states) o.visible = visible;
    }
  }

  function capture(pose, labels) {
    const clock = advance(pose.tick);
    const s = pm.par93;
    const bones = freeNames.map(name => s.bones.find(({bone}) => bone.name === name).bone);
    const cameras = Object.fromEntries(['game', ...Object.keys(viewAxes)].map(view => [view, cameraFor(view)]));
    scene.updateMatrixWorld(true);
    const other = otherMatrices(), saved = bones.map(b => b.rotation.clone());
    const samples = {};
    try {
      for (const [i, label] of labels.entries()) {
        if (i === 1 && pose.xyzDeg) for (const b of bones) {
          b.rotation.set(...pose.xyzDeg[b.name].map(x => x * rad), 'XYZ');
        }
        const measurement = measure(bones, cameras);
        check(otherMatrices() === other, '左腕から独立した部位の行列が変わりました');
        const images = Object.fromEntries(Object.entries(cameras).map(([view, c]) => [view, png(view, c)]));
        samples[label] = {measurement, images};
      }
    } finally {
      bones.forEach((b, i) => b.rotation.copy(saved[i]));
      scene.updateMatrixWorld(true);
    }
    return {clock, cameras: Object.fromEntries(Object.entries(cameras).map(([v, c]) => [v, cameraInfo(c)])), samples};
  }

  return {start, capture};
})();
