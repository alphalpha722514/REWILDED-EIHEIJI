#!/usr/bin/env python3
"""AR-2：測り直した束の中から決めた時刻の姿勢を、本編（Chromium）の右後方25°の戦闘カメラで撮って1枚に並べる。見た目の合格には使わない（速さ・重さ・手応えは静止画では分からない）。
使い方：source tools/qa/setup.sh; python3 -B tools/par-ar2/stills.py 出力.jpg 作業フォルダ 秒,秒,… 束.json.gz …"""
import asyncio, gzip, json, sys
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'par-ar1'))
import capture as ar1
out, work, times = Path(sys.argv[1]), Path(sys.argv[2]), [float(x) for x in sys.argv[3].split(',')]
rows = [r for p in sys.argv[4:] for r in json.loads(gzip.decompress(Path(p).read_bytes()))['rows']]
pick = [min(rows, key=lambda r: abs(r['t']-t)) for t in times]
read = lambda p: (ROOT/p).read_text(encoding='utf-8')


async def main():
    from playwright.async_api import async_playwright
    sys.path.insert(0, str(ROOT/'tools/par101'))
    from gamepage import ARGS, ev, router
    work.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        ctx = await b.new_context(viewport=ar1.SCREEN, device_scale_factor=1, service_workers='block')
        await ctx.route('**/*', router(ROOT))
        page = await ctx.new_page(); page.set_default_timeout(240000)
        await page.goto('http://game.local/index.html', timeout=240000)
        await page.wait_for_function("window.__ev && window.__ev(\"S.mode==='title' && $('fatal').hidden\")")
        await ev(page, ar1.scripts()+'\n;0')
        await ev(page, '__n3Capture.start('+json.dumps({'baseline': json.loads(read('tools/par-n3/poses.json'))['baseline'], 'scenario': {'distance': 1.9, 'targetX': 0, 'follow': False}})+',60)')
        mesh = read('tools/qa/mesh-check.js')
        for s in [mesh, read('tools/par-n3r/motion.js'), read('tools/par-n3/measure.js'), read('tools/par-ar1/probe.js'), 'window.__meshC=.006;'+mesh, 'window.__ar1.fine=window.__meshCheck;window.__meshCheck=window.__ar1.coarse;window.__meshC=.012;', read('tools/par-ar1/browser.js')]:
            await ev(page, s+'\n;0')
        for i, r in enumerate(pick):
            v = await ev(page, '__ar1Browser.frame('+','.join(map(json.dumps, [f's{i}', r['pose'], False, False, True]))+')')
            await ar1.shot(page, v, f's{i}', work, ev)
        await b.close()
    h, tiles = 360, []
    for i, r in enumerate(pick):
        a = Image.open(work/f's{i}-zoom.jpg').convert('RGB'); a.thumbnail((400, h-24)); t = Image.new('RGB', (a.width, h), 'white'); t.paste(a, (0, 24)); ImageDraw.Draw(t).text((4, 6), f"{r['t']:.3f}s", fill='black'); tiles.append(t)
    sheet = Image.new('RGB', (sum(t.width+6 for t in tiles), h), 'white'); x = 0
    for t in tiles:
        sheet.paste(t, (x, 0)); x += t.width+6
    sheet.save(out, quality=88); print(out, sheet.size, [r['t'] for r in pick])

asyncio.run(main())
