// 第118回の候補を作り、メッシュに先立って支持・速度の条件を確かめる。
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const zlib = require('node:zlib');
const { build } = require('./candidate.cjs');
const { dense, rates, summarize } = require('./dense.cjs');
const { clean, oldMotion, gz } = require('./lib.cjs');
const lineage = require('./lineage.cjs');
const { stem, read, write, manifest, projectWithoutMesh, poses, angleFloor, candidates, scaleTime, metrics, grid } = require('./codex118.cjs');

function screen({ env, ids, tick }) {
  const states = poses(), all = candidates(env, states), out = {};
  for (const id of ids) {
    const c = all[id];
    assert(c, id);
    const m = build(env, all, id);
    const { stats, failures, rates } = projectWithoutMesh(env, () => metrics(env, m, grid(1, 1920), tick));
    const bounds = Object.entries(manifest.criteria.jointDegPerSec).map(([n, limit]) => [n, rates[n].speed.value / limit]);
    const [joint, minimum] = bounds.sort((a, b) => b[1] - a[1])[0];
    out[id] = { minimum, joint, keys: c.keys.map(k => k.t), stats, failures,
      kinematicFloor: angleFloor(env, states.p2194, states.p0000), rates };
  }
  write(stem + 'screen-' + ids[0] + '.json', out);
  return Object.fromEntries(Object.entries(out).map(([id, x]) => [id, {
    minimum: x.minimum, joint: x.joint, failures: Object.keys(x.failures)
  }]));
}

function meshScreen({ env, ids, cmd }) {
  const all = candidates(env, poses()), out = {};
  for (const id of ids) {
    const from = cmd.meshPoints;
    const m = build(env, all, id);
    const times = [...new Set([...grid(1, 96), ...m.events])].sort((a, b) => a - b);
    const rows = times.map(u => {
      const { pose, residual } = m.pose(u);
      const { o, check } = env.c.measure(pose, residual);
      return {u, max: o.max, parts: o.parts, failures: check.failures, joints:check.joints};
    });
    const peak = rows.reduce((a, b) => a.max >= b.max ? a : b);
    out[id] = {calls: cmd.meshPoints - from, max: peak.max, at: peak.u, parts: peak.parts,
      over: rows.filter(r => r.max > manifest.criteria.poseLimitM).length, rows};
  }
  write(stem + 'mesh-' + ids[0] + '.json', out);
  return Object.fromEntries(Object.entries(out).map(([id, x]) => [id, {
    calls: x.calls, max: x.max, at: x.at, parts: x.parts, over: x.over
  }]));
}

function denseSlice({ env, ids, cmd }) {
  const [id, index, slices, budget] = ids;
  const specs = read(stem + 'verify.json'), job = specs.jobs[id];
  const m = build(env, read(job.file), job.key);
  const a = +index / +slices, b = (+index + 1) / +slices, fraction = b - a;
  const slice = {
    duration: m.duration * fraction,
    events: m.events.filter(u => u > a && u < b).map(u => (u - a) / fraction),
    measure(u) {
      const x = m.measure(a + fraction * u);
      return { ...x, u, worldU: x.u, worldTime: x.time, time: x.time - a * m.duration };
    }
  };
  const from = cmd.meshPoints;
  const d = dense(env, slice, {budget:+budget, limits:manifest.verify.limits});
  assert.equal(cmd.meshPoints - from, d.rows.length, '密度検査の点数');
  const rows = d.rows.map(x => row({...x,u:x.worldU,time:x.worldTime}));
  const spans = d.spans.map(s => ({...s, a:a + fraction * s.a, b:a + fraction * s.b}));
  const pair = {id, index:+index, slices:+slices, fixed:env.fixed, rows, spans,
    meta:{stopped:d.stopped, rounds:d.rounds, checked:d.checked, foldBack:d.foldBack, seconds:d.seconds}};
  const p = stem + id + '-slice-' + index + '.json.gz';
  fs.writeFileSync(p, zlib.gzipSync(JSON.stringify(pair)));
  return {file:p, samples:rows.length, max:Math.max(...rows.map(x=>x.max)), ...pair.meta};
}

