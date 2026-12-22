// 第115回の VM と実モデルを読み取り専用で共用する。
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const {createRequire}=require('node:module');
const root=path.resolve(__dirname,'../..');
const fixture=path.join(root,'tools/par-n3/analyze.cjs');
const legacy=fs.readFileSync(fixture,'utf8');
const anchor='function scenario(';
assert.equal(legacy.split(anchor).length,2);
const setup={exports:{}};
vm.runInThisContext('(function(require,module,__dirname){'+legacy.split(anchor)[0]+
  '\nmodule.exports={measure,nata,sheath,design,index,hash,project,meshSource,metricsSource};\n})',
  {filename:fixture})(createRequire(fixture),setup,path.dirname(fixture));
const {measure,nata,sheath,design,index,hash,project,meshSource,metricsSource}=setup.exports;
const config=JSON.parse(project('tools/par-n3r/cases.json'));
assert.equal(hash(index),'5bccb9230d429cef15508cf656c56a706fda703ccbd0b76229e491321a95ed0d');
const args=process.argv.slice(2).filter(v=>!v.startsWith('--'));
const options={mesh:process.argv.includes('--mesh'),polygons:process.argv.includes('--render')};
const selected=args.length?args:Object.keys(config).slice(0,14);
const cases={};
for(const name of selected){
  const spec=config[name];
  assert(spec,'不明な条件 '+name);
  const plans=Object.fromEntries(['old','candidate'].map(variant=>[variant,measure(false,true,{
    soles:true,glb:true,distance:spec.distance??1.9,
    ground:(x,z)=>spec.terrain==='slope'?.20*z:spec.terrain==='step'&&z>1.3?.26:0,
    obstacle:spec.barrier?{z:1.16,tag:spec.barrier}:null,
    prepare({context}){
      Object.assign(context,{n3rData:{nata,sheath,baseline:design.baseline,spec,variant,options}});
      context.window=context;
      context.AIM={mode:'facing'};
      context.F6={debug:false};
      vm.runInContext(`
        ${index.match(/^const CAM_FIX=.*$/m)[0]}
        ${index.match(/^const CAM_CMP=.*$/m)[0]}
        ${index.match(/^const ATK_SND=.*$/m)[0]}
        ${index.match(/^const WPOISE=.*$/m)[0]}
        ${index.match(/^function atk(?:Snd|Hit)P.*$/gm).join('\n')}
        const foe=enemies[0];foe.hp=9999;foe.poise=20;
        damageEnemy=(e,dmg)=>{e.hp-=dmg;};
        Object.assign(PAR_N2,n3rData.baseline);PAR.on=true;
        weaponPivot.rotation.x=-.85;
        weaponMesh.add(new THREE.Mesh(n3rData.nata,new THREE.MeshBasicMaterial()));
        weaponMesh.children[0].scale.setScalar(1.046);
        HOL.hip=new THREE.Group();HOL.hip.position.set(-.25,-.08+pm.legs[0].position.y,-.03);
        HOL.hip.rotation.set(-.5,0,-.1);pm.body.add(HOL.hip);
        HOL.sheath=new THREE.Group();HOL.hip.add(HOL.sheath);
        const sh=new THREE.Mesh(n3rData.sheath,new THREE.MeshBasicMaterial());
        sh.position.set(0,-.12,.10);sh.scale.set(1.2,1,1.25);HOL.sheath.add(sh);
        const ET={weasel:{r:.23},monkey:{r:.45},bear:{r:1.05}};
        const {spec,variant,options}=n3rData;
        for(const [x,z] of spec.extra||[])enemies.push({...foe,id:enemies.length+1,x,z});
        const enemy=e=>({id:e.id,x:e.x,z:e.z,r:e.r,hp:e.hp,state:e.state,poise:e.poise,flinch:null});
        const step=(dt,w)=>{
          foe.x=(spec.side??0)+(spec.motion?.[0]??0)*Math.max(0,w);
          foe.z=(spec.distance??1.9)+(spec.motion?.[1]??0)*Math.max(0,w);
          f11Sim(dt);updateCamera(Math.min(dt,.05));
        };
      `,context);
      const source=[meshSource,metricsSource,project('tools/par-n3f/trace.js'),
        project('tools/par-n3r/motion.js'),project('tools/par-n3r/trace.js')].join('\n');
      vm.runInContext(source,context);
      return vm.runInContext(`
        for(let i=0;i<60;i++)step(1/60,0);
        tryAttack('light',0);
        __n3r.run(spec,variant,{step,foes:enemies,facing:0,enemy},options);
      `,context);
    }
  })]));
  cases[name]=plans;
}
assert.equal(project('index.html'),index);
process.stdout.write(JSON.stringify({schema:1,environment:'node',indexSHA256:hash(index),sourceUnchanged:true,cases,errors:{}}));
