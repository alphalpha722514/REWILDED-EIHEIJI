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
def pose(): return P0().replace('R.push({...foot(),', 'R.push({...foot(),gy:+gy.toFixed(4),h:window.__cf1h?.state()||null,nv:N.length,mc:window.__mcGet?.()??null,')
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
                r = {}
                for m in modes: await ev(p, SET(m)); r[m] = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(sc)}))'))
                out[n] = reduce(n, sc, r) if reduce else r
            errs.extend(p.errs); await ctx.close()
        await asyncio.gather(*[one(k) for k in range(min(par, len(names)))]); await b.close()
    return {n: out[n] for n in names if n in out}, errs
