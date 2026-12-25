#!/usr/bin/env python3
"""AR-7：旧・X・新候補を、動く敵と同じ条件（同じ乱数・始まり・押し方）で戦わせて比べる。使い方：python3 -B tools/par-ar7/battle.py 出力.json old=- X=表 Y=表 [--seeds=6]"""
import asyncio, statistics
from play import *
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
m = lambda t, d, deg=0: {'type': t, 'd': d, 'deg': deg}
SETS = {'猿1体': [m('monkey', 4)], 'イタチ1体': [m('weasel', 4)], '熊1体': [m('bear', 5)], '猿3体': [m('monkey', 4, -40), m('monkey', 4.5), m('monkey', 4, 40)], 'イタチ2・猿2': [m('weasel', 4, -60), m('monkey', 4.5, -20), m('monkey', 4.5, 20), m('weasel', 4, 60)]}
CAD = {'ふつうの連続': {'N1': .10, 'N2': .32, 'N3': .10}, '早押し': {'N1': .10, 'N2': .05, 'N3': .05}}


async def one(b, name, tab, part):
    out = []
    async with game(b, 'battle', 'pc', note=f'{name} {part}', extra=('tools/par-ar7/battle.js',), settle=False, live='ar5' if name in ('X', 'M', 'V') else 'now') as page:
        await page.evaluate('t=>{window.__ar7Table=t}', None if tab == '-' else table(tab)); await ev(page, '__ar7Live.set(window.__ar7Table,'+json.dumps({} if tab == '-' else {**OPT5, 'blade': True} if name in ('X', 'M', 'V') else {'hand': OPT5['hand'], 'ki15': 'ar6', 'ki18': 'fix'})+');0')
        for s in list(SETS)[part::2]:
            for c in CAD:
                for seed in range(1, int(O.get('seeds', 6))+1): out.append({'name': name, 'set': s, 'cadence': c, 'seed': seed, **await ev(page, f"__battle6.run({json.dumps({'foes': SETS[s], 'cadence': CAD[c], 'seed': seed, 'max': 60})})")})
        assert not (await ev(page, 'S.mode')) == 'fatal'
    return out


async def main():
    from playwright.async_api import async_playwright
    sem = asyncio.Semaphore(int(O.get('n', 3)))
    async def go(*a):
        async with sem: return await one(*a)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); r = [x for y in await asyncio.gather(*[go(b, *a.split('=', 1), p) for a in A[1:] for p in (0, 1)]) for x in y]; await b.close()
    Path(A[0]).write_text(json.dumps(r, ensure_ascii=False)); names = [a.split('=')[0] for a in A[1:]]; f = lambda R, k: statistics.mean(k(x) for x in R)
    for s in SETS:
        for c in CAD:
            print(s, c)
            for n in names:
                R = [x for x in r if (x['name'], x['set'], x['cadence']) == (n, s, c)]; n3 = sum(x['start'].get('N3', 0) for x in R)
                print(f"   {n:4} 倒した {sum(x['win'] for x in R)}/{len(R)} 時間 {f(R, lambda x: x['time']):.1f}秒 攻撃 {f(R, lambda x: sum(x['start'].values())):.1f}回 命中 {f(R, lambda x: sum(x['hits'].values())):.1f} 第三段 {n3}回・1回の命中 {sum(x['hits'].get('N3', 0) for x in R)/max(1, n3):.2f}・ダメージ {sum(x['dmg'].get('N3', 0) for x in R)/max(1, n3):.1f} 合計ダメージ {f(R, lambda x: sum(x['dmg'].values())):.0f} 被ダメージ {f(R, lambda x: x['taken']):.0f} スタミナ最小 {f(R, lambda x: x['stMin']):.0f} 壊れたコマ {sum(x['nan'] for x in R)}")

asyncio.run(main())