function row(x) {
  return {
    u:x.u, t:x.time, why:x.why, pose:x.p, official:clean(x.o.mesh), max:x.o.max,
    failures:x.failures, joints:x.check.joints, support:x.check.support, residual:x.residual, slip:x.slip,
    feet:clean(x.o.feet), blade:x.o.blade, role:x.role, detail:x.detail,
    ...(Object.keys(x.deep).length ? {deep:x.deep} : {})
  };
}

function refinePlan() {
  const baseline=gz(stem+'final-1.json.gz'), {farMm,contactMm,minSeconds} = manifest.verify.limits;
  const batches=[];
  for (const [i,s] of baseline.spans.entries()) {
    if (s.stepMm<=s.goal+1e-6 && s.safeMm>0) continue;
    const goal=s.goal===farMm ? farMm : contactMm;
    const n=Math.min(Math.floor(s.dt/minSeconds),Math.max(2,Math.ceil(s.stepMm/(0.88*goal))));
    if (n<2) continue;
    let batch=batches.at(-1);
    if (!batch || batch.points+n-1>200) {
      batch={points:0,items:[]}; batches.push(batch);
    }
    batch.items.push({i,n});
    batch.points+=n-1;
  }
  write(stem+'refinement.json',{base:'final-1',batches});
  return {batches:batches.map(b=>b.points),points:batches.reduce((sum,b)=>sum+b.points,0)};
}

function refine({env,ids,tick,cmd}) {
  const [index] = ids;
  const p=read(stem+'refinement.json'), batch=p.batches[+index];
  const baseline=gz(stem+p.base+'.json.gz');
  const m=build(env,read(stem+'candidates.json'),p.base);
  const rows=[], spans=[], replaced=[];
  const baseRows=new Map(baseline.rows.map(r=>[r.t,r]));
  function original(t) {
    const x=baseRows.get(Math.round(t*1e8)/1e8);
    assert(x, '補間区間の端点を再取得できない');
    tick(); env.api.apply(x.pose);
    return {t,u:x.u,state:env.probe.state()};
  }
  const from=cmd.meshPoints;
  for (const {i,n} of batch.items) {
    const s=baseline.spans[i], a=s.from/m.duration, b=s.to/m.duration;
    const points=[original(s.from)];
    for(let j=1;j<n;j++) {
      const x=m.measure(a+(b-a)*j/n);
      const why='密度の目安が未達だった区間を追加確認';
      rows.push(row({...x,why}));
      points.push({t:x.u*m.duration,u:x.u,state:x.state});
    }
    points.push(original(s.to));
    replaced.push(i);
    for (let j=1;j<points.length;j++) {
      const a=points[j-1], b=points[j], span=env.probe.span(a.state,b.state);
      spans.push({from:a.t,to:b.t,dt:b.t-a.t,stepMm:span.step*900,who:span.who,safeMm:span.safe*900,risk:span.risk,goal:s.goal});
    }
  }
  assert.equal(cmd.meshPoints-from,batch.points);
  const output=stem+'refine-'+index+'.json.gz';
  fs.writeFileSync(output,zlib.gzipSync(JSON.stringify({rows,spans,replaced})));
  return {file:output,points:rows.length,max:Math.max(...rows.map(x=>x.max)),unmet:spans.filter(s=>s.stepMm>s.goal+1e-6).length};
}

