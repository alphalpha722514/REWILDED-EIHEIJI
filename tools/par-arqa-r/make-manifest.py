#!/usr/bin/env python3
"""AR-QA-R：測る前に、対象の4経路・168点・時刻・条件を固定する（docs/par/arqa-r/manifest.json）。新しい姿勢・時刻は作らない。
期待する形（鉈・輪郭線・格子・分け目）は、AR-QA-F の Chromium の記録から SHA-256 で写す。めり込みの期待値は書かない。"""
import base64, gzip, hashlib, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sha = lambda b: hashlib.sha256(b).hexdigest()
file = lambda p: sha((ROOT/p).read_bytes())
load = lambda p: json.loads(gzip.decompress((ROOT/p).read_bytes()))
PATHS = {'strict-edge': (25, '構え周辺'), 'front-to-finish': (51, '前方から左上への振り抜き'), 'load-to-finish': (48, '溜めから左上への振り抜き'), 'inlet-late': (44, 'D 遅押しからの接続')}
pack, late = load('docs/par/ar1/replay.json.gz'), json.loads((ROOT/'docs/par/ar1/summary.json').read_text(encoding='utf-8'))['entries']['late']
game = load('docs/par/arqa-f/chromium.json.gz')['cases']['D-early']['stage']
paths = {}
for name, (n, label) in PATHS.items():
    p = pack['paths'][name]
    t = [f['t'] for f in p['frames']]
    assert len(t) == n == p['samples'] and t[0] == 0 and t[-1] == p['duration'] and all(a < b for a, b in zip(t, t[1:]))
    paths[name] = {'label': label, 'samples': n, 'start': t[0], 'end': t[-1], 'times': t,
                   'oldFailures': p['summary'], 'oldTiming': p['timing'], 'oldStrict': p['strict'], 'oldOverspeed': p['overspeed']}
arrays = lambda m: {k: sha(base64.b64decode(v)) for k, v in m['arrays'].items() if v}
mesh = {('outline' if m['isOutline'] else 'body' if m['parLook'] else 'source'): {'vertices': m['vertices'], 'indices': m['indices'], 'step': m['step'], 'local': m['local'], 'sha256': arrays(m)} for m in game['meshes']}
out = {
    'phase': 'AR-QA-R', 'base': 'c61c820c2c9f9b48f4ad9475ea2aa75a7c8aa3a1', 'limitM': .012, 'total': sum(n for n, _ in PATHS.values()),
    'source': 'docs/par/ar1/replay.json.gz', 'excluded': {'timed-inlet-late': '実移動を重ねた別の経路。測定点の数（44）は同じだが対象外'},
    'late': {'display': late['display']['clock'], 'trigger': late['trigger'], 'note': '経路の t=0 は最後に表示した D（0.3333秒）の姿勢。N3 への切り替えは D の時計で 0.35秒'},
    'sha256': {'index.html': pack['hash'], 'three': pack['three'], **{p: file(p) for p in ('docs/par/ar1/replay.json.gz', 'tools/qa/mesh-check.js', 'tools/par-ar1/runtime.cjs', 'tools/par-ar1/nata-outline.cjs', 'tools/par-ar1/probe.js', 'tools/par-ar1/browser.js', 'tools/par-arqa-f/stages.js', 'tools/par-arqa-f/load-diag.js')}},
    'baseline': pack['baseline'], 'mesh': mesh, 'chestRestY': game['chestRestY'],
    'grid': {**{k: game['grid'][k] for k in ('C', 'mn', 'dims', 'tris')}, 'dist': sha(base64.b64decode(game['grid']['dist']))}, 'officialGrid': game['officialGrid'],
    'parts': sorted(k for k, v in game['official'].items() if isinstance(v, dict)), 'values': sorted(k for k, v in game['official'].items() if not isinstance(v, dict)),
    'paths': paths}
assert file('index.html') == pack['hash'] and out['total'] == 168
(ROOT/'docs/par/arqa-r/manifest.json').write_text(json.dumps(out, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
print({k: (v['samples'], v['start'], v['end']) for k, v in paths.items()}, out['total'], out['parts'], out['values'], out['late'])
