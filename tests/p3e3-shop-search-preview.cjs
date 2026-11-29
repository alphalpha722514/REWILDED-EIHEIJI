const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vm = require('node:vm');
const {execFileSync} = require('node:child_process');
const temp = fs.mkdtempSync(path.join(os.tmpdir(),'e3b-check-'));
const root = path.resolve(__dirname,'..');
const forbidden = [
  'eiheiji_vs_beasts_v010','REWILDED_EIHEIJI_SETTINGS','eiheiji_weatherEffects','eiheiji_shadow',
  'eiheiji_perf','eiheiji_camPitch','eiheiji_aimMode','eiheiji_detail','__t',
  'eiheiji_vs_beasts_p3e3farm','eiheiji_p3e3f_camPitch','eiheiji_p3e3shop_save','eiheiji_p3e3shop_perf',
];
function build(variant) {
  const out = path.join(temp,variant+'.html');
  execFileSync('python3',['tools/build-p3e3-shop-preview.py','--variant',variant,'--out',out],{cwd:root,stdio:'inherit'});
  return fs.readFileSync(out,'utf8');
}
function verify(html, variant, prefix) {
  const scripts = [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)]
    .filter(([,attrs])=>!/\bsrc\s*=|type=["']application\/json/.test(attrs));
  for(const [,,js] of scripts) new vm.Script(js);
  assert(html.includes("const SAVE_KEY='"+prefix+"save'"));
  assert(html.includes('ブラウザー未検証'));
  const keys = new Map();
  class Storage {
    getItem(k){return keys.get(k)??null;}
    setItem(k,v){keys.set(k,v);}
    removeItem(k){keys.delete(k);}
    clear(){keys.clear();}
  }
  const privateKeys = ['save','sound','weatherEffects','shadow','perf','aimMode','detail','camPitch','probe'];
  const blocked = forbidden.concat(privateKeys.map(k=>(variant==='search'?'eiheiji_p3e3check_':'eiheiji_p3e3search_')+k));
  const storage = new Storage();
  for(const key of blocked) storage.setItem(key, 'original');
  vm.runInNewContext(scripts[0][2],{Storage});
  for(const key of blocked){
    assert.equal(storage.getItem(key),null);
    storage.setItem(key,'replaced'); storage.removeItem(key);
  }
  storage.clear();
  for(const key of blocked) assert.equal(keys.get(key),'original');
  for(const key of privateKeys){
    storage.setItem(prefix+key,'isolated');
    assert.equal(storage.getItem(prefix+key),'isolated');
    storage.removeItem(prefix+key);
    assert.equal(storage.getItem(prefix+key),null);
  }
  assert.equal(html.includes('function shopPreviewCheckStart'),variant==='check');
  for(const id of ['new','notice','hallKey','beforeComplete','complete','snacks','full','legacy']){
    assert.equal(html.includes('value="'+id+'"')&&html.includes('id="shopCheckCase"'),variant==='check');
  }
}
try {
  const normal = build('search'), check = build('check');
  verify(normal,'search','eiheiji_p3e3search_');
  verify(check,'check','eiheiji_p3e3check_');
  for(const key of ['cabbageSeed','carrotSeed','family','farmTools','fertilizer','oldSnacks','preservedFood','seed','supplies']){
    const data=fs.readFileSync(path.join(root,'assets/shop',key+'.webp'));
    assert.equal(data.subarray(8,12).toString(),'WEBP');
  }
  console.log('PASS: E3-3b通常版・検証版の構文と保存分離、検証ケース、画像9点');
} finally {
  fs.rmSync(temp,{recursive:true,force:true});
}
