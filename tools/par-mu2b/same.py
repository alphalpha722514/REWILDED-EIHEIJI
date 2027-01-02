#!/usr/bin/env python3
"""MU-2B：曲を替えても、ゲームの中身が変わらないか。基準版（CF-1-H-S の HTML）と、MU-2B の HTML を「今の曲・新しい曲・音楽なし」にした3通りを、同じ入力・時計・乱数で流し、全コマを比べる。
使い方：python3 -B tools/par-mu2b/same.py MU-2B.html 出力.json [--n=4（頁の組の数）] [--part=0/2] [--only=語,…] [--break=JS（検査の道具を試す時に足す物）]
比べる物：全部の骨（描かれた姿勢）・位置・向き・体力・スタミナ・停止・技の名前と時計・敵の位置と体力・命中・効果音の要求（順番と時刻）・武器。「新しい曲」では、本当に曲を鳴らし、見回り（選曲・読み取り）を試験の12コマごとに、コマの中で呼ぶ。
条件：CF-1-H の361条件（構え・歩き・走り・受付・更新速度・向き・壁と坂・敵・前後の技・向き直し）と、通常攻撃・歩き・走りの14条件に、起きて動く敵（猿3・イタチと猿・猿5）・斬り合いを足す"""
import asyncio, json, math, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent/'par-cf1hs')); A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict((a[2:].split('=', 1)+['1'])[:2] for a in sys.argv[1:] if a.startswith('--')); sys.argv = ['x', 'x', 'A', 'jump']
import check as K; S = K.S; C, L, ev = S.C, S.L, S.ev; J0 = L.K.J; ROOT = HERE.parents[1]
LIVE = {f'動く敵｜{n}・{w}': {'foes': f, 'awake': True, 'press': p, 'secs': 6, 'at': '開けた所', **x} for n, f in {'猿3': [['monkey', -40, 3.5], ['monkey', 0, 4], ['monkey', 40, 3.5]], 'イタチ2猿2': [['weasel', -60, 3], ['monkey', -20, 4], ['monkey', 20, 4], ['weasel', 60, 3]], '猿5': [['monkey', a, 4] for a in (-70, -35, 0, 35, 70)]}.items()
        for w, p, x in (('連打と強', [[.1+.27*i, 'H' if i % 4 == 3 else 'L'] for i in range(18)], {}), ('回避をはさむ', [[.2+.45*i, ['L', 'L', 'D', 'H'][i % 4]] for i in range(12)], {}), ('走りながら', [[.3+.5*i, ['L', 'H'][i % 2]] for i in range(10)], {'move': 'w', 'lead': 20}))}
ALL = {**K.ALL, **K.PLAIN, **LIVE}; MODES = ('old', 'auto', 'off')
# 見回りの前後で、主人公・敵・時刻・進行・持ち物などの値を全部写して比べ、その間に乱数（Math.random・FX_RNG）が呼ばれた回数も数える（試験台は1コマごとに乱数を決め直すので、結果の比較だけでは、乱数を使ったことが分からない）
TICK = """(()=>{ const a0=animatePlayer; let n=0; window.__tk=0; window.__rnd=0; window.__wrote=[]; const flat=o=>Object.entries(o).filter(([k,v])=>v===null||['number','string','boolean'].includes(typeof v)), snap=()=>JSON.stringify([flat(P),flat(S),flat(ev),prog,inv,zoneNow,bossActive,lightMode,flat(SZ),flat(TRUCK),flat(cam),[...keys],enemies.map(flat)]);
 const look=()=>{ const a=snap(), m=Math.random, f=typeof FX_RNG==='function'?FX_RNG:null; let c=0; Math.random=()=>{ c++; return m(); }; let wrap=false; try{ if(f){ FX_RNG=(...q)=>{ c++; return f(...q); }; wrap=true; } }catch(e){} try{ __mu2b.tick(); }finally{ Math.random=m; if(wrap) FX_RNG=f; } const b=snap(); __tk++; __rnd+=c; if(a!==b){ let i=0; while(a[i]===b[i]) i++; __wrote.push(a.slice(Math.max(0,i-60),i+40)+' → '+b.slice(Math.max(0,i-20),i+40)); } };
 animatePlayer=(...a)=>{ if(window.__tickIn&&++n%12===0) look(); return a0(...a); }; })();0"""
# 当てた回数で上がる熟練度（30回でスタミナ-2）・経験値・満腹・時刻・持ち物と食べ物の傷みは、試験を流した回数で変わるので、毎回そろえる（基準版と今回の版では、流す回数が違う）
GROW = ';{ for(const k in prog.mastery) prog.mastery[k]=0; prog.exp=0; prog.level=1; P.full=100; P.buffT=P.vegT=P.porridgeT=0; prog.f10.tod=360; if(!window.__keep) window.__keep=JSON.stringify([inv,prog.f7]); const k=JSON.parse(window.__keep); Object.assign(inv,k[0]); Object.assign(prog.f7,k[1]); } 0'
def pose():
    s = L.K.pose(); a = "setState(e,'stun'); e.stunT=1e6;"; assert s.count(a) == 1; return s.replace(a, "if(!sc.awake){ setState(e,'stun'); e.stunT=1e6; } else { setState(e,'chase'); e.cd=.3+i*.2; }")
