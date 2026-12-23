#!/usr/bin/env python3
"""AR-QA-R：変えていない本編を Chromium で開き、マニフェストの4経路・168点だけを測る（入り方は tools/par-arqa-f/run-chromium.py と同じ。撮影・実地点への移動はしない）。
使い方：source tools/qa/setup.sh; python3 -B tools/par-arqa-r/run-chromium.py 出力.json.gz [--trial]（--trial は道具の試し用で、各経路の最初の1点だけ。判定には使えない）"""
import array, asyncio, base64, gzip, hashlib, json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent/'par-ar1'))
import capture as ar1  # scripts() だけを使う（全対象を撮る本体は実行しない）

trial, out = '--trial' in sys.argv, Path([x for x in sys.argv[1:] if x != '--trial'][0])
read = lambda p: (ROOT/p).read_text(encoding='utf-8')
sha = lambda b: hashlib.sha256(b).hexdigest()
file = lambda p: sha((ROOT/p).read_bytes())
manifest = json.loads(read('docs/par/arqa-r/manifest.json'))
pack = json.loads(gzip.decompress((ROOT/manifest['source']).read_bytes()))
for p, h in manifest['sha256'].items():
    assert (sha(Path(os.environ['THREE_JS']).read_bytes()) if p == 'three' else file(p)) == h, 'マニフェストと違う: '+p
mesh, at = read('tools/qa/mesh-check.js'), '  window.__meshCheckInfo=()=>{'
assert mesh.count(at) == 1
diag = mesh.replace(at, read('tools/par-arqa-r/diag-line.txt')+at)

# 大きな配列は SHA-256 にして残す（Node の側と同じ決まり。実装は別）
BIG = {'position', 'normal', 'index', 'dist', 'ids', 'points', 'skinIndex', 'skinWeight'}
FIELDS = {'local': (0, 3), 'world': (3, 6), 'hand': (6, 7), 'rest': (7, 13), 'branch': (13, 14), 'cell': (14, 17), 'depth': (17, 18)}


def points(p):
    ids, f, w = array.array('I', base64.b64decode(p['ids'])), array.array('d', base64.b64decode(p['stages'])), p['fields']
    n = len(f)//w
    assert len(ids) == n
    col = lambda j: f[j::w]
    keep = [(i, d) for i, h, d in zip(ids, col(6), col(17)) if not h]
    top = max([d for _, d in keep]+[0])
    return {'count': n, 'ids': sha(ids.tobytes()), 'fields': {k: sha(b''.join(col(j).tobytes() for j in range(lo, hi))) for k, (lo, hi) in FIELDS.items()},
            'inHand': n-len(keep), 'afterHand': len(keep), 'atLeast': sum(d > .01 for _, d in keep), 'over': sum(d > .012+1e-9 for _, d in keep), 'max': round(top, 6),
            'maxVertex': next((i for i, d in keep if d == top), -1) if top > 0 else -1, 'hits': [[i, round(d, 6)] for i, d in keep if d > 0]}


def compact(x, k=None):
    if isinstance(x, str) and k in BIG:
        return sha(base64.b64decode(x))
    if isinstance(x, list):
        return [compact(v) for v in x]
    if isinstance(x, dict):
        return points(x) if 'stages' in x else {n: compact(v, n) for n, v in x.items()}
    return x


async def main():
    from playwright.async_api import async_playwright
    sys.path.insert(0, str(ROOT/'tools/par101'))
    from gamepage import ARGS, ev, router
    report = {'environment': 'chromium', 'trial': trial, 'errors': [],
              'sha256': {p: (sha(Path(os.environ['THREE_JS']).read_bytes()) if p == 'three' else file(p)) for p in manifest['sha256']},
              'tools': {p: file(p) for p in ('docs/par/arqa-r/manifest.json', 'tools/par-arqa-r/diag-line.txt', 'tools/par-arqa-r/parts.js', 'tools/par-arqa-r/run-chromium.py', 'tools/par-n3/capture.js', 'tools/par101/gamepage.py')}, 'paths': {}}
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
            await ev(page, '__n3Capture.start('+json.dumps({'baseline': manifest['baseline'], 'scenario': {'distance': 1.9, 'targetX': 0, 'follow': False}})+',60)')
            for source in [mesh, read('tools/par-n3r/motion.js'), read('tools/par-n3/measure.js'), read('tools/par-ar1/probe.js'), 'window.__meshC=.006;'+mesh,
                           'window.__ar1.fine=window.__meshCheck;window.__meshCheck=window.__ar1.coarse;window.__meshC=.012;', read('tools/par-ar1/browser.js'),
                           read('tools/par-arqa-f/load-diag.js').replace('/*DIAG*/', diag), read('tools/par-arqa-f/stages.js'), read('tools/par-arqa-r/parts.js')]:
                await ev(page, source+'\n;0')
            report['three'] = await ev(page, 'THREE.REVISION')
            report['setup'] = await ev(page, '__ar1Browser.setup')
            for name in manifest['paths']:
                frames, rows = pack['paths'][name]['frames'], []
                report['paths'][name] = rows
                for i, f in enumerate(frames[:1] if trial else frames):
                    r = await ev(page, f"__arqaR({json.dumps(name)},{json.dumps(f['pose'])},{json.dumps(i in (0, len(frames)-1))})")
                    rows.append({'id': f'{name}-{i:03}', 'i': i, 't': f['t'], **compact(r)})
                print('chromium', name, len(rows), '点', flush=True)
            await ctx.close()
        finally:
            await browser.close()
    out.write_bytes(gzip.compress(json.dumps(report, ensure_ascii=False).encode('utf-8'), 9, mtime=0))
    print('errors', report['errors'])

asyncio.run(main())