function joinRefinement() {
  const p=read(stem+'refinement.json'), base=gz(stem+p.base+'.json.gz');
  const pieces=p.batches.map((_,i)=>gz(stem+'refine-'+i+'.json.gz'));
  const replaced=new Set(pieces.flatMap(d=>d.replaced));
  const rows=[...base.rows,...pieces.flatMap(d=>d.rows)].sort((a,b)=>a.u-b.u);
  const spans=[...base.spans.filter((_,i)=>!replaced.has(i)),...pieces.flatMap(d=>d.spans)].sort((a,b)=>a.from-b.from);
  const min=spans.reduce((a,b)=>a.safeMm<=b.safeMm ? a:b);
  const over=spans.filter(s=>s.stepMm>s.goal+1e-6);
  const noMargin=spans.filter(s=>s.safeMm<=0);
  const summary={samples:rows.length,extra:rows.length-base.rows.length,overDepth:rows.filter(r=>r.max>0.012).length,
    maxCm:Math.max(...rows.map(r=>r.max))*100, failures:rows.filter(r=>r.failures.length).length,
    maxStepMm:Math.max(...spans.map(s=>s.stepMm)),maxDt:Math.max(...spans.map(s=>s.dt)),
    minMargin:min,unmet:over.length,noMargin:noMargin.length,uncoveredSeconds:over.reduce((s,v)=>s+v.dt,0)};
  const {duration,windows,events}=base.summary;
  const combined = summarize({duration,windows,events:events.map(t=>t/duration)}, {
    rows:rows.map(x=>({...x,time:x.t,o:{mesh:x.official,max:x.max,feet:x.feet}})),
    spans:spans.map(x=>({...x,a:x.from/duration,b:x.to/duration})),
    rounds:base.summary.rounds,stopped:base.summary.stopped,checked:base.summary.checked,
    foldBack:base.summary.foldBack,seconds:base.summary.seconds + read(stem+'log.json').commands
      .filter(x=>x.mode==='refine'&&x.result?.file).reduce((s,x)=>s+x.seconds,0)
  },base.rates);
  const tracking=lineage(rows,false);
  const output=stem+'final-1-refined.json.gz';
  fs.writeFileSync(output,zlib.gzipSync(JSON.stringify({
    ...base,runId:'codex118-final-1-refined',summary:{...combined,handoff:base.summary.handoff,supplement:summary,
      lineage:tracking.summary},rows,spans,lineage:tracking,coverage:{aboveGoal:over,noMargin,maxDt:summary.maxDt}
  })));
  return {file:output,...summary};
}

function joinDense({ env, ids, tick, cmd }) {
  const [id, slices] = ids;
  const job = read(stem + 'verify.json').jobs[id];
  const c = read(job.file), m = build(env, c, job.key);
  const parts = Array.from({length:+slices}, (_, i) => gz(stem + id + '-slice-' + i + '.json.gz'));
  const rows = [...new Map(parts.flatMap(p => p.rows.map(x => [x.u, x]))).values()].sort((a,b) => a.u - b.u);
  const spans = parts.flatMap(p => p.spans);
  const d = {rows:rows.map(x => ({...x, time:x.t, p:x.pose, o:{mesh:x.official, max:x.max, feet:x.feet}})), spans};
  for (const key of ['rounds','checked','foldBack','seconds']) d[key] = parts.reduce((s, p) => s+p.meta[key],0);
  d.stopped = parts.map(p => p.meta.stopped).filter(Boolean).join(' / ');
  const n = Math.round(m.duration * 960);
  cmd.kinematicSamples += n + 1;
  const r = rates(env, m), summary = summarize(m,d,r);
  const tracking = lineage(rows, job.inherit === true);
  summary.lineage = tracking.summary;
  summary.handoff = m.handoff;
  const coverage = {
    maxDt: Math.max(...spans.map(s => s.dt)),
    aboveGoal: spans.filter(s => s.stepMm > s.goal + 1e-6).map(s => [s.a*m.duration,s.b*m.duration,s.stepMm,s.goal]),
    noMargin: spans.filter(s => s.safeMm <= 0).map(s => [s.a*m.duration,s.b*m.duration,s.safeMm,s.risk])
  };
  const output = stem + id + '.json.gz';
  fs.writeFileSync(output, zlib.gzipSync(JSON.stringify({
    name:id, runId:'codex118-' + id, spec:'AR-2 工程C〜E 第118回', done:true, environment:'node',
    nataOutline:true, fixed:env.fixed, summary, rates:r, coverage, lineage:tracking, rows,
    spans:spans.map(({a,b,...s})=>({from:a*m.duration,to:b*m.duration,...s}))
  })));
  return {file:output,samples:rows.length,maxCm:summary.maxCm,overspeed:summary.overspeed,stepMm:summary.stepMm,minMarginMm:summary.minMarginMm};
}

