#!/usr/bin/env python3
"""AR-QA-F：D 早押し・通常の2ケースだけを Chromium（ゲームの実地点）で測る（tools/par-arqa-d/run-chromium.py と同じ入り方）。正式な tools/qa/mesh-check.js をそのまま使う。
使い方：source tools/qa/setup.sh; python3 -B tools/par-arqa-f/run-chromium.py <出力.json.gz>
AR-1 の計測（tools/par-ar1/capture.py）と同じ入り方（上志比の実地点・D の設定・右後方25°）で開き、骨の絶対値を入れて mesh-check を呼ぶ。"""
import asyncio, gzip, hashlib, json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'par-ar1'))
import capture as ar1  # scripts() を使う（capture.py の本体は実行しない）

out = Path(sys.argv[1])
read = lambda p: (ROOT/p).read_text(encoding='utf-8')
sha = lambda p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
mesh = read('tools/qa/mesh-check.js')
cases = json.loads(subprocess.run(['node', '-e', "process.stdout.write(JSON.stringify(require('./tools/par-arqa/cases.cjs')()))"],
                                  cwd=ROOT, check=True, capture_output=True, text=True).stdout)
cases = [c for c in cases if c['name'] in ('D-early', 'D-normal')]
baseline = json.loads((ROOT/'tools/par-n3/poses.json').read_text(encoding='utf-8'))['baseline']


async def main():
    from playwright.async_api import async_playwright
    sys.path.insert(0, str(ROOT/'tools/par101'))
    from gamepage import ARGS, ev, router
    report = {'environment': 'chromium', 'errors': [], 'indexSHA256': sha('index.html'), 'meshCheckSHA256': sha('tools/qa/mesh-check.js'), 'replaySHA256': sha('docs/par/ar1/replay.json.gz'),
              'tools': {p: sha(p) for p in ('tools/par-ar1/probe.js', 'tools/par-ar1/browser.js', 'tools/par-ar1/capture.py', 'tools/par-n3/capture.js', 'tools/par-arqa-d/mesh-check-diag.js', 'tools/par-arqa-f/load-diag.js', 'tools/par-arqa-f/stages.js', 'tools/par-arqa-f/run-chromium.py')}, 'cases': {}}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        try:
            ctx = await browser.new_context(viewport=ar1.SCREEN, device_scale_factor=1, service_workers='block')
            await ctx.route('**/*', router(ROOT))
            page = await ctx.new_page(); page.set_default_timeout(180000)
            page.on('pageerror', lambda err: report['errors'].append(str(err)))
            await page.add_init_script("""(() => { let state=1172026; Math.random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;}; })()""")
            await page.goto('http://game.local/index.html', timeout=180000)
            await page.wait_for_function("window.__ev && window.__ev(\"S.mode==='title' && $('fatal').hidden\")")
            report['userAgent'] = await page.evaluate('navigator.userAgent')
            await ev(page, ar1.scripts()+'\n;0')
            await ev(page, '__n3Capture.start('+json.dumps({'baseline': baseline, 'scenario': {'distance': 1.9, 'targetX': 0, 'follow': False}})+',60)')
            for source in [mesh+'\n;window.__arqaInfoCoarse=window.__meshCheckInfo;', (ROOT/'tools/par-n3r/motion.js').read_text(), (ROOT/'tools/par-n3/measure.js').read_text(),
                           (ROOT/'tools/par-ar1/probe.js').read_text(), 'window.__meshC=.006;'+mesh,
                           'window.__ar1.fine=window.__meshCheck;window.__meshCheck=window.__ar1.coarse;window.__meshC=.012;',
                           (ROOT/'tools/par-ar1/browser.js').read_text(),
                           read('tools/par-arqa-f/load-diag.js').replace('/*DIAG*/', read('tools/par-arqa-d/mesh-check-diag.js')), read('tools/par-arqa-f/stages.js')]:
                await ev(page, source+'\n;0')
            setup = await ev(page, '__ar1Browser.setup')
            report['setup'] = {k: setup[k] for k in ('revision', 'yaw', 'guard')}
            for i, c in enumerate(cases):
                m = await ev(page, '__ar1Browser.frame('+','.join(map(json.dumps, [c['name'], c['pose'], False, False, False]))+')')
                report['cases'][c['name']] = {'src': c['src'], 't': c['t'], 'pose': c['pose'], 'frameMesh': m['mesh'], 'stage': await ev(page, f'__arqaF({json.dumps(i == 0)})')}
            await ctx.close()
        finally:
            await browser.close()
    out.write_bytes(gzip.compress(json.dumps(report, ensure_ascii=False).encode('utf-8'), mtime=0))
    for k, v in report['cases'].items():
        print('chromium', k, v['stage']['official']['weapon_torso'], 'メッシュ', len(v['stage']['meshes']), '輪郭線', sum(x['isOutline'] for x in v['stage']['meshes']))
    print('errors', report['errors'])

asyncio.run(main())
