// 第118回の測定を数える。既存の治具にはメモリー上で計数とメッシュ無し観測だけを差し込む。
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const { root, file, environment, gz } = require('./lib.cjs');
const { degreesYXZ } = require('../par-ar1/domain.json');

const folder = 'docs/par/ar2/';
const stem = folder + 'codex118-';
const read = name => JSON.parse(fs.readFileSync(path.join(root, name)));
const write = (name, value) => fs.writeFileSync(path.join(root, name), JSON.stringify(value, null, 2) + '\n');
const manifest = read(folder + 'manifest-c.json');
const plan = read(stem + 'plan.json');

function editLog(edit) {
  const name = path.join(root, stem + 'log.json'), lock = name + '.lock';
  let fd;
  for (let i = 0; fd === undefined; i++) {
    try {
      fd = fs.openSync(lock, 'wx');
    } catch (error) {
      if (error.code !== 'EEXIST' || i >= 100) throw error;
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 10);
    }
  }
  try {
    const log = fs.existsSync(name) ? read(stem + 'log.json') :
      {startUTC:plan.startUTC, totalPoints:0, kinematicSamples:0, commands:[]};
    const result = edit(log);
    log.totalPoints = log.commands.reduce((s, a) => s + a.meshPoints, 0);
    log.kinematicSamples = log.commands.reduce((s, a) => s + a.kinematicSamples, 0);
    const next = name + '.pending';
    fs.writeFileSync(next, JSON.stringify(log,null,2)+'\n');
    fs.renameSync(next,name);
    return result;
  } finally {
    fs.closeSync(fd);
    fs.unlinkSync(lock);
  }
}

function projectWithoutMesh(env, callback) {
  env.evaluate('window.__codex118Kinematics = true');
  try {
    return callback();
  } finally {
    env.evaluate('window.__codex118Kinematics = false');
  }
}

function countedEnvironment(data, count) {
  const originalRead = fs.readFileSync, originalVm = vm.runInContext;
  function replace(source, before, after) {
    assert.equal(source.split(before).length, 2, before);
    return source.replace(before, () => after);
  }
  fs.readFileSync = (name, ...args) => {
    const source = originalRead(name, ...args);
    if (name === path.join(root, 'tools/par-ar1/probe.js')) {
      return replace(source, 'const mesh=coarse()',
        'const mesh=window.__codex118Kinematics ? {} : coarse()')
        .replace('Math.max(...Object.values(depths)', 'Math.max(0,...Object.values(depths)');
    }
    return source;
  };
  vm.runInContext = (source, context, ...args) => {
    context.__codex118Count = count;
    const anchor = 'window.__meshCheck=()=>{';
    const counted = source.replaceAll(anchor, anchor + ' window.__codex118Count();');
    return originalVm(counted, context, ...args);
  };
  try {
    return environment(data);
  } finally {
    fs.readFileSync = originalRead;
    vm.runInContext = originalVm;
  }
}

function poses() {
  return Object.fromEntries(gz('docs/par/ar1/map.json.gz').states.map(x => [x.id, x.p]));
}

function angleFloor(env, a, b) {
  const { c } = env;
  return Object.fromEntries(env.names.map(name => {
    const i = c.names.indexOf(name);
    return [name, c.angle(a.bones[i].q, b.bones[i].q) / manifest.criteria.jointDegPerSec[name]];
  }));
}

function candidates(env, states) {
  const output = {};
  for (const [label, policy] of Object.entries(plan.policies)) {
    for (const option of plan.eachPolicy) {
      const a = states.p2194, b = states.p0000;
      const mixed = Array.isArray(option.via);
      const mid = mixed ? env.c.interpolate(states[option.via[0]], states[option.via[1]], option.via[2]) : states[option.via];
      const floors = [angleFloor(env, a, mid), angleFloor(env, mid, b)];
      const [first, second] = floors.map(values => Math.max(...Object.values(values)));
      const feet = policy.swingOrder.map((foot, i) => {
        const j = foot === '体の右' ? 0 : 1;
        const [from, to] = policy.swingFractions[i];
        const [start, end] = [a, b].map(p => {
          env.api.apply(p);
          return env.c.targets({ feet: env.api.feetInfo() })[j];
        });
        return [j, { lift: 0.055, plants: [{ from: 0, to: from, ...start }, { from: to, to: 1, ...end }] }];
      }).sort(([x], [y]) => x - y).map(([, foot]) => foot);
      output[label + '-' + option.id] = {
        duration: 1, startSpeed: option.startSpeed ?? false, endSpeed: option.endSpeed ?? false,
        keys: [
          { t: 0, ref: 'map:p2194' },
          { t: first / (first + second), ...(mixed ? { ref: 'pose', pose: mid } : { ref: 'map:' + option.via }), slow: option.slow },
          { t: 1, ref: 'map:p0000', slow: option.endSlow ?? 1 }
        ],
        feet
      };
    }
  }
  return output;
}

