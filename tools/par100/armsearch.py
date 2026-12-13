#!/usr/bin/env python3
"""F1 の空いた手（体の左）の主要ポーズを、肩・肘・手首の関節の角度で一体に探す（2026-12-13、QA 専用。本編に入れない）。
使い方：source tools/qa/setup.sh; python3 tools/par100/armsearch.py <作業ツリー> <出力の JSON> [KEYS_JSON]
- 独立検証版の決闘の場所で、F1（PAR_BODYE.v=2・armIK=false）の1段目を構えから正面 1.9m のサルへ振り、攻撃の時計が各主要ポーズの時刻に来た所で止める。
- その姿勢の上で、空いた腕の表示の骨（armR・foreR・handR）だけを候補の角度に置き換え、表示の面の貫通（mesh-check.js：上腕・前腕と胴・頭、腕どうし、刃・鞘と腕）と、
  手首の位置（左肩から、攻撃を始めた向きの座標）・肘の曲げ・胴の外へ出る量（後ろのカメラから見えるか）を測って点数をつける。乱数で広く探してから、良い所の周りを細かく探す。
- 点数：目標の手首の位置との差 ×3 ＋ 肘の曲げの差 ×0.5（rad）＋ 1.2cm を超える貫通 ×100 ＋ 胴の外へ出る量の不足 ×2 ＋ 前の主要ポーズとの関節の角度の差 ×0.002（度。つながり）。
"""
import asyncio, json, os, sys, random
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright
ROOT = Path(sys.argv[1]).resolve(); OUTJ = Path(sys.argv[2])
cap = (ROOT / 'tools/qa/pose-capture.py').read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]
MESH = (ROOT / 'tools/qa/mesh-check.js').read_text(encoding='utf-8')
# 主要ポーズの時刻と目標（手首：左肩から 体の左・上・前 m。肘：前腕の曲げ 度（負＝曲げる）。役割）
GOALS = [
 (.090, [.33, -.20, .36], -30, .36, '振りかぶり：斜め左前（的の方）へ低めに伸ばす。鉈の手より低い。後ろのカメラから胴の外に見える'),
 (.120, [.34, -.17, .37], -30, .36, '溜め：的を指したまま'),
 (.135, [.27, -.24, .26], -55, .22, '溜めから引き込みへ（補間の途中の貫通を避ける中割り）'),
 (.150, [.27, -.30, .04], -85, .20, '引き込み：肘で後ろへ'),
 (.175, [.33, -.24, -.05], -80, .25, '引き込みから振り抜きへ（中割り）'),
 (.200, [.38, -.16, -.12], -65, .30, '振り抜き：左後ろへ開く（肘は曲げる）'),
 (.260, [.40, -.14, -.15], -60, .30, '行き過ぎから戻り'),
 (.360, [.37, -.24, -.10], -60, .28, '残心：肘を曲げたまま下げる'),
 (.480, [.30, -.38, .00], -45, .25, '構えへ戻る途中'),
]
GO = r"""((tk)=>{ const st=(n,dt)=>{ for(let i=0;i<n;i++) f11Sim(dt); };
  const base=window.__base||(window.__base=[P.x,P.z]);
  PAR.on=true; PAR.n1=true; PAR_BODYE.on=true; PAR_BODYE.v=2; PAR_BODYE.fx=false; PAR_BODYE.fx2=false; PAR_BODYE.armIK=false; PAR_HITE.on=false;
  joy.id=null; P.atk=null; P.buffer=null; P.dodge=null; P.st=STAM.max; P.lvx48=0; P.lvz48=0; P.lastMv=null; P.lastMvEnd=-9; S.hitstop=0;
  P.x=base[0]; P.z=base[1]; P.facing=Math.PI*.5; setCam(P.facing); const e=window.__foe; setState(e,'stun'); e.stunT=99; e.hp=e.maxHp;
  e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; e.rot=P.facing+Math.PI; S.time=100; P.walk=0; pm.par93=null; pm.motion47=null; st(90,1/60);
  tryAttack('light',P.facing); let n=0; while(P.atk&&P.atk.t<tk-1e-6&&n<400){ st(1,1/240); n++; }
  window.__sf=P.facing; window.__sq={arm:pm.armR.quaternion.clone(),fore:pm.armR.userData.fore.quaternion.clone(),hand:pm.armR.userData.hand.quaternion.clone()};
  return {t:P.atk?+P.atk.t.toFixed(4):null}; })"""
