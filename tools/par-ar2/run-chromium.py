#!/usr/bin/env python3
"""AR-2：dense.cjs が測った全部の点を、変えていない本編（Chromium）で測り直す。入り方は tools/par-arqa-r/run-chromium.py と同じ。撮影・実地点への移動はしない。
使い方：source tools/qa/setup.sh; python3 -B tools/par-ar2/run-chromium.py <dense の出力.json.gz> <出力.json.gz>"""
import asyncio, gzip, hashlib, json, os, sys, time, uuid
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'par-ar1'))
import capture as ar1  # scripts() だけを使う

src, out = map(Path, sys.argv[1:3])
read = lambda p: (ROOT/p).read_text(encoding='utf-8')
sha = lambda b: hashlib.sha256(b).hexdigest()
raw = src.read_bytes()
pack = json.loads(gzip.decompress(raw))
assert pack['done'] and pack['environment'] == 'node' and pack['nataOutline'] is True
mesh, at = read('tools/qa/mesh-check.js'), '  window.__meshCheckInfo=()=>{'
assert mesh.count(at) == 1
diag = mesh.replace(at, read('tools/par-arqa-r/diag-line.txt')+at)
baseline = json.loads(read('tools/par-n3/poses.json'))['baseline']


async def main():
    from playwright.async_api import async_playwright
    sys.path.insert(0, str(ROOT/'tools/par101'))
    from gamepage import ARGS, ev, router
    t0 = time.time()
    if out.exists():
        out.unlink()  # 前の結果を残さない
    r = {'runId': str(uuid.uuid4()), 'sourceRunId': pack['runId'], 'sourceSHA256': sha(raw), 'name': pack['name'], 'environment': 'chromium', 'done': False, 'errors': [],
         'sha256': {p: sha((ROOT/p).read_bytes()) for p in ('index.html', 'tools/qa/mesh-check.js', 'tools/par-ar1/probe.js', 'tools/par-ar1/browser.js', 'tools/par-ar2/sample.js', 'tools/par-ar2/replay.js', 'tools/par-ar2/run-chromium.py')},
         'three': sha(Path(os.environ['THREE_JS']).read_bytes()), 'rows': []}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        try:
            ctx = await browser.new_context(viewport=ar1.SCREEN, device_scale_factor=1, service_workers='block')
            await ctx.route('**/*', router(ROOT))
            page = await ctx.new_page(); page.set_default_timeout(240000)
            page.on('pageerror', lambda err: r['errors'].append(str(err)))
            await page.add_init_script("""(() => { let state=1172026; Math.random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;}; })()""")
            await page.goto('http://game.local/index.html', timeout=240000)
            await page.wait_for_function("window.__ev && window.__ev(\"S.mode==='title' && $('fatal').hidden\")")
            r['userAgent'] = await page.evaluate('navigator.userAgent')
            await ev(page, ar1.scripts()+'\n;0')
            await ev(page, '__n3Capture.start('+json.dumps({'baseline': baseline, 'scenario': {'distance': 1.9, 'targetX': 0, 'follow': False}})+',60)')
            for source in [mesh, read('tools/par-n3r/motion.js'), read('tools/par-n3/measure.js'), read('tools/par-ar1/probe.js'), 'window.__meshC=.006;'+mesh,
                           'window.__ar1.fine=window.__meshCheck;window.__meshCheck=window.__ar1.coarse;window.__meshC=.012;', read('tools/par-ar1/browser.js'),
                           read('tools/par-arqa-f/load-diag.js').replace('/*DIAG*/', diag), read('tools/par-ar2/sample.js'), read('tools/par-ar2/replay.js')]:
                await ev(page, source+'\n;0')
            r['setup'] = await ev(page, '__ar1Browser.setup')
            r['fixed'] = await ev(page, '__ar2.fixed()')
            poses = [x['pose'] for x in pack['rows']]
            for i in range(0, len(poses), 40):
                r['rows'] += await ev(page, '__ar2Replay('+json.dumps(poses[i:i+40])+')')
            r['fixedAfter'] = await ev(page, '__ar2.fixed()')
            await ctx.close()
        finally:
            await browser.close()
    r['seconds'], r['done'] = time.time()-t0, len(r['rows']) == len(pack['rows'])
    out.write_bytes(gzip.compress(json.dumps(r, ensure_ascii=False).encode('utf-8'), 6, mtime=0))
    print(r['name'], len(r['rows']), '点', round(r['seconds']), '秒', 'errors', r['errors'], 'done', r['done'])

asyncio.run(main())
