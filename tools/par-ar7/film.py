#!/usr/bin/env python3
"""AR-7（AR-4 の写し）：案を本編の中で再生して撮る。使い方：python3 -B tools/par-ar7/film.py 出力フォルダ 名前=表.json.gz|- … [--screens=pc,sp] [--views=crop,front,side] [--frames=70] [--from=N3|start] [--fx=1|0] [--blade=1] [--hand=.12] [--press=late|chain|…] [--miss=1] [--move=1] [--ui=1] [--sound=1]"""
import asyncio
from play import *
PRESS.update(two=[['N1', .10]], chain=PRESS['late']+[['N3', .10]], chainNormal=PRESS['late']+[['N3', .33]], heavy=PRESS['late']+[['N3', .33, 'heavy']], counter=PRESS['late']+[['N3', .33]])  # counter＝見切りの後の反撃（出せる状態にしてから押す）
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
OPT = {'hand': {'torso': .12, 'arm': .1, 'head': .08, 'free': .12}, 'ki15': 'ar6', 'next': 'all', **json.loads(O.get('opt', '{}'))}  # 研究用の処理（live.js）の既定


async def one(b, name, tab, screen):
    old = 'ar5' if name in O.get('ar5', '').split(',') else 'ar6' if name in O.get('ar6', '').split(',') else ''
    async with game(b, 'film', screen, live=old or 'now', note=name+' '+json.dumps(O), extra=('tools/par-ar7/film.js', 'tools/par-ar7/sound.js'), scenario={'distance': 9 if O.get('miss') else 1.9, 'targetX': 0, 'follow': False}) as page:
        await page.evaluate('t=>{window.__ar7Table=t}', None if tab == '-' else table(tab))
        await ev(page, '__ar7Live.set(window.__ar7Table,'+json.dumps((OPT5 if old == 'ar5' else OPT) if tab != '-' else {})+');0')
        move = "(a,r)=>(P.atk||__ar7Stage.left())?{x:0,z:0,mag:0}:{x:0,z:1,mag:1}" if O.get('move') else 'null'
        snd = O.get('sound') == '1'  # 効果音を、コマの時計に合わせて書き出す
        if snd: await ev(page, f"__ar7Sound.begin({int(O.get('frames', 60))/60+.6});0")
        await ev(page, f"__ar7Stage.begin({json.dumps(PRESS[O.get('press', 'late')])},{{input:{move}}});0"); rows = []; on = O.get('from') == 'start'; n = 0; d = Path(A[0])/f'{name}-{screen}'; d.mkdir(parents=True, exist_ok=True)
        views = O.get('views', 'crop').split(','); fx = 'false' if O.get('fx') == '0' else 'true'
        if O.get('gap'):  # --gap=強さ,向き(度),コマ数：第二段が終わった後に動いてから、続けて押す
            g = O['gap'].split(','); await ev(page, f"(()=>{{ let n=0, two=false; const F=P.facing, w=F+{g[1]}*Math.PI/180, st=__ar7Stage.step; __ar7Stage.step=dt=>{{ if(P.atk?.id==='N2') two=true; if(two&&!P.atk&&n<{g[2]}){{ n++; __ar7Stage.setInput(()=>({{x:Math.sin(w),z:Math.cos(w),mag:{g[0]}}})); if(n==={g[2]}){{ __ar7Stage.setInput(()=>({{x:0,z:0,mag:0}})); tryAttack('light',null); }} }} return st(dt); }}; }})();0")
        for i in range(200):
            r = await ev(page, (f'__ar7Sound.at({i/60}),' if snd else '')+("(P.atk?.id==='N3'&&(P.ctrT=.5),__ar7Stage.step())" if O.get('press') == 'counter' else '__ar7Stage.step()')); on = on or r['id'] == 'N3'
            if not on: continue
            shots = await ev(page, '['+','.join(f"__ar7Film.shot('{v}',{{fx:{fx},foe:{'true' if v in ('game', 'crop') else 'false'},w:{ {'game': 1280 if screen == 'pc' else 390*2}.get(v, 480)}}})" for v in views)+']')
            for v, s in zip(views, shots): (d/f'{v}-{n:03}.jpg').write_bytes(base64.b64decode(s))
            if O.get('ui') == '1' and n % 4 == 0: await page.screenshot(path=str(d/f'ui-{n:03}.jpg'), type='jpeg', quality=85, scale='css')
            rows.append(r); n += 1
            if n >= int(O.get('frames', 60)): break
        if snd: q = await page.evaluate('s=>window.__ev(s)', '__ar7Sound.end()'); (d/'sound.wav').write_bytes(base64.b64decode(q['wav']))
        (d/'rows.json').write_text(json.dumps(rows)); print(name, screen, n, 'コマ')


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        await asyncio.gather(*[one(b, *j.split('=', 1), s) for j in A[1:] for s in O.get('screens', 'pc').split(',')]); await b.close()

asyncio.run(main())
