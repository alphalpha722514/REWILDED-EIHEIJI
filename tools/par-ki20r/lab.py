"""KI-20R の試験台：CF-1-F の試遊版をそのまま開き、修正の部品 step.js を足して、同じ入力を「切」と「直した版」で流す。1つの画面の中で切り替えるので、比べる条件はすべて同じになる。
入力は本物のキーとマウス（tools/par-cf1f/pose.js）。足の位置・IK の残り・体の取り残しは、描いた瞬間の骨から測る。"""
import asyncio, importlib.util, json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ARGV = sys.argv; sys.argv = ['x', 'x', 'x']
sp = importlib.util.spec_from_file_location('judge', HERE.parent/'par-cf1f'/'judge.py'); J = importlib.util.module_from_spec(sp); sp.loader.exec_module(J); sys.argv = ARGV; ev = J.ev; ROOT = J.ROOT
PAGE = ROOT/'previews/par-cf1f/index.html'; STEP = (HERE/'step.js').read_text(encoding='utf-8')

def pose():
    s = J.POSE
    def r(a, b):
        nonlocal s; assert s.count(a) == 1, (s.count(a), a[:60]); s = s.replace(a, b)
    r("if(sc.move) key(sc.move,true); for(let i=0;i<(sc.lead??40);i++) step2(i);", "if(sc.move) for(const c of sc.move) key(c,true); let mv=sc.move; for(let i=0;i<(sc.lead??40);i++){ if(sc.turn&&i===sc.turn[0]){ for(const c of mv) key(c,false); mv=sc.turn[1]; for(const c of mv) key(c,true); } if(sc.runAt!=null&&i===sc.runAt) window.dispatchEvent(new KeyboardEvent('keyup',{key:'Shift',code:'ShiftLeft',bubbles:true})); step2(i); }")
    r("key(sc.move,false); sc.stopAt=null;", "for(const c of mv) key(c,false); sc.stopAt=null;")
    r("if(sc.move) key(sc.move,false); if(sc.walk)", "if(sc.move) for(const c of ['w','a','s','d']) key(c,false); if(sc.walk)")
    r("R.push({f:t,", "R.push({...foot(),f:t,")
    r("C:()=>{ P.ctrT=1.2;", "W:()=>{ for(const c of ['w','d']) key(c,true); },C:()=>{ P.ctrT=1.2;")  # W＝止まっている所から、右前へ走り出す（キーを押したまま）。先頭に足すと、強攻撃の試験台（par-cf1h/lab.py）が足す S（切り替え技）の目印が消えるので、ここに置く
    r("  let home=null; const DEG=Math.PI/180;", """  // 足の目標（つま先・向き・かかとの上げ）から決まる足首の位置。本編の nataLegIK と同じ（坂の前後・左右の傾きも）
  const ankleOf=f=>{ const c=pm.root.scale.y, h=.20*c, p=Math.atan2(groundH(f.toe.x-h*Math.sin(f.yaw),f.toe.z-h*Math.cos(f.yaw))-groundH(f.toe.x,f.toe.z),h)+(f.roll||0), dx=.09*Math.cos(f.yaw), dz=-.09*Math.sin(f.yaw), k=Math.atan2((groundH(f.toe.x+dx,f.toe.z+dz)-groundH(f.toe.x-dx,f.toe.z-dz))*Math.cos(p),.18), q=new THREE.Quaternion().setFromAxisAngle(V(0,1,0),f.yaw).multiply(new THREE.Quaternion().setFromAxisAngle(V(1,0,0),p)).multiply(new THREE.Quaternion().setFromAxisAngle(V(0,0,1),k)); return V(0,-.075,.14).multiplyScalar(c).applyQuaternion(q).negate().add(f.toe); };
  // 足：つま先の目標（世界）・地面からの高さ・描かれたつま先との差（IK の残り。足首を回して戻している間の足は、つま先ではなく足首の位置で見る）・腰を押し戻した量・直した量
  function foot(){ const s=pm.par93; if(!s||s.feet.length!==2) return {ft:null}; return {ft:s.feet.map((f,i)=>{ const b=pm.legs[i].userData.shin.children[0], v=b.localToWorld(V(0,-.075,.14)); return [+f.toe.x.toFixed(5),+f.toe.z.toFixed(5),+(f.toe.y-groundH(f.toe.x,f.toe.z)-.016).toFixed(5),+((s.kiOver&&s.kiOver.a===P.atk&&s.kiOver[i]===true)?b.getWorldPosition(V()).distanceTo(ankleOf(f)):v.distanceTo(f.toe)).toFixed(5),+(angDiff(P.facing,f.yaw)*180/Math.PI).toFixed(1),+v.x.toFixed(5),+v.z.toFixed(5),+(v.y-groundH(v.x,v.z)).toFixed(5)]; }),cs:+(s.cutShiftZ||0).toFixed(4),rf:!!s.run?.feet,ph:s.run?.feet?+s.run.phase.toFixed(4):null,rw:s.run?+s.run.w.toFixed(3):null,ki:s.b97?.kiInfo||null}; }
  let home=null; const DEG=Math.PI/180;""")
    return s