function scaleTime(c, duration) {
  const ratio = duration/c.duration;
  return {
    ...c, duration,
    keys: c.keys.map(k => ({ ...k, t: k.t===c.duration ? duration : k.t*ratio })),
    feet: c.feet.map(f => ({ ...f, plants: f.plants.map(p => ({ ...p, from:p.from*ratio, to:p.to===c.duration?duration:p.to*ratio })) }))
  };
}

function addWorst(obj, key, value, t, sense = 'max') {
  const prev = obj[key]?.value;
  if (prev === undefined || (sense === 'max' ? value > prev : value < prev)) obj[key] = { value, t };
}

function metrics(env, m, times, tick) {
  const {c, G: {THREE: T}} = env;
  const stats = {}, failures = {}, joins = {}, changes = [];
  const V = a => new T.Vector3(...a), Q = a => new T.Quaternion(...a).normalize();
  let prev, before, start, end;
  const rates = {};
  for (const [index, time] of times.entries()) {
    tick();
    const { pose, residual } = m.pose(time / m.duration);
    const { o, check, role } = c.measure(pose, residual);
    const goals = [0, 1].map(i => m.walk(time, i)), actual = c.targets(o);
    if (check.support.join() !== prev?.support.join()) changes.push({time, support:check.support});
    const planted = goals.flatMap((g, j) => g.plant ? [j] : []);
    const slip = Math.max(...planted.map(j => Math.hypot(actual[j].p[0] - goals[j].p[0], actual[j].p[2] - goals[j].p[2])), 0);
    const plantedBounds = [0, 2].map(k => {
      const x = planted.flatMap(j => [o.feet[j].heel[k], o.feet[j].toe[k]]);
      return [Math.min(...x), Math.max(...x)];
    });
    const pelvisOutside = Math.max(0, ...[0, 2].flatMap((k, j) => [plantedBounds[j][0] - check.pelvis[k], check.pelvis[k] - plantedBounds[j][1]]));
    const gaze = Math.acos(Math.max(-1, Math.min(1, o.gaze[2]))) * 180 / Math.PI;
    const bad = [...check.failures];
    if (!planted.length || !planted.every(j => check.support.includes(j))) bad.push('plantContact');
    if (slip > 0.02) bad.push('slipAllPlanted');
    if (pelvisOutside > 0.34) bad.push('pelvisPlanted');
    for (const issue of bad) {
      const f = failures[issue] ??= {count: 0, first: time, last: time, bands: []};
      if (f.lastIndex === index - 1) f.bands.at(-1)[1] = time;
      else f.bands.push([time, time]);
      f.count++;
      f.last = time;
      f.lastIndex = index;
    }
    addWorst(stats, 'residualMm', residual * 1000, time);
    addWorst(stats, 'slipMm', slip * 1000, time);
    addWorst(stats, 'pelvisMm', pelvisOutside * 1000, time);
    addWorst(stats, 'gazeDeg', gaze, time);
    addWorst(stats, 'gripMm', o.gear.handDistance * 1000, time);
    o.feet.forEach((f, j) => {
      addWorst(stats, 'soleMinMm', f.h * 1000, time, 'min');
      addWorst(stats, goals[j].plant ? 'plantedMaxMm' : 'airMaxMm', f.h * 1000, time);
    });
    for (const [i, b] of pose.bones.entries()) {
      const name = c.names[i], e = c.euler(b.q), bounds = degreesYXZ[name];
      const margin = Math.min(...e.flatMap((v, j) => [v - bounds[j][0], bounds[j][1] - v]));
      addWorst(stats, 'jointMarginDeg', margin, time, 'min');
      if (margin < -1e-5) addWorst(stats, 'jointOver:' + name, -margin, time);
      const positionMargin = Math.min(...b.p.flatMap((v,j) => [v-c.positionLimits[i][j][0],c.positionLimits[i][j][1]-v]));
      if (positionMargin < -1e-6) addWorst(stats,'positionOver:'+name,-positionMargin*1000,time);
      if (!prev) continue;
      const dt = time - prev.t;
      const old = Q(prev.pose.bones[i].q), next = Q(b.q);
      const q = old.clone().conjugate().multiply(next);
      if (q.w < 0) q.set(-q.x, -q.y, -q.z, -q.w);
      const axis = V([q.x, q.y, q.z]), length = axis.length();
      const velocity = length ? axis.multiplyScalar(2 * Math.atan2(length, q.w) * 180 / Math.PI / dt / length) : axis;
      const value = velocity.length(), at = (time + prev.t) / 2;
      const r = rates[name] ??= { start: value, startVector: velocity.toArray(), over: 0, bands: [] };
      r.end = value;
      r.endVector = velocity.toArray();
      if (value > (manifest.criteria.jointDegPerSec[name] ?? Infinity)) {
        if (r.lastIndex === index - 1) r.bands.at(-1)[1] = at;
        else r.bands.push([at, at]);
        r.over++;
        r.lastIndex = index;
      }
      addWorst(r, 'speed', value, at);
      if (r.previous) addWorst(r, 'acceleration', velocity.distanceTo(V(r.previous)) / ((time - before.t) / 2), prev.t);
      r.previous = velocity.toArray();
      if (['shinL', 'shinR'].includes(name)) addWorst(stats, 'kneeStep:' + name, c.angle(prev.pose.bones[i].q, b.q), time);
    }
    if (tick.mark?.has(time)) joins[time] = ['shinL', 'shinR'].map(n => c.euler(pose.bones[c.names.indexOf(n)].q)[0]);
    for (const [kind, active] of Object.entries(role)) if (active) {
      (stats['role:' + kind] ??= {first: time}).last = time;
    }
    before = prev;
    prev = { t: time, pose, support: check.support, blade:o.blade, goal:goals, role };
    start ??= prev;
    end = prev;
  }
  for (const f of Object.values(failures)) delete f.lastIndex;
  for (const r of Object.values(rates)) {
    delete r.previous;
    delete r.lastIndex;
  }
  return { stats, failures, rates, changes, joins, start, end };
}

