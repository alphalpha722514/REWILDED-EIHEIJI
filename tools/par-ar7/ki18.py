#!/usr/bin/env python3
"""AR-7：KI-18（斬撃の流線）を、Chromium の本編で「直しなし・描く数だけ・直しあり」で比べる。使い方：python3 -B tools/par-ar7/ki18.py 出力.json [画像のフォルダ]"""
import asyncio
from play import *
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))  # --modes=off,range,fix,art --screen=pc|sp --light=dawn|day|dusk|night
WEAPONS = ['nata1', 'nata2', 'nata3', 'spear', 'bamboo', 'axeIron', 'club', 'scNata', 'scSpear', 'rwClub']
JOBS = [('連続', {'press': [[1, .2], [2, .2]], 'frames': 110}), ('空振りの連続', {'press': [[1, .2], [2, .2]], 'frames': 110, 'miss': True}), ('強攻撃', {'press': [], 'first': 'heavy', 'frames': 100}), ('軽→強', {'press': [[1, .2, 'heavy']], 'frames': 110})]
LOOK = ('nata3', 'spear', 'club')


async def part(b, weapons, img):
    out = []
    async with game(b, 'ki18', 'pc', note=','.join(weapons), extra=('tools/par-ar7/ki18.page.js', 'tools/par-ar7/film.js')) as page:
        for w in weapons:
            for name, J in JOBS:
                for mode in ['off', 'range', 'fix']+(['off2'] if w == 'nata2' else []):
                    r = await ev(page, f"(__ki18.set('{mode[:3] if mode == 'off2' else mode}'),__ki18Test.run({json.dumps({**J, 'weapon': w, 'look': 9 if name == '連続' and mode != 'range' and w in LOOK else 0})}))"); out.append({'weapon': w, 'job': name, 'mode': mode, **r})
        print(','.join(weapons), page.ar5.get('errors'))
    return out


PICS = [('nata1', 3, 'light', '鉈 N3'), ('nata3', 2, 'light', '業物の鉈 N2'), ('spear', 2, 'light', '牙槍 S2'), ('club', 1, 'light', '棍棒 C1'), ('axeIron', 1, 'light', '斧 A1'), ('scNata', 2, 'heavy', '蒼鱗の鉈 軽→強'), ('nata2', 1, 'heavy', '鍛えた鉈 強')]


async def pics(b, sets, d):
    async with game(b, 'ki18pics', O.get('screen', 'pc'), extra=('tools/par-ar7/ki18.page.js', 'tools/par-ar7/film.js')) as page:
        if O.get('light'): await ev(page, f"(()=>{{ const t=__ar7Stage.tick; __ar7Stage.tick=dt=>{{ lightMode='{O['light']}'; snapLight(); t(dt); }}; for(let i=0;i<40;i++) __ar7Stage.tick(); }})();0")
        for w, at, kind, name in sets:
            for mode in O.get('modes','off,fix,art').split(','):
                J = {'weapon': w, 'at': at, 'after': 1, 'press': [[1, .2, 'heavy']] if kind == 'heavy' and at == 2 else [[1, .2], [2, .2]], 'first': 'heavy' if kind == 'heavy' and at == 1 else 'light', 'frames': 100}
                s = await ev(page, f"(__ki18.set('{mode}'),__ki18Test.pic({json.dumps(J)}))")
                if s: (Path(d)/f'{PICS.index((w, at, kind, name))}-{mode}.jpg').write_bytes(base64.b64decode(s))
                else: print('撮れない', name, mode)


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        if len(A) > 1:
            Path(A[1]).mkdir(parents=True, exist_ok=True); await asyncio.gather(*[pics(b, PICS[i::3], A[1]) for i in range(3)]); return
        r = await asyncio.gather(*[part(b, WEAPONS[i::3], None) for i in range(3)]); await b.close()
    Path(A[0]).write_text(json.dumps([x for y in r for x in y], ensure_ascii=False))

asyncio.run(main())