EVAL = r"""((cs)=>{ const D=Math.PI/180, sf=Math.sin(window.__sf), cf=Math.cos(window.__sf), A=pm.armR, F=A.userData.fore, H=A.userData.hand, out=[];
  const toP=v=>[v.x*cf-v.z*sf,v.y,v.x*sf+v.z*cf], wv=o=>o.getWorldPosition(new THREE.Vector3());
  for(const c of cs){ A.quaternion.setFromEuler(new THREE.Euler(c[0]*D,c[1]*D,c[2]*D,'XYZ')); F.quaternion.setFromEuler(new THREE.Euler(c[3]*D,0,0,'XYZ'));
    H.quaternion.copy(window.__sq.hand).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(c[4]*D,0,0))); pm.g.updateMatrixWorld(true);
    const m=window.__meshCheck(); const pen=Math.max(...['upR_torso','loR_torso','armR_head','arms_cross','sheath_arms','blade_arms','loR_legs'].map(k=>(m[k]&&m[k].d)||0));
    const sh=wv(A), wr=wv(H), ch=wv(pm.chest), wl=wv(pm.armL.userData.hand); const rel=toP(wr.clone().sub(sh)), lat=toP(wr.clone().sub(ch))[0];
    out.push({c,pen:+pen.toFixed(3),rel:rel.map(x=>+x.toFixed(3)),lat:+lat.toFixed(3),dy:+(wl.y-wr.y).toFixed(3),parts:Object.fromEntries(['upR_torso','loR_torso','armR_head','arms_cross','sheath_arms','blade_arms'].map(k=>[k,(m[k]&&m[k].d)||0]))}); }
  A.quaternion.copy(window.__sq.arm); F.quaternion.copy(window.__sq.fore); H.quaternion.copy(window.__sq.hand); pm.g.updateMatrixWorld(true); return out; })"""

PREV = [None]
def score(r, goal, el, lat):
    d = sum((a - b) ** 2 for a, b in zip(r['rel'], goal)) ** .5
    cont = 0 if PREV[0] is None else .002 * sum(abs(a - b) for a, b in zip(r['c'][:4], PREV[0][:4]))  # つながり：前の主要ポーズの関節の角度から離れすぎない（同じ向きの別の角度の表し方へ跳ばない）
    return 3 * d + .5 * abs(r['c'][3] - el) * 3.14159 / 180 + 100 * max(0, r['pen'] - .012) + 2 * max(0, lat - abs(r['lat'])) + cont

async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()
    async def route(request):
        url = urlsplit(request.request.url)
        if url.path.endswith('/three.min.js'): return await request.fulfill(body=three, content_type='application/javascript')
        if url.netloc != 'game.local': return await request.abort()
        file = (ROOT / url.path.lstrip('/')).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file(): return await request.fulfill(status=404, body='')
        if file.suffix == '.html':
            html = file.read_text(encoding='utf-8'); anchor = 'function updateNPCs(dt){'
            return await request.fulfill(body=html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor), content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))
    ev = lambda pg, s: pg.evaluate('(s)=>window.__ev(s)', s)
    rnd = random.Random(7); R = {'keys': [], 'detail': []}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 960, 'height': 540}); await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(1800000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=600000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await ev(page, "$('shopCheckCase').value='duel1'; 0"); await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0"); await ev(page, SETUP); await ev(page, MESH + '; 0')
        prev = None
        only = [float(x) for x in os.environ['ARM_ONLY'].split(',')] if os.environ.get('ARM_ONLY') else None  # 2026-12-13：一部の主要ポーズだけ探す
        for tk, goal, el, lat, role in GOALS:
            if only and not any(abs(tk - o) < 1e-6 for o in only): continue
            t = await ev(page, f"({GO})({tk})")
            cands = [[rnd.uniform(-115, 70), rnd.uniform(-60, 45), rnd.uniform(5, 115), rnd.uniform(-115, -10), rnd.uniform(-30, 35)] for _ in range(700)]
            if prev: cands += [[p + rnd.gauss(0, 12) for p in prev] for _ in range(200)]  # 前の主要ポーズの近く（つながり）
            res = []
            for i in range(0, len(cands), 50): res += await ev(page, f"({EVAL})({json.dumps(cands[i:i+50])})")
            res.sort(key=lambda r: score(r, goal, el, lat)); best = res[0]
            for sd in (10, 5, 2.5):
                cands = [[p + rnd.gauss(0, sd) for p in best['c']] for _ in range(150)]
                res2 = []
                for i in range(0, len(cands), 50): res2 += await ev(page, f"({EVAL})({json.dumps(cands[i:i+50])})")
                res2.append(best); res2.sort(key=lambda r: score(r, goal, el, lat)); best = res2[0]
            best['score'] = round(score(best, goal, el, lat), 4); best['t'] = tk; best['role'] = role; best['goal'] = goal
            R['detail'].append(best); R['keys'].append([tk, [round(x, 1) for x in best['c']]]); prev = best['c']; PREV[0] = best['c']
            print('[armsearch]', tk, json.dumps(best, ensure_ascii=False), flush=True)
        await b.close()
    OUTJ.write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
asyncio.run(main())