function grid(duration, hz) {
  const n = Math.round(duration * hz);
  return Array.from({ length: n + 1 }, (_, i) => i / n * duration);
}

function main() {
  const [data, mode, ...ids] = process.argv.slice(2);
  assert(data && mode, '使用法: node tools/par-ar2/codex118.cjs DATA MODE [候補名…]');
  const now = Date.now(), start = new Date(now).toISOString();
  const reserve = mode === 'dense' ? Number(ids[3]) + 12 :
    mode === 'mesh' ? ids.length * 110 + 12 : mode === 'refine' ? 214 : 12;
  const cmd = { mode, ids, start, meshPoints:0, kinematicSamples:0, result:'実行中', reserve };
  const before = Date.parse(plan.startUTC);
  const { index, searchSoFar } = editLog(log=>{
    const pending = log.commands.filter(c=>c.result === '実行中');
    assert(pending.length < manifest.codex.parallel, '第118回の並列上限');
    const allocated = pending.reduce((s,c)=>s+c.reserve,0);
    assert(log.totalPoints + allocated + reserve <= manifest.codex.searchPoints, '第118回の点数予約上限');
    const searchSoFar = log.commands.reduce((s,a)=>s+(a.seconds??(now-Date.parse(a.start))/1000),0);
    return {index:log.commands.push(cmd)-1,searchSoFar};
  });
  const timeout = Math.min(before + manifest.codex.totalMinutes * 60000, now + (manifest.codex.searchMinutes * 60 - searchSoFar) * 1000);
  const update = () => {
    cmd.seconds = (Date.now() - now) / 1000;
    editLog(log=>{ log.commands[index] = cmd; });
  };
  const check = () => assert(Date.now() < timeout, '第118回の時間上限');
  function meshCall() {
    check();
    assert(cmd.meshPoints < reserve, '第118回の命令別点数予約上限');
    cmd.meshPoints++;
  }
  const tick = () => { check(); cmd.kinematicSamples++; };
  try {
    check();
    for (const [name, hash] of Object.entries(manifest.sha256)) assert.equal(file(name), hash, name);
    const offline = ['refine-plan', 'refine-join', 'direction', 'lineage-audit'].includes(mode);
    const env = offline ? null : countedEnvironment(data, meshCall);
    cmd.fixtureMeshPoints = cmd.meshPoints;
    if (!offline) assert(cmd.fixtureMeshPoints >= 3, '治具の計数を確認できない');
    const result = require('./codex118-jobs.cjs').run({data,mode,ids,env,cmd,tick,check});
    cmd.result = result ?? '記録済み';
  } catch (error) {
    cmd.result = error.message;
    throw error;
  } finally {
    update();
    console.log(JSON.stringify(cmd));
  }
}

module.exports = { folder, stem, read, write, manifest, plan, projectWithoutMesh, poses, angleFloor, candidates, scaleTime, metrics, grid };
if (require.main === module) main();
