// Start with a fresh preview: raw scale is equipped before any blue particles exist.
const assert=require('node:assert/strict');
// 粒子更新を修正した統合版で検証する。UI-3 の旧検収版も明示指定で再現できる。
if(process.env.SHOP_STARTUP_EQUIPMENT!=='1') process.env.SHOP_STARTUP_INTEGRATED='1';
const {openPage,go,html}=require('./p3e3-shop-startup.cjs');
async function run(){
  const page=openPage('check',html('check'),new Map(),{transitions:true}),g=page.game,el=page.el;
  await go(page,'btnNew','ui3-owned');
  g("openInv();equipSwitch('gear');equipSelect('chest');EQUIP_UI.trial=equipLive()");
  const before=g('JSON.stringify([prog.gear,prog.arms,inv,P.weapon,P.hp,readSave()])');
  const tick=(label)=>{
    page.step();page.step();page.step();
    assert.equal(g('EQUIP_UI.failed'),false,label);
    assert.equal(el('equipStatic').hidden,true,label);
    assert.equal(g('!!EQUIP_UI.art'),true,label);
  };
  g("equipChange('chest','raw_chest')");tick('最初の変異鱗胸部の連続描画');
  assert(g('EQUIP_UI.art.model.layers.chest.some(l=>l.visible&&l.userData.variant==="raw")'));
  assert(g('EQUIP_UI.art.particles.some(s=>s?.visible)'));
  const armor=JSON.parse(g('JSON.stringify(Object.keys(G47))'));
  const weapons=JSON.parse(g('JSON.stringify(Object.keys(WEAPONS))'));
  for(const id of armor){
    g(`EQUIP_UI.trial=equipLive(); EQUIP_UI.trial.gear.equip={head:null,chest:null,legs:null,feet:null}; equipChange(G47[${JSON.stringify(id)}].slot,${JSON.stringify(id)})`);
    tick(id);
    assert.equal(g(`equipRead(equipDisplayState(),G47[${JSON.stringify(id)}].slot)`),id);
  }
  for(const set of ['basic','forest','tracker','blue','raw']){
    g(`for(const part of G47S) equipChange(part,${JSON.stringify(set)}+'_'+part)`);
    tick(set+' 一式');
  }
  g("equipChange('head','blue_head');equipChange('feet','work_feet');equipChange('legs',null)");
  tick('混成と解除');
  g('for(const id of Object.keys(WEAPONS)) prog.arms[id]=WEAPONS[id].maxDur');
  for(const id of [...weapons,null]){
    g(`equipChange('weapon',${JSON.stringify(id)})`);tick(String(id));
    assert.equal(g('EQUIP_UI.trial.weapon'),id);
    assert.equal(g('!!EQUIP_UI.art.weapon'),!!id);
  }
  // Fixture restored before checking trial isolation; only a later explicit commit may persist changes.
  g(`prog.arms=JSON.parse(${JSON.stringify(before)})[1]`);
  assert.equal(g('JSON.stringify([prog.gear,prog.arms,inv,P.weapon,P.hp,readSave()])'),before);
  g("equipChange('chest','raw_chest');equipChange('chest','raw_chest',true)");tick('正式装備');
  assert.equal(g('readSave().prog.gear.equip.chest'),'raw_chest');
  const art=g('EQUIP_UI.art');
  for(const mode of ['light','minimum','standard']){
    el('equipQuality').onchange({target:{value:mode}});tick(mode);
    g("equipSwitch('bag');equipSwitch('gear')");tick(mode+' 再表示');
    assert.equal(g('EQUIP_UI.art'),art);
  }
  const canvas=el('bagStage'), doc=canvas.ownerDocument;
  const emit=type=>canvas.dispatchEvent(new doc.defaultView.Event(type,{bubbles:true,cancelable:true}));
  emit('webglcontextlost');assert(g('EQUIP_UI.failed'));
  emit('webglcontextrestored');tick('WebGL復旧');
  console.log(`PASS 初回変異鱗の連続描画・全防具 ${armor.length} 種・全武器 ${weapons.length} 種・一式・混成・品質・再開・コンテキスト復旧`);
}
run().catch(error=>{console.error(error);process.exitCode=1;});
