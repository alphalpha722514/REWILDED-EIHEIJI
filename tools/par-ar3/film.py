#!/usr/bin/env python3
"""AR-3：候補（または旧N3）を本編の中で等速に再生して撮る（画面のない Chromium、60fps、斬撃の帯は両方とも消す）。
使い方：source tools/qa/setup.sh; python3 -B tools/par-ar3/film.py 出力フォルダ 名前 視点 presses.json コマ数 [表.json.gz|-] [move]
視点＝game（右後方25°の戦闘カメラ）・front・side・back・left。"""
import asyncio, base64, gzip, json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'par-ar1'))
import capture as ar1
out, name, view, presses, n = Path(sys.argv[1]), sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), int(sys.argv[5])
table = None if len(sys.argv) < 7 or sys.argv[6] == '-' else json.loads(gzip.decompress(Path(sys.argv[6]).read_bytes()))
move = len(sys.argv) > 7 and sys.argv[7] == 'move'
read = lambda p: (ROOT/p).read_text(encoding='utf-8')


async def main():
    from playwright.async_api import async_playwright
    sys.path.insert(0, str(ROOT/'tools/par101'))
    from gamepage import ARGS, ev, router
    d = out/f'{name}-{view}'; d.mkdir(parents=True, exist_ok=True); t0 = time.time(); errors = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        ctx = await b.new_context(viewport=ar1.SCREEN, device_scale_factor=2 if view == 'game' else 1, service_workers='block')
        await ctx.route('**/*', router(ROOT)); page = await ctx.new_page(); page.set_default_timeout(240000); page.on('pageerror', lambda e: errors.append(str(e)))
        await page.add_init_script("""(() => { let state=1172026; Math.random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;}; })()""")
        await page.goto('http://game.local/index.html', timeout=240000)
        await page.wait_for_function("window.__ev && window.__ev(\"S.mode==='title' && $('fatal').hidden\")")
        await ev(page, read('tools/par-ar3/film.js')+'\n;0'); await ev(page, ar1.scripts()+'\n;0')
        await ev(page, '__n3Capture.start('+json.dumps({'baseline': json.loads(read('tools/par-n3/poses.json'))['baseline'], 'scenario': {'distance': 1.9, 'targetX': 0, 'follow': False}})+',60)')
        mesh = read('tools/qa/mesh-check.js')
        for s in [mesh, read('tools/par-n3r/motion.js'), read('tools/par-n3/measure.js'), read('tools/par-ar1/probe.js')]:
            await ev(page, s+'\n;0')
        await page.evaluate("t=>{window.__ar3Table=t}", table)
        await ev(page, f"__ar3Film.begin(window.__ar3Table,{json.dumps(presses)});0")
        i = 0
        (d/f'{i:04}.jpg').write_bytes(base64.b64decode(await ev(page, f"__ar3Film.shot('{view}')")))
        for i in range(1, n+1):
            await ev(page, f"__ar3Film.step({'true' if move else 'false'});0")
            (d/f'{i:04}.jpg').write_bytes(base64.b64decode(await ev(page, f"__ar3Film.shot('{view}')")))
        rows = await ev(page, '__ar3Film.rows()'); size = await ev(page, '[renderer.domElement.width,renderer.domElement.height,camera.position.toArray(),camera.fov]'); await b.close()
    (d/'rows.json').write_text(json.dumps({'rows': rows, 'errors': errors, 'size': size, 'seconds': time.time()-t0}), encoding='utf-8')
    third = [r for r in rows if r['id'] == 'N3' or r['tail'] is not None]
    print(name, view, n, 'コマ', round(time.time()-t0), '秒', 'errors', errors, '第三段のコマ', len(third), '置き換え', sum(r['used'] for r in rows), '位置の差の最大', max([r['gap'] or 0 for r in rows]), [r['key'] for r in rows if r['key'] and not r['used']][:4])

asyncio.run(main())
