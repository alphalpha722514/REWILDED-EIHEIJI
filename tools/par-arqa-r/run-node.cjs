// AR-QA-R：Node の治具（輪郭線あり）で、マニフェストの4経路・168点だけを測る。
// 使い方：node tools/par-arqa-r/run-node.cjs --read DATA 出力.json.gz [証拠.json.gz] [--trial]（--trial は道具の試し用で、各経路の最初の1点だけ。判定には使えない）
const fs=require('node:fs'), path=require('node:path'), zlib=require('node:zlib');
const {open,argsFor,read,sha,root}=require('../par-ar1/runtime.cjs');
const {data}=argsFor('run-node.cjs'), rest=process.argv.slice(4).filter(x=>x!=='--trial'), trial=process.argv.includes('--trial'), [outFile,evidenceFile]=rest;
if(!outFile) throw Error('出力先を指定してください');
const manifest=JSON.parse(read('docs/par/arqa-r/manifest.json')), pack=JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(root,manifest.source))));
const file=p=>sha(fs.readFileSync(path.join(root,p))), SETTING={nataOutline:true};
for(const [p,h] of Object.entries(manifest.sha256)) if(p!=='three'&&file(p)!==h) throw Error('マニフェストと違う: '+p);
if(sha(fs.readFileSync(path.join(data,'three.min.js')))!==manifest.sha256.three) throw Error('three.js が違う');
const {evaluate,run}=open(data,SETTING).scenario(.05);
evaluate(`window.renderer={render(){},domElement:{width:1280,height:720,toDataURL(){return 'data:image/jpeg;base64,fixture';}}};F11.hold=true;P.x=6385;P.z=748;groundH=()=>6.5;
  camera.position.fromArray(${JSON.stringify(run.guardCam.p)}).add(new THREE.Vector3(P.x,6.5,P.z));camera.quaternion.fromArray(${JSON.stringify(run.guardCam.q)});
  camera.fov=${run.guardCam.fov};camera.aspect=1280/720;camera.updateProjectionMatrix();HOL.sheath.userData.wglb='sheath';weaponMesh.userData.wglb='nata2';`);
evaluate(read('tools/par-ar1/browser.js'));
const mesh=read('tools/qa/mesh-check.js'), at='  window.__meshCheckInfo=()=>{';
if(mesh.split(at).length!==2) throw Error('診断の1行を入れる所が見つからない');
const diag=mesh.replace(at,()=>read('tools/par-arqa-r/diag-line.txt')+at);
evaluate(read('tools/par-arqa-f/load-diag.js').replace('/*DIAG*/',()=>diag));
evaluate(read('tools/par-arqa-f/stages.js')); evaluate(read('tools/par-arqa-r/parts.js'));
// 大きな配列は SHA-256 にして残す（Python の側と同じ決まり）
const BIG=new Set(['position','normal','index','dist','ids','points','skinIndex','skinWeight']), FIELDS={local:[0,3],world:[3,6],hand:[6,7],rest:[7,13],branch:[13,14],cell:[14,17],depth:[17,18]};
const raw=s=>Buffer.from(s,'base64');
function points(p){ const ids=raw(p.ids), a=raw(p.stages), f=new Float64Array(a.buffer.slice(a.byteOffset,a.byteOffset+a.length)), w=p.fields, n=f.length/w, id=new Uint32Array(ids.buffer.slice(ids.byteOffset,ids.byteOffset+ids.length));
  if(id.length!==n) throw Error('点と番号の数が違う');
  const fields=Object.fromEntries(Object.entries(FIELDS).map(([k,[lo,hi]])=>{ const c=new Float64Array(n*(hi-lo)); for(let j=lo;j<hi;j++) for(let i=0;i<n;i++) c[(j-lo)*n+i]=f[i*w+j]; return [k,sha(Buffer.from(c.buffer))]; }));
  let inHand=0, atLeast=0, over=0, max=0, maxVertex=-1; const hits=[]; for(let i=0;i<n;i++){ if(f[i*w+6]){ inHand++; continue; } const d=f[i*w+17]; if(d>.01) atLeast++; if(d>.012+1e-9) over++; if(d>max){ max=d; maxVertex=id[i]; } if(d>0) hits.push([id[i],Math.round(d*1e6)/1e6]); }
  return {count:n,ids:sha(ids),fields,inHand,afterHand:n-inHand,atLeast,over,max:Math.round(max*1e6)/1e6,maxVertex,hits}; }
function compact(x,k){ if(typeof x==='string'&&BIG.has(k)) return sha(raw(x)); if(Array.isArray(x)) return x.map(v=>compact(v)); if(x&&typeof x==='object'){ if('stages' in x) return points(x); return Object.fromEntries(Object.entries(x).map(([n,v])=>[n,compact(v,n)])); } return x; }
const out={environment:'node',trial,setting:SETTING,three:evaluate('THREE.REVISION'),setup:evaluate('JSON.parse(JSON.stringify(__ar1Browser.setup))'),errors:[],
  sha256:{'index.html':file('index.html'),three:sha(fs.readFileSync(path.join(data,'three.min.js'))),...Object.fromEntries(Object.keys(manifest.sha256).filter(p=>p!=='three'&&p!=='index.html').map(p=>[p,file(p)]))},
  tools:Object.fromEntries(['docs/par/arqa-r/manifest.json','tools/par-arqa-r/diag-line.txt','tools/par-arqa-r/parts.js','tools/par-arqa-r/run-node.cjs'].map(p=>[p,file(p)])),paths:{}}, evidence={};
for(const [name,m] of Object.entries(manifest.paths)){ const frames=pack.paths[name].frames, list=out.paths[name]=[];
  for(let i=0;i<(trial?1:frames.length);i++){ const r=evaluate(`__arqaR(${JSON.stringify(name)},${JSON.stringify(frames[i].pose)},${i===0||i===frames.length-1})`);
    list.push({id:`${name}-${String(i).padStart(3,'0')}`,i,t:frames[i].t,...compact(r)});
    const max=Math.max(...Object.values(r.stage.official).filter(v=>typeof v==='object').map(v=>v.d));
    if(!evidence[name]||max>evidence[name].max) evidence[name]={max,id:list.at(-1).id,rule:'各経路で正式な値の最大が最も深い点（同じなら最初）',grid:r.stage.grid,chestRestY:r.stage.chestRestY,hands:r.stage.hands,official:r.stage.official,meshes:r.stage.meshes.filter(q=>q.points).map(q=>({isOutline:q.isOutline,world:q.world,points:q.points}))}; }
  console.log('node',name,list.length,'点'); }
fs.writeFileSync(outFile,zlib.gzipSync(JSON.stringify(out),{level:9})); if(evidenceFile) fs.writeFileSync(evidenceFile,zlib.gzipSync(JSON.stringify(evidence),{level:9}));
