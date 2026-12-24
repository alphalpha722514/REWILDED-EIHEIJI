#!/usr/bin/env python3
"""AR-5（AR-4 の写し）：第三段（と戻りの続き）の1コマごとに、戦闘カメラから見た鉈の面積を測る。使い方：python3 -B tools/par-ar5/vis.py 出力.json 名前=表.json.gz|- [名前=…] [--screens=pc,sp] [--entry=late] [--stills=フォルダ]"""
import asyncio
from play import *


async def one(b, name, tab, screen, entry, stills):
    async with game(b, 'vis', screen, note=name+':'+entry, extra=('tools/par-ar5/vis.js',)) as page:
        await page.evaluate('t=>{window.__ar5Table=t}', None if tab == '-' else table(tab))
        await ev(page, '__ar5Live.set(window.__ar5Table,'+json.dumps({} if tab == '-' else {'hand': {'torso': .12, 'arm': .1, 'head': .08, 'free': .12}, 'blendFix': 'slerp'})+');0'); await ev(page, f'__ar5Stage.begin({json.dumps(PRESS[entry])});0'); rows = []; third = False
        for i in range(170):
            r = await ev(page, '__ar5Stage.step()')
            if r['id'] == 'N3': third = True
            elif third and tab == '-' and not r['id'] and len([x for x in rows if not x['id']]) >= 16: break
            elif third and tab != '-' and r['phase'] != 'tail': break
            if third:
                r['vis'] = await ev(page, f"__ar5Vis.measure({'true' if stills and third else 'false'})"); im = r['vis'].pop('image', None); r['cam'] = await ev(page, '__ar5Stage.camInfo()')
                if im:
                    d = Path(stills)/f'{name}-{screen}'; d.mkdir(parents=True, exist_ok=True); (d/f'{len(rows):03}-{r["key"] or "rest"}-id.png'.replace(':', '_')).write_bytes(base64.b64decode(im)); (d/f'{len(rows):03}-{r["key"] or "rest"}.jpg'.replace(':', '_')).write_bytes(base64.b64decode((await ev(page, "__ar5Vis.photo()")).split(',')[1]))
                rows.append(r)
        return {'name': name, 'screen': screen, 'entry': entry, 'rows': rows, 'log': await ev(page, '__ar5Live.log()')}


async def main():
    from playwright.async_api import async_playwright
    args = [a for a in sys.argv[1:] if not a.startswith('--')]; opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')); out, jobs = args[0], [a.split('=', 1) for a in args[1:]]; sem = asyncio.Semaphore(4)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        async def go(*a):
            async with sem: return await one(b, *a)
        r = await asyncio.gather(*[go(n, t, s, opt.get('entry', 'late'), opt.get('stills')) for n, t in jobs for s in opt.get('screens', 'pc,sp').split(',')]); await b.close()
    Path(out).write_text(json.dumps(r)); print(out)
    for x in r: print(x['name'], x['screen'], summary(x['rows']))


def summary(rows):
    rows = [r for r in rows if r['id'] == 'N3' or r['phase'] == 'tail' or (not r['id'])]; s = {}
    t = lambda r: r['t'] if r['id'] == 'N3' else r['lt']
    def rate(a, b, k):
        l = [r['vis'] for r in rows if t(r) is not None and a-1e-6 <= t(r) <= b+1e-6]; n = sum(v['all'][k] for v in l); return round(sum(v['seen'][k] for v in l)/n, 2) if n else None
    for k in ('blade', 'handle'): s[k] = {f'{a}-{b}': rate(a, b, k) for a, b in ((0, .12), (.12, .24), (.15, .30), (.30, .46), (.46, .72), (.15, .583))}
    run = best = 0
    for r in rows:
        v = r['vis']['seen']; run = run+1 if v['blade']+v['handle'] < 1 else 0; best = max(best, run)
    s['hiddenMs'] = round(best*1000/60); return json.dumps(s, ensure_ascii=False)


if __name__ == '__main__': asyncio.run(main())