function inspect({env, ids, tick}) {
  const [source, ...names] = ids, json = read(source), out = {};
  const states = poses();
  const { c, G:{THREE:T} } = env;
  const q = x => new T.Quaternion(...x).normalize();
  const delta = (a, b) => {
    const r = q(a).conjugate().multiply(q(b));
    const v = new T.Vector3(r.x, r.y, r.z);
    return (r.w < 0 ? v.negate() : v).normalize();
  };
  const gap = (a,b) => c.names.map((name,i)=>{
    const {p,q,s} = a.bones[i], z = b.bones[i];
    return {name, deg:c.angle(q,z.q), mm:1000*Math.hypot(...p.map((x,k)=>x-z.p[k])),
      scale:Math.max(...s.map((x,k)=>Math.abs(x-z.s[k])))};
  });
  for (const id of names) {
    const m = build(env,json,id);
    const result = projectWithoutMesh(env, () => metrics(env,m,grid(m.duration,3840),tick));
    const dt = 0.00001;
    const joins = [0,...m.events.map(u=>u*m.duration),m.duration].map(t => {
      const at = s => {tick(); return m.pose(Math.max(0,Math.min(1,s/m.duration))).pose;};
      const close = gap(at(t-dt),at(t+dt));
      const frame = gap(at(t-1/1920),at(t+1/1920));
      const knees = list => list.filter(v => v.name.startsWith('shin')).map(v => v.deg);
      return {t, kneeDeg20us:knees(close), kneeDeg1ms:knees(frame), maxArmDeg1ms:Math.max(...frame.slice(3,9).map(x=>x.deg))};
    });
    const guard = gap(result.end.pose,states.p0000);
    const upstream = ['p0916','p2738'].map(id0 => {
      const previous = states[id0], finish = states.p2194;
      const dots = env.names.map(n=>{
        const k = c.names.indexOf(n);
        const v = result.rates[n].startVector;
        const initial = new T.Vector3(...v);
        return [n, delta(previous.bones[k].q,finish.bones[k].q).dot(initial.normalize())];
      });
      return [id0,Object.fromEntries(dots)];
    });
    const floor = m.keys.slice(1).map((next,i) => {
      const prev=m.keys[i], rates=angleFloor(env,prev.p,next.p);
      const critical=Object.entries(rates).sort((a,b)=>b[1]-a[1])[0];
      return {from:prev.t,to:next.t,allocated:next.t-prev.t, floor:critical[1], joint:critical[0], rates};
    });
    const old = json[id].motion && env.runs[json[id].motion];
    const againstOld = old ? {entry:gap(result.start.pose,old.entry),end:gap(result.end.pose,old.recovery),oldHero:old.recovery.hero} : null;
    out[id]={...result,joins,guard,upstream,handoff:m.handoff,floor,againstOld};
  }
  write(stem+'inspect-'+names[0]+'.json',out);
  return Object.fromEntries(Object.entries(out).map(([id,x])=>[id,{
    failures:Object.keys(x.failures),overspeed:env.names.filter(n=>x.rates[n].over), floor:x.floor.map(r=>r.floor)
  }]));
}

