#!/usr/bin/env python3
"""AR-3 工程F（予備）：旧N3 の判定の線と候補の表示の刃で、敵に当たる範囲を同じ規則（本編と同じ：敵の半径＋太さ 0.32m、高さの余裕 0.45m）で比べる。N3-R の balance.py と同じ分類の式・格子。
使い方：python3 -B tools/par-ar3/reach.py 線.json 出力.json [図.png]"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'par-n3r'))
from balance import classify, DOMAIN as D
R = json.loads(Path(sys.argv[1]).read_text()); band = R['rules']['band']; thick = R['rules']['thick']
size = {'weasel': .23, 'monkey': .45, 'bear': 1.05}; cell = .025; S = D['outerExtentM']
mid = np.arange(-S+cell/2, S, cell); X, Z = np.meshgrid(mid, mid); x, z = X.ravel(), Z.ravel()
ls = lambda l: [(a['base'], a['tip']) for a in l]
def hit(l, px, pz, kind, y=0.):
    return classify(np.atleast_1d(np.asarray(px, float)), np.atleast_1d(np.asarray(pz, float)), ls(l), [], band[kind][0]+y, band[kind][1]+y, size[kind], thick, .45) > 0
sets = {'old': R['old'], **R['cand']}; out = {}
for n, l in sets.items():
    o = out[n] = {}
    for kind in size:
        for y in ((0., -.6, .6) if kind == 'monkey' else (0.,)):
            h = hit(l, x, z, kind, y); r = np.hypot(x, z); a = cell*cell; f = z >= 0
            o[f'{kind}{y:+.1f}'] = {'maxM': round(float(r[h].max()), 3) if h.any() else 0, 'frontMaxM': round(float(z[h & (abs(x) < .15)].max()), 3) if (h & (abs(x) < .15)).any() else 0, 'closeM2': round(float(a*(h & (r < .5)).sum()), 3), 'frontM2': round(float(a*(h & f).sum()), 3), 'backM2': round(float(a*(h & ~f).sum()), 3), 'leftM2': round(float(a*(h & (x > 0)).sum()), 3), 'rightM2': round(float(a*(h & (x < 0)).sum()), 3)}
    first = lambda px, pz: next((round(a['t'], 4) for a in l if hit([a], px, pz, 'monkey')[0]), None)
    o['points'] = {k: first(*p) for k, p in {'正面0.5': (0, .5), '正面0.8': (0, .8), '正面1.2': (0, 1.2), '正面1.9': (0, 1.9), '正面2.3': (0, 2.3), '正面5': (0, 5), '右45°1.5': (-1.06, 1.06), '左45°1.5': (1.06, 1.06), '右90°1.3': (-1.3, 0), '左90°1.3': (1.3, 0), '背面1.0': (0, -1.0), '背面1.5': (0, -1.5)}.items()}
    grid = [(px, pz) for px in (-1.2, 0, 1.2) for pz in (1.0, 1.7)]; o['crowd'] = sum(bool(hit(l, *p, 'monkey')[0]) for p in grid)
    print(n, {k: v for k, v in o.items() if k in ('monkey+0.0', 'bear+0.0', 'weasel+0.0')}, '\n   ', o['points'], '群れ6体中', o['crowd'])
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=1)+'\n')
if len(sys.argv) > 3:
    tiles = []
    for n, l in sets.items():
        a, b = hit(R['old'], x, z, 'monkey'), hit(l, x, z, 'monkey'); c = np.where(a & b, 3, np.where(b, 2, np.where(a, 1, 0))).reshape(X.shape)[::-1, ::-1]; tiles.append(np.array([[38, 45, 56], [230, 115, 75], [70, 165, 234], [139, 194, 115]], np.uint8)[c]); tiles.append(np.zeros((c.shape[0], 6, 3), np.uint8))
    Image.fromarray(np.concatenate(tiles, 1)).save(sys.argv[3])