def diff(a, b):
    m = C.same(a, b)
    if m: return m
    if a['after'] != b['after']: return '流した後の値 '+str([(i, {k: (u.get(k), v.get(k)) for k in {**u, **v} if u.get(k) != v.get(k)} if isinstance(u, dict) else (u, v)) for i, (u, v) in enumerate(zip(json.loads(a['after']), json.loads(b['after']))) if u != v])[:400]
    d = (0, '', None)
    for x, y in zip(a['R'], b['R']):
        if set(x['B']) != set(y['B']): return '骨の名前'
        for k, v in x['B'].items():
            e = max(abs(u-w) for u, w in zip(v, y['B'][k]))
            if e > d[0]: d = (round(e, 7), k, x['t'])
        if x['E'] != y['E']: return f"敵 {x['f']} {x['E']} / {y['E']}"[:200]
    return f'骨 {d}' if d[0] > 1e-5 else None
async def main():
    from playwright.async_api import async_playwright
    base = (ROOT/'previews/par-cf1hs/index.html').read_text(encoding='utf-8'); new = Path(A[0]).read_text(encoding='utf-8'); J = ALL
    if 'only' in O: J = {k: v for k, v in J.items() if any(w in k for w in O['only'].split(','))}
    if 'part' in O: i, m = map(int, O['part'].split('/')); J = {k: v for q, (k, v) in enumerate(J.items()) if q % m == i}
    N = int(O.get('n', 2)); names = list(J); bad = []; errs = []; heard = []; t0 = time.time(); frames = 0
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=[*J0.ARGS, '--autoplay-policy=no-user-gesture-required'], chromium_sandbox=False)
        async def page(html, name):
            ctx, p = await J0.lab.page(b, html.replace(*J0.TIE), name, clean=False); await ev(p, pose()+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, J0.SETUP); await ev(p, "__cf1.set('C');__cf1f.set('fix',{run:true});__ki20.set('B');__cf1h.set(true,__HS.new);0"); await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0'); await ev(p, '[P.x,P.z,P.facing]=[6379.828819327772,770.2253266375849,-2.10087240365107];0')
            for _ in range(40):
                at = json.loads(await ev(p, 'JSON.stringify(__pose.spots())'))
                if all(k in at for k in ('坂', '段差', '開けた所', '壁1', '壁2', '壁3')): break
                await p.wait_for_timeout(700)
            return ctx, p, at
        async def pair(k):
            nonlocal frames
            (c0, p0, at), (c1, p1, _) = await asyncio.gather(page(base, 'par-cf1hs'), page(new, 'par-mu2b')); await ev(p1, TICK)
            if 'break' in O: await ev(p1, O['break']+'\n;0')
            async def one(p, s):
                for _ in range(2): await ev(p, L.K.RESET+GROW); r = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(s)}))'))
                r['after'] = await ev(p, "JSON.stringify([prog.mastery,prog.exp,prog.level,+P.full.toFixed(6),+prog.f10.tod.toFixed(6),inv,stats.kills,P.hp,P.weapon,+P.dur.toFixed(6),zoneNow])"); return r
            for n in names[k::N]:
                sc = dict(J[n]); q = sc.get('at'); q = [*at[q]] if isinstance(q, str) else q
                if q is not None: sc['at'] = [q[0], q[1], (q[2] if len(q) > 2 and q[2] is not None else 0)+math.radians(sc.pop('dir', 0))]
                sc['press'] = [[round(x[0]+L.K.EPS, 5), *x[1:]] for x in sc['press']]; sc['secs'] = sc.get('secs', 1.6)+.0043
                if sc.get('stopAt') is not None: sc['stopAt'] += L.K.EPS
                r0 = await one(p0, sc); r1 = await one(p0, sc); frames += len(r0['R']); noise = diff(r0, r1)
                if noise: bad.append([n, '基準版どうしでも揺れる', noise])
                for m in MODES:
                    await ev(p1, f"window.__tickIn=false;if(__mu2b.C.mode!=='{m}') __mu2b.choose('{m}');0")
                    if m == 'auto':
                        for _ in range(60):
                            s = json.loads(await ev(p1, 'JSON.stringify(__mu2b.state())'))
                            if s['lead']: break
                            await p1.wait_for_timeout(100)
                        heard.append(s['lead']); await ev(p1, 'window.__tickIn=true;0')
                    d = diff(r0, await one(p1, sc))
                    if d: bad.append([n, m, d]); print('違う', n, m, d, flush=True)
            tk = await ev(p1, '__tk'); br = await ev(p1, '__mu2b.state().broken'); w = json.loads(await ev(p1, 'JSON.stringify([__rnd,__wrote.length,__wrote.slice(0,2)])'))
            if w[0] or w[1]: bad.append(['見回りそのもの', 'auto', f'乱数 {w[0]}回・値を変えた {w[1]}回 {w[2]}'[:400]]); print('違う 1 見回りが乱数を使う・値を変える', w, flush=True)
            errs.extend([x for x in p0.errs+p1.errs]+([br] if br else [])); await c0.close(); await c1.close(); return tk
        tk = await asyncio.gather(*[pair(k) for k in range(N)]); await b.close()
    Path(A[1]).write_text(json.dumps(dict(条件=len(names), 違う=bad, 例外=errs, 見回り=tk, 鳴っていた曲={str(x): heard.count(x) for x in set(heard)}), ensure_ascii=False)); print('条件', len(names), '×3通り・基準版のコマ', frames, '違う', len(bad), bad[:3], '例外', errs[:2], '見回り', tk, '鳴っていた曲', {str(x): heard.count(x) for x in set(heard)}, '秒', round(time.time()-t0))
asyncio.run(main())
