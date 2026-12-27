#!/usr/bin/env python3
"""AR-7-F：正しい描画の基準を、測定済みの動き（AR-7 で検査した部品と表）から作る。測定用の本編（tools/par-ar7/play.py）を 1/60 秒ずつ進めて描き、描いた瞬間の手・刃先・頭の位置を記録する。
基準：第三段 旧・Y・Z、第一段（採用済み F2）、第二段（D）、歩き・走り（PA-R）。比べる相手：最初の鉈（nata1）を持った時の第一段〜第三段・歩き・走り。
使い方：python3 -B tools/par-ar7f/refs.py docs/par/ar7f/refs.json"""
import asyncio, json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent/'par-ar7')); from play import *
OPT = {'hand': {'torso': .12, 'arm': .1, 'head': .08, 'free': .12}, 'ki15': 'ar6', 'ki18': 'fix', 'next': 'all'}


PRESS.update(n1=[], n2=[['N1', .10]])  # 第一段だけ・第二段までで止めた時（次の攻撃で途中から切れない基準）
PR = ('late', 'normal', 'early', 'n1', 'n2')


async def one(b, name, tab, weapon):
    async with game(b, 'refs', 'pc', note='AR-7-F '+name, extra=('tools/par-ar7f/probe.js',), scenario={'distance': 1.9, 'targetX': 0, 'follow': False}) as page:
        await page.evaluate('t=>{window.__ar7Table=t}', table(ROOT/f'docs/par/ar7/{tab}.table.json.gz') if tab else None); await ev(page, f'__ar7Live.set(window.__ar7Table,{json.dumps(OPT if tab else {})});0')
        if weapon != 'nata2': await ev(page, f"prog.arms['{weapon}']=WEAPONS['{weapon}'].maxDur; equipArm('{weapon}'); for(let i=0;i<40;i++) __ar7Stage.tick(); 0")
        await ev(page, '__draw.blank(true);0'); out = {}
        for press in PR:
            n = await ev(page, '__draw.n()'); await ev(page, f"__ar7Stage.begin({json.dumps(PRESS[press])}); for(let i=0;i<125;i++){{ __ar7Stage.step(); renderer.render(scene,camera); }} 0"); out[press] = json.loads(await ev(page, f'JSON.stringify(__draw.rows({n}))'))
        for nm, mag in (('walk', .45), ('run', 1), ('cwalk', .45), ('crun', 1)):  # cwalk・crun＝敵が近い時の警戒の歩き・走り
            n = await ev(page, '__draw.n()'); await ev(page, f"(()=>{{ for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); const F=P.facing, near={str(nm[0] == 'c').lower()}, foe=near?spawnEnemy('monkey',P.x-Math.sin(F)*3,P.z-Math.cos(F)*3,'duel',{{aggro:true}}):null; if(foe){{ foe.hp=foe.maxHp=9999; setState(foe,'stun'); foe.stunT=1e6; }} const k=inputWorld; inputWorld=()=>({{x:Math.sin(F),z:Math.cos(F),mag:{mag}}}); for(let i=0;i<150;i++){{ P.st=100; if(foe){{ foe.x=P.x-Math.sin(F)*3; foe.z=P.z-Math.cos(F)*3; }} f11Sim(1/60); __ar7Camera(1/60); if(i>40) renderer.render(scene,camera); }} inputWorld=k; for(let i=0;i<40;i++) f11Sim(1/60); }})();0"); out[nm] = json.loads(await ev(page, f'JSON.stringify(__draw.rows({n}))'))
        # f1・f2＝敵が近くにいない時（構えていない姿勢）から出した第一段・第二段。始まりの姿勢が違うので、体と手が約10cm 違う（本編の作り）
        await ev(page, 'for(const e of enemies.slice()) if(!e.removed) removeEnemy(e);0')
        for nm, k2 in (('f1', 0), ('f2', 18)):
            n = await ev(page, '__draw.n()'); await ev(page, f"(()=>{{ for(const e of enemies.slice()) if(!e.removed) removeEnemy(e); for(let i=0;i<150;i++) f11Sim(1/60); tryAttack('light',null); for(let i=0;i<70;i++){{ if({k2}&&i==={k2}) tryAttack('light',null); f11Sim(1/60); __ar7Camera(1/60); renderer.render(scene,camera); }} }})();0"); out[nm] = json.loads(await ev(page, f'JSON.stringify(__draw.rows({n}))'))
        return name, out


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); r = dict(await asyncio.gather(*[one(b, *x) for x in (('old', None, 'nata2'), ('Y', 'Y', 'nata2'), ('Z', 'Z', 'nata2'), ('nata1', None, 'nata1'))])); await b.close()
    curve = lambda rows, i: [{k: x[k] for k in ('t', 'tip', 'rh', 'lh', 'hd', 'slf', 'sla')} for x in rows if x['id'] == i]
    ref = {'about': '描いた瞬間の、主人公から見た位置［体の左＋, 高さ, 前＋］（m）。rh＝体の右手、lh＝左手、tip＝鉈の先、hd＝頭', 'attack': {n: {p: {i: curve(v[p], i) for i in ('N1', 'N2', 'N3')} for p in (*PR, 'f1', 'f2')} for n, v in r.items()}, 'move': {n: {m: [{k: x[k] for k in ('tip', 'rh', 'lh', 'hd', 'sp')} for x in v[m] if not x['id']] for m in ('walk', 'run', 'cwalk', 'crun')} for n, v in r.items() if n in ('old', 'nata1')}}
    Path(sys.argv[1]).write_text(json.dumps(ref, ensure_ascii=False, separators=(',', ':'))); d = lambda a, b: sum((x-y)**2 for x, y in zip(a, b))**.5
    A = ref['attack']; at = lambda n, p, i, t: min(A[n][p][i], key=lambda x: abs(x['t']-t))
    for i, ts in (('N1', (.1, .1667, .25)), ('N2', (.1, .1667, .3)), ('N3', (.1333, .2, .25, .3))):
        for t in ts: print(i, t, {n: at(n, 'late', i, t)['tip'] for n in A}, 'Y-Z', round(d(at('Y', 'late', i, t)['tip'], at('Z', 'late', i, t)['tip'])*100), 'cm')
    for m in ('walk', 'run', 'cwalk', 'crun'):
        for n, v in ref['move'].items(): L = v[m]; print(m, n, '速さ', round(sum(x['sp'] for x in L)/len(L), 2), '右手の平均', [round(sum(x['rh'][k] for x in L)/len(L), 2) for k in range(3)], '鉈の先', [round(sum(x['tip'][k] for x in L)/len(L), 2) for k in range(3)])

if __name__ == '__main__': asyncio.run(main())