async def open_page(b, step=STEP):
    html = PAGE.read_text(encoding='utf-8'); assert html.count(J.TIE[0]) == 1; ctx, p = await J.lab.page(b, html.replace(*J.TIE), 'par-cf1', clean=False)
    await ev(p, step+'\n;0'); await ev(p, pose()+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, J.SETUP); await ev(p, "window.__cf1?.set('A');window.__cf1f?.set('fix',{run:true});0"); await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0')
    await ev(p, '[P.x,P.z,P.facing]=[6379.828819327772,770.2253266375849,-2.10087240365107];0')  # 場所は、今いる所から探す。まれに（計算機が混んだ時）始めの位置がずれて、別の場所になる・見つからない事があったので、いつもの位置に固定する
    for _ in range(40):  # 始めた直後は、まだ置かれていない物があり、段差や坂が見つからない事がある
        spots = json.loads(await ev(p, 'JSON.stringify(__pose.spots())'))
        if all(k in spots for k in ('坂', '段差', '開けた所', '壁1', '壁2', '壁3')): break
        await p.wait_for_timeout(700)
    return ctx, p, spots

# 条件ごとに、前の条件の名残（キー・速さ・技・走りの位相・カメラ）を消す。消さないと、流す順番で行の値が変わる（独立審査で見つかった）
EPS = .0037
RESET = "{ for(const k of [...keys]) keys.delete(k); if(P.atk) endAttack(P.atk); Object.assign(P,{atk:null,dodge:null,stagger:0,buffer:null,lastMv:null,lastMvEnd:-9,swT:0,ctrT:0,lvx48:0,lvz48:0,walk:0,st:P.maxSt||100,hp:P.maxHp,kx:0,kz:0}); S.hitstop=0; if(pm.par93){ parLeave(pm.par93); pm.par93=null; } if(pm.anatomy48?.w) pm.anatomy48.w={}; } 0"
async def run(jobs, modes, par=4, step=STEP, reduce=None):
    """jobs＝{名前: 条件}。返す物＝{名前: {mode: 記録}}（reduce を渡すと、条件ごとに縮めた物）"""
    from playwright.async_api import async_playwright
    names = list(jobs); out = {}; errs = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=J.ARGS, chromium_sandbox=False)
        async def one(k):
            ctx, p, spots = await open_page(b, step)
            for n in names[k::par]:
                sc = dict(jobs[n]); at = sc.get('at')
                if isinstance(at, str): at = [*spots[at]]
                if at is not None: sc['at'] = [at[0], at[1], (at[2] if len(at) > 2 and at[2] is not None else 0) + math.radians(sc.pop('dir', 0))]
                else: sc.pop('dir', None)
                # 押す・離す時刻を、コマの境目ちょうどから少しずらす（ちょうどだと、時計の丸めで1コマ前後し、流す順番で行の値が変わった）
                sc['press'] = [[round(x[0]+EPS, 5), *x[1:]] for x in sc['press']]; sc.update({'stopAt': sc['stopAt']+EPS} if sc.get('stopAt') is not None else {}); r = {}
                for m in modes: await ev(p, RESET); await ev(p, f"__ki20.set('{'off' if m.startswith('off') else m}');0"); r[m] = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(sc)}))'))
                out[n] = reduce(n, sc, r) if reduce else r
            errs.extend(p.errs); await ctx.close()
        await asyncio.gather(*[one(k) for k in range(par)]); await b.close()
    return {n: out[n] for n in names}, errs