function prepare(task) {
  const {env,tick} = task, all = candidates(env,poses()), route = all['B-short-guard'];
  const json = {
    'final-1':scaleTime(route,0.2522),
    'final-2':scaleTime(route,0.2650)
  };
  const source = stem+'candidates.json';
  write(source,json);
  write(stem+'verify.json',{
    name:'AR-2 第118回',limits:manifest.verify.limits,sha256:manifest.sha256,
    jobs:Object.fromEntries(Object.keys(json).map(id=>[id,{file:source,key:id,budget:manifest.verify.budgets[id]}]))
  });
  const short = scaleTime(route,0.2521), m = build(env,{short},'short');
  const check = projectWithoutMesh(env,()=>metrics(env,m,grid(m.duration,3840),tick));
  const result = inspect({...task,ids:[source,'final-1','final-2']});
  const hand = check.rates.handL;
  write(stem+'time-bracket.json',{short:{duration:short.duration,hand},normalized:read(stem+'screen-A-short-guard.json')['B-short-guard'].minimum});
  return {...result,short:{duration:short.duration,hand:hand.speed}};
}

function prepareWhole({ env }) {
  const states = poses(), designs = read(stem+'candidates.json');
  const c = scaleTime(designs['final-1'],0.24);
  assert.equal(c.keys.at(-1).t,0.24,'構えのキーの時刻');
  assert(c.feet.every(f=>f.plants.at(-1).to===0.24),'構えで接地が続く');
  for (const id of ['final-1','final-2']) {
    const fixed = gz(stem+id+'.json.gz');
    assert.equal(fixed.summary.over,0);
    assert.deepEqual(fixed.summary.failures,{});
    assert.deepEqual(fixed.summary.overspeed,[]);
  }
  const out = {}, metadata = {};
  for (const entry of ['late','normal','early']) {
    const motion = oldMotion(env,entry);
    const start = motion.at(0), finish = motion.at(0.22), end = motion.at(0.46);
    const threshold = Math.hypot(...end.map((x,i)=>x-finish[i]));
    assert(threshold<1e-9,'0.22秒より後の移動が0でない');
    env.api.apply(motion.entry);
    const original = env.c.targets({feet:env.api.feetInfo()});
    const shifted = p => ({...p,from:0.22+p.from,to:0.22+p.to,p:p.p.map((x,k)=>x+finish[k])});
    const launches = [[0.012,0.150],[0.160,0.216]];
    const feet = c.feet.map((f,j)=>{
      const [off,land] = launches[j], [contact,guard] = f.plants.map(shifted);
      return {...f,plants:[{from:0,to:off,...original[j]},{...contact,from:land},guard]};
    });
    const keys = [
      {t:0,ref:'entry:'+entry},
      {t:0.060,ref:'map:p2665',slow:0.50},
      {t:0.120,ref:'map:p2738',slow:0.50},
      {...c.keys[0],t:0.220,slow:0},
      {...c.keys[1],t:0.220+c.keys[1].t},
      {...c.keys[2],t:0.460}
    ];
    const id = 'whole-'+entry;
    out[id] = {duration:0.46,keys,feet,motion:entry,legBlend:0.030,hitWindow:[0.12,0.22],
      marks:[0.30,...motion.timeline.map(v=>v.t)]};
    metadata[id] = {start,finish,end,moved:motion.moved,attackDuration:motion.duration,attackSpeed:motion.sp,
      entryD:motion.display,pressD:motion.trigger,entryTarget:original,
      worldFinish:feet.map(f=>f.plants[1].p),worldGuard:feet.map(f=>f.plants[2].p),
      keyTimes:keys.map(k=>k.t),plants:feet.map(f=>f.plants.map(p=>[p.from,p.to])),
      keyRoles:Object.fromEntries(['p2665','p2738','p2194'].map(ref=>[ref,ref==='p2665'?'load':ref==='p2738'?'front':'finish']))};
  }
  const source = stem+'whole.json';
  write(source,out);
  write(stem+'whole-motion.json',metadata);
  const spec = read(stem+'verify.json');
  write(stem+'verify.json',{
    ...spec,jobs:{...spec.jobs,...Object.fromEntries(Object.keys(out).map(id=>[
      id,{file:source,key:id,budget:manifest.verify.budgets[id],inherit:true}
    ]))}
  });
  return Object.fromEntries(Object.entries(metadata).map(([id,m])=>[id,{moved:m.moved,keyTimes:m.keyTimes,plants:m.plants}]));
}

