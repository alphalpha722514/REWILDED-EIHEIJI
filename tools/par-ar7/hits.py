#!/usr/bin/env python3
"""AR-7（AR-4 の写し）：旧N3・A2・主候補の当たりを、本編の更新の中で同じ条件で比べる。使い方：python3 -B tools/par-ar7/hits.py 出力.json 名前=表.json.gz|- …"""
import asyncio
from play import *
ANG = {'正面': 0, '右斜め45°': -45, '左斜め45°': 45, '右90°': -90, '左90°': 90, '背後': 180}
TOUCH = {'weasel': .73, 'monkey': .95, 'bear': 1.55}  # 主人公の半径 0.5m ＋ 敵の半径（重なれない距離）


async def one(b, name, tab):
    async with game(b, 'hits', 'pc', note=name, extra=('tools/par-ar7/hits.js',), settle=False) as page:
        await page.evaluate('t=>{window.__ar7Table=t}', None if tab == '-' else table(tab)); await ev(page, '__ar7Live.set(window.__ar7Table,{hand:.12,ki15:"ar6"});0'); await ev(page, 'window.__ar7HitPress='+json.dumps(PRESS[next((a[8:] for a in sys.argv if a.startswith('--entry=')), 'late')])+';0')
        out = {'name': name, 'rules': await ev(page, '__ar7Hits.rules()'), 'lines': await ev(page, '__ar7Hits.record()'), 'linesWeasel': await ev(page, "__ar7Hits.record('weasel',2.6)"), 'foeAtRecord': await ev(page, '__ar7Hits.foe()'), 'one': []}
        for kind in TOUCH:
            jobs = [(an, d, deg) for an, deg in ANG.items() for d in (.5, .8, TOUCH[kind], 1.2, 1.9, 5)]
            for i in range(0, len(jobs), 6):
                r = await ev(page, '['+','.join('__ar7Hits.run(['+json.dumps({'type': kind, 'd': d, 'deg': deg})+'])' for _, d, deg in jobs[i:i+6])+']')
                out['one'] += [{'kind': kind, 'side': an, 'd': d, **x} for (an, d, _), x in zip(jobs[i:i+6], r)]
        ring = [{'type': 'monkey', 'd': 1.3, 'deg': k*45} for k in range(8)]; crowd = [{'type': 'monkey', 'd': (x*x+z*z)**.5, 'deg': __import__('math').degrees(__import__('math').atan2(x, z))} for x in (-1.2, 0, 1.2) for z in (1.0, 1.7)]; mix = [{'type': 'weasel', 'd': 1.1, 'deg': -50}, {'type': 'monkey', 'd': 1.5, 'deg': 0}, {'type': 'bear', 'd': 2.3, 'deg': 45}]
        out['many'] = {n: await ev(page, '__ar7Hits.run('+json.dumps(f)+')') for n, f in (('まわり8体1.3m', ring), ('前の6体', crowd), ('イタチ・猿・熊', mix))}
        return out


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); r = await asyncio.gather(*[one(b, *a.split('=', 1)) for a in sys.argv[2:] if not a.startswith('--')]); await b.close()
    Path(sys.argv[1]).write_text(json.dumps(r, ensure_ascii=False)); f = lambda x: '○'+','.join(f"{h['t']:.3f}" for h in x['hits']) if x['hits'] else '－'
    for kind in TOUCH:
        for an in ANG: print(kind, an, *[f"{d}m "+'/'.join(f(next(y for y in x['one'] if y['kind'] == kind and y['side'] == an and y['d'] == d)) for x in r) for d in (.5, .8, TOUCH[kind], 1.2, 1.9, 5)], sep=' | ')
    for n in r[0]['many']: print(n, *[f"{x['name']}: {[(h['who'], h['t']) for h in x['many'][n]['hits']]}" for x in r])

if __name__ == '__main__': asyncio.run(main())
