#!/usr/bin/env python3
"""AR-7：旧・Y・Z と、集団戦の威力 A／B、命中で止まる長さ 基準／強調 を、動く敵と同じ条件（同じ乱数・始まり・押し方）で戦わせて比べる。
使い方：python3 -B tools/par-ar7/battle.py 出力.json 名前=表.json.gz|-[@演出の設定JSON] … [--seeds=6] [--sets=猿1体,…] [--cads=ふつうの連続,早押し] [--n=4]
同じ乱数の組（対）で比べられるように、1戦ずつ出力に残す。まとめは --sum=出力.json …（中央値〔最小〜最大〕と平均）"""
import asyncio, statistics
from play import *
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
m = lambda t, d, deg=0: {'type': t, 'd': d, 'deg': deg}
SETS = {'猿1体': [m('monkey', 4)], 'イタチ1体': [m('weasel', 4)], 'イタチ2・猿2': [m('weasel', 4, -60), m('monkey', 4.5, -20), m('monkey', 4.5, 20), m('weasel', 4, 60)], '前に猿5体': [m('monkey', 4+.3*(i % 2), -36+18*i) for i in range(5)], '囲まれる（猿6体）': [m('monkey', 3.6, 60*i) for i in range(6)], '前にイタチ5体': [m('weasel', 4+.3*(i % 2), -36+18*i) for i in range(5)]}
CAD = {'ふつうの連続': {'N1': .10, 'N2': .32, 'N3': .10}, '早押し': {'N1': .10, 'N2': .05, 'N3': .05}}
KEYS = [('時間', lambda x: x['time']), ('被ダメージ', lambda x: x['taken']), ('命中', lambda x: sum(x['hits'].values())), ('与ダメージ', lambda x: sum(x['dmg'].values())), ('第三段の命中/回', lambda x: x['hits'].get('N3', 0)/max(1, x['start'].get('N3', 0))), ('1振りの最大', lambda x: x['swingMax']), ('4体以上の振り', lambda x: x['many']), ('敵の構え', lambda x: x['windup']), ('敵の攻撃', lambda x: x['strike']), ('敵の中断', lambda x: x['cut']), ('止まった秒', lambda x: x['stopTime']), ('最長の停止', lambda x: x['stopMax'])]


def show(files):
    r = [x for f in files for x in json.loads(Path(f).read_text())]; names = list(dict.fromkeys(x['name'] for x in r))
    for s in SETS:
        for c in CAD:
            if not any(x['set'] == s and x['cadence'] == c for x in r): continue
            print(f'■ {s}・{c}')
            for n in names:
                R = [x for x in r if (x['name'], x['set'], x['cadence']) == (n, s, c)]
                if R: print(f"  {n:8} 倒した{sum(x['win'] for x in R)}/{len(R)} "+' '.join(f"{k} {statistics.median(v):.3g}〔{min(v):.3g}〜{max(v):.3g}〕平均{statistics.mean(v):.3g}" for k, f in KEYS for v in [[f(x) for x in R]]))


async def one(b, name, tab, fx, s, c, seeds):
    async with game(b, 'battle', 'pc', note=f'{name} {s} {c}', extra=('tools/par-ar7/battle.js',), settle=False) as page:
        await page.evaluate('t=>{window.__ar7Table=t}', None if tab == '-' else table(tab)); await ev(page, '__ar7Live.set(window.__ar7Table,'+json.dumps({} if tab == '-' else {'hand': {'torso': .12, 'arm': .1, 'head': .08, 'free': .12}, 'ki15': 'ar6', 'ki18': 'fix', 'next': 'all'})+');0')
        return [{'name': name, 'set': s, 'cadence': c, 'seed': k, **await ev(page, f"__battle7.run({json.dumps({'foes': SETS[s], 'cadence': CAD[c], 'seed': k, 'max': 45, 'fx': fx})})")} for k in seeds]


async def main():
    from playwright.async_api import async_playwright
    sem = asyncio.Semaphore(int(O.get('n', 4))); n = int(O.get('seeds', 6))
    async def go(*a):
        async with sem: return await one(*a)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); jobs = []
        for a in A[1:]:
            name, v = a.split('=', 1); tab, _, fx = v.partition('@')
            for s in O.get('sets', ','.join(SETS)).split(','):
                for c in O.get('cads', ','.join(CAD)).split(','): jobs.append(go(b, name, tab, json.loads(fx or '{}'), s, c, range(1, n+1)))
        r = [x for y in await asyncio.gather(*jobs) for x in y]; await b.close()
    Path(A[0]).write_text(json.dumps(r, ensure_ascii=False)); show([A[0]])

if 'sum' in O: show(A)
else: asyncio.run(main())