function direction({data}) {
  const {Quaternion:Q,Vector3:V}=require(path.resolve(data,'three.min.js'));
  const all=gz('docs/par/ar1/map.json.gz'), states=poses();
  const screen=read(stem+'screen-A-short-guard.json')['A-load-moving'];
  const out={};
  for (const from of ['p0916','p2738']) {
    out[from]=Object.fromEntries(Object.keys(manifest.criteria.jointDegPerSec).map(n=>{
      const i=all.names.indexOf(n);
      const first=new Q(...states[from].bones[i].q).normalize(), last=new Q(...states.p2194.bones[i].q).normalize();
      const q=first.conjugate().multiply(last), v=new V(q.x,q.y,q.z).multiplyScalar(Math.sign(q.w)).normalize();
      return [n,v.dot(new V(...screen.rates[n].startVector).normalize())];
    }));
  }
  write(stem+'direction.json',out);
  return out;
}

function lineageAudit({ids}) {
  const out={};
  for (const id of ids) {
    const pack=gz(stem+id+'.json.gz'), {rows,lineage:trace}=pack;
    const topPoint=(time,part)=>{
      const values=rows.find(r=>r.t===time)?.deep?.[part]??[];
      return values.reduce((a,b)=>!a||b[1]>a[1]?b:a,null);
    };
    const events=trace.events.map(e=>({
      ...e,entryPoint:topPoint(e.first,e.part),peakPoint:topPoint(e.peakAt,e.part),
      lastDeepTime:e.resolved===null?rows.at(-1).t:rows.filter(r=>r.t<e.resolved&&r.deep?.[e.part]).at(-1)?.t
    }));
    const kinds=Object.fromEntries(['inherited','worse','new','recurrence','unknown'].map(k=>{
      const times=rows.filter((_,i)=>trace.kinds[i].includes(k)).map(r=>r.t);
      return [k,{samples:times.length,first:times[0]??null,last:times.at(-1)??null}];
    }));
    out[id]={samples:rows.length,entry:rows[0].deep??{},events,kinds,cleanFrom:trace.summary.cleanFrom,
      meshMaxCm:pack.summary.maxCm,over:pack.summary.over,coverage:{
        maxStepMm:pack.summary.stepMm.max,unmet:pack.coverage.aboveGoal.length,
        noMargin:pack.coverage.noMargin.length,maxDt:pack.coverage.maxDt
      }};
  }
  write(stem+'lineage.json',out);
  return Object.fromEntries(Object.entries(out).map(([id,s])=>[id,{
    samples:s.samples,meshMaxCm:s.meshMaxCm,over:s.over,kinds:s.kinds,cleanFrom:s.cleanFrom
  }]));
}

function run(task) {
  switch (task.mode) {
    case 'screen': return screen(task);
    case 'mesh': return meshScreen(task);
    case 'dense': return denseSlice(task);
    case 'join': return joinDense(task);
    case 'inspect': return inspect(task);
    case 'prepare': return prepare(task);
    case 'prepare-whole': return prepareWhole(task);
    case 'render': {
      const [id] = task.ids;
      const m = build(task.env,read(stem+'candidates.json'),id);
      return require('./codex118-render.cjs').render(task.env,m,task.tick,id);
    }
    case 'refine-plan': return refinePlan();
    case 'refine': return refine(task);
    case 'refine-join': return joinRefinement();
    case 'direction': return direction(task);
    case 'lineage-audit': return lineageAudit(task);
    default: throw Error('未知の工程: ' + task.mode);
  }
}
module.exports = { run };
