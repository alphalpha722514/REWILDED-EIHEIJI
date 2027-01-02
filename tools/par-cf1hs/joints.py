#!/usr/bin/env python3
"""CF-1-H-S：関節の回る速さの最大（120Hz。度/秒）を、基準版と仕上げで比べる（計算は tools/par-cf1h/joints.py と同じ）。使い方：python3 -B tools/par-cf1hs/joints.py"""
import asyncio, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import bench as S; C, L = S.C, S.L
src = (Path(__file__).resolve().parents[1]/'par-cf1h'/'joints.py').read_text(encoding='utf-8'); G = {'__file__': str(Path(__file__).resolve().parents[1]/'par-cf1h'/'joints.py')}; exec(src[:src.index('async def main')], G); G['C'] = C
async def main():
    J = {k: {**C.seq(k), 'hz': 120, 'lead': 80} for k in ('NH0', 'Z→NH0')}; R, e = await S.run(J, ['new+', 'newA+'], par=2, js=S.parts(), reduce=G['red'])
    for n, o in R.items():
        for k, v in o.items():
            if 'NH0' in k: print(n, k, {a: b for a, b in v['速さ'].items() if a[:3] in ('arm', 'for', 'han', 'che', 'hea')})
    print('採用済みの第一段（右の上腕・前腕・手）：11412・17986・21223', e[:1])
asyncio.run(main())
