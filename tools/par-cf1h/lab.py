"""CF-1-H の試験台：CF-1-F の試遊版（足設定②）に、KI-20R の部品と強攻撃の部品を足して、同じ入力を版ごとに流す。入力は本物のキーとマウス。版の名前：old＝今の強攻撃、new＝作り直し（+ が付くと KI-20R も入れる）"""
import asyncio, json, math, sys
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; ARGV = sys.argv; sys.argv = ['x', 'x', 'x']
import importlib.util
sp = importlib.util.spec_from_file_location('kilab', HERE.parent/'par-ki20r'/'lab.py'); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K); sys.argv = ARGV; ev = K.ev; ROOT = K.ROOT
HEAVY = (HERE/'heavy.js').read_text(encoding='utf-8'); TABLE = (HERE/'table.js').read_text(encoding='utf-8')
MC = (ROOT/'tools/qa/mesh-check.js').read_text(encoding='utf-8')+"\n;{ const f=window.__meshCheck; window.__mcGet=()=>{ const a=P.atk, h=window.__cf1h?.state(); if(!(a&&/^NH/.test(a.id))&&!h) return null; const o=f(), r={}; for(const k in o) if(o[k]&&typeof o[k]==='object'&&o[k].d>0) r[k]=o[k].d; return r; }; }"
def parts(heavy=HEAVY, table=TABLE, step=K.STEP, mesh=False): return step+'\n;'+(MC+'\n;' if mesh else '')+heavy+'\n;__cf1h.set(false,'+table+');0'
P0 = K.pose
SOLE = """  // 靴・すね（膝を含む）の、地面からの一番低い所（描いた面の点から測る）
  const soleOf=(()=>{ let S=null; const v=new THREE.Vector3(); return ()=>{ const sk=pm.skin; if(!S||S.sk!==sk){ const g=sk.geometry.attributes, I=g.skinIndex.array, W=g.skinWeight.array, n=g.position.count; S={sk,f:[[],[],[],[]]}; const B={11:0,14:1,10:2,13:3}; for(let i=0;i<n;i++){ let b=0,w=-1; for(let k=0;k<4;k++) if(W[i*4+k]>w){ w=W[i*4+k]; b=I[i*4+k]; } if(b in B) S.f[B[b]].push(i); } } return S.f.map(L=>{ let m=9; for(const i of L){ v.fromBufferAttribute(sk.geometry.attributes.position,i); sk.boneTransform(i,v); v.applyMatrix4(sk.matrixWorld); m=Math.min(m,v.y-groundH(v.x,v.z)); } return +m.toFixed(3); }); }; })();
"""
# turn＝[秒, 度]：その時刻に、今の向きから何度回した方へ移動キーを倒す（次の技が、その向きへ出る）。S＝持ち替え直後の切り替え技（持ち替えが成り立った状態だけ用意して、左クリック）
# 急な坂（傾き 0.33〜0.48。前へ 1.6m・後ろへ 0.8m が同じくらいの傾きで続き、じゃまな物が無い所）。独立審査の3回目で、急な上り坂だけで出る不具合が見つかったので足した
STEEP = """
;(()=>{ const S0=__pose.spots; let K=null; __pose.spots=()=>{ const O=S0(); if(!K||!K['急な上り']){ K={}; const keep=[P.x,P.z,P.facing], [hx,hz]=keep, G=(x,z)=>{ const e=.5; return [(groundH(x+e,z)-groundH(x-e,z))/(2*e),(groundH(x,z+e)-groundH(x,z-e))/(2*e)]; };
  for(const [n,t] of [['急な上り',0],['急な下り',Math.PI],['急な横',Math.PI/2]]) for(let r=6;r<260&&!K[n];r+=2) for(let k=0;k<40&&!K[n];k++){ const b=k*Math.PI/20, x=hx+Math.sin(b)*r, z=hz+Math.cos(b)*r, [gx,gz]=G(x,z), m=Math.hypot(gx,gz); if(m<.33||m>.48) continue; const a=Math.atan2(gx,gz)+t; let ok=true; for(let d=-.8;d<=1.61;d+=.4){ const px=x+Math.sin(a)*d, pz=z+Math.cos(a)*d, [ax,az]=G(px,pz), q=Math.hypot(ax,az); P.x=px; P.z=pz; resolve(P,false); if(Math.hypot(P.x-px,P.z-pz)>.01||q<.26||q>.56){ ok=false; break; } } if(ok) K[n]=[+x.toFixed(2),+z.toFixed(2),a]; }
  [P.x,P.z,P.facing]=keep; } return {...O,...K}; }; })()"""
def pose(): return P0().replace('  const press={X:', '  const press={S:()=>{ P.swT=S.time+.3; P.swCD=0; press.L(); },X:').replace('if(sc.stopAt!=null&&', 'if(sc.turn&&(t-t0)/1000>=sc.turn[0]){ setCam(P.facing+sc.turn[1]*Math.PI/180); key("w",true); sc.turnOff=(t-t0)/1000+(sc.turn[2]||.45); sc.turn=null; } if(sc.turnOff&&(t-t0)/1000>=sc.turnOff){ key("w",false); sc.turnOff=0; } if(sc.stopAt!=null&&').replace('  let home=null; const DEG=Math.PI/180;', SOLE+'  let home=null; const DEG=Math.PI/180;').replace('R.push({...foot(),', "R.push({...foot(),gy:+gy.toFixed(4),so:/^NH/.test(P.atk?.id||'')||window.__cf1h?.state()?soleOf():null,h:window.__cf1h?.state()||null,nv:N.length,mc:window.__mcGet?.()??null,")+STEEP
K.pose = pose
SET = lambda m: f"__ki20.set('{'B' if m.endswith('+') else 'off'}');__cf1h.set({'true' if m.startswith('new') else 'false'});0"
async def run(jobs, modes, par=3, js=None, reduce=None, each=None):
    from playwright.async_api import async_playwright
    names = list(jobs); out = {}; errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=K.J.ARGS, chromium_sandbox=False)
        async def one(k):
            ctx, p, spots = await K.open_page(b, js or parts())
            for n in names[k::par]:
                sc = dict(jobs[n]); at = sc.get('at')
                if isinstance(at, str): at = [*spots[at]]
                if at is not None: sc['at'] = [at[0], at[1], (at[2] if len(at) > 2 and at[2] is not None else 0)+math.radians(sc.pop('dir', 0))]
                else: sc.pop('dir', None)
                sc['press'] = [[round(x[0]+K.EPS, 5), *x[1:]] for x in sc['press']]; sc.update({'stopAt': sc['stopAt']+K.EPS} if sc.get('stopAt') is not None else {}); r = {}  # コマの境目ちょうどを避ける
                for m in modes:
                    await ev(p, K.RESET); await ev(p, 'if(prog.mastery) for(const k in prog.mastery) prog.mastery[k]=0; 0'); await ev(p, SET(m))  # 熟練度（当てた数で、スタミナの減りが変わる）も毎回そろえる
                    r[m] = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(sc)}))'))
                out[n] = reduce(n, sc, r) if reduce else r
            errs.extend(p.errs); await ctx.close()
        await asyncio.gather(*[one(k) for k in range(min(par, len(names)))]); await b.close()
    return {n: out[n] for n in names if n in out}, errs
