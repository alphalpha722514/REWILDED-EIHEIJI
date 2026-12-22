// 第114回の治具と同じ現行コード・骨・装備から、診断用の VM を用意する。
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {createRequire} = require('node:module');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname,'../..');
const fixture = path.join(root,'tools/par-n3/analyze.cjs');
const legacy = fs.readFileSync(fixture,'utf8');
const anchor = 'function scenario(';
assert.equal(legacy.split(anchor).length,2,'第114回の Node 治具を照合できません');
const prefix=legacy.split(anchor)[0];
const setup={exports:{}};
vm.runInThisContext('(function(require,module,__dirname){'+prefix+
  '\nmodule.exports.n3f={measure,nata,sheath,design,index,hash,project,meshSource,metricsSource,candidateSource};\n})',
  {filename:fixture})(createRequire(fixture),setup,path.dirname(fixture));
const {measure,nata,sheath,design,index,hash,project,meshSource,metricsSource,candidateSource}=setup.exports.n3f;
const cases=JSON.parse(project('tools/par-n3f/cases.json'));
const noMesh=process.argv.includes('--quick');
const polygons=process.argv.includes('--render');
const control=process.argv.includes('--control');
const args=process.argv.slice(2).filter(x=>!['--quick','--render','--control'].includes(x));
for(const name of args)assert(Object.hasOwn(cases,name),'不明な条件 '+name);
const names=args.length?args:polygons?['early60']:Object.keys(cases);
if(polygons)assert.equal(names.length,1,'--render は1条件ずつ指定してください');
const results={};
for(const name of names){
  const spec={...cases[name],shots:false,meshFrames:!noMesh,noMesh,polygons,control};
  const distance=spec.distance??design.scenario.distance;
  results[name]=measure(false,true,{soles:true,glb:true,distance,prepare({context}){
    context.window=context;
    context.n3fData={nata,sheath,design,spec};
    context.AIM={mode:'facing'};
    context.F6={debug:false};
    vm.runInContext(`
      ${index.match(/^const CAM_FIX=.*$/m)[0]}
      ${index.match(/^const CAM_CMP=.*$/m)[0]}
      ${index.match(/^const ATK_SND=.*$/m)[0]}
      ${index.match(/^function atk(?:Snd|Hit)P.*$/gm).join('\n')}
      // ダメージ量と消費は治具での記録用。敵 AI と本番のよろけ処理は含まない。
      const foe=enemies[0]; foe.hp=9999;
      damageEnemy=(e,dmg)=>{e.hp-=dmg;};
      Object.assign(PAR_N2,n3fData.design.baseline);PAR.on=true;
      weaponPivot.rotation.x=-.85;
      weaponMesh.add(new THREE.Mesh(n3fData.nata,new THREE.MeshBasicMaterial()));
      weaponMesh.children[0].scale.setScalar(1.046);
      HOL.hip=new THREE.Group(); HOL.hip.position.set(-.25,-.08+pm.legs[0].position.y,-.03);
      HOL.hip.rotation.set(-.5,0,-.1); pm.body.add(HOL.hip);
      HOL.sheath=new THREE.Group(); HOL.hip.add(HOL.sheath);
      const sheathGeo=new THREE.Mesh(n3fData.sheath,new THREE.MeshBasicMaterial());
      sheathGeo.position.set(0,-.12,.10);sheathGeo.scale.set(1.2,1,1.25);HOL.sheath.add(sheathGeo);
      `,context);
    const source=[meshSource,metricsSource,candidateSource,project('tools/par-n3f/trace.js')].join('\n');
    vm.runInContext(source,context);
    return vm.runInContext(`
      CAM_CMP.yawOff=25;
      {
        const step=dt=>{f11Sim(dt);updateCamera(Math.min(dt,.05));};
        for(let i=0;i<60;i++)step(1/60);
        tryAttack('light',0);
        window.__n3f.run(n3fData.design,n3fData.spec,{foe,facing:0,step,shots:false});
      }
    `,context);
  }});
}
assert.equal(project('index.html'),index);
const output={schema:1,environment:'node',indexSHA256:hash(index),cases:results};
if(polygons){
  const rows={};
  for(const [name, key] of Object.entries(results[names[0]].keys)){
    rows[name]=key.polygons;
    delete key.polygons;
  }
  output.review={meta:{polygons:rows}};
}
process.stdout.write(JSON.stringify(output));
