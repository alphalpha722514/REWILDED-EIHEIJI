#!/usr/bin/env python3
"""CF-1-F：走りながら「通常1回 → 強攻撃」を出した時の、腰の沈み（KI-20）を、状況を分けて数える。4つの版を同じ入力で動かし、描かれた股関節の高さの最低と、押す直前の1コマの移動量（本当に走っているか）を出す。
free＝自由に走る（開けた所・8方向・走る長さ6通り）、post＝門柱や柵に当たって進めない、press＝動かない猿に体を当てながら走る（猿は押されて動く）、close＝離れた猿へ走り寄って切る
使い方：python3 -B tools/par-cf1f/run.py 調べる.html 出力.json"""
import asyncio, importlib.util, json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ARGV = sys.argv; sys.argv = ['x', 'x', 'x']; sp = importlib.util.spec_from_file_location('judge', HERE/'judge.py'); J = importlib.util.module_from_spec(sp); sp.loader.exec_module(J); sys.argv = ARGV; ev = J.ev
SEQ = [[.1, 'L'], [.22, 'H']]; LOW = .35

def conds(o):
    C = {}
    for d in range(8):
        for n in (20, 28, 36, 44, 52, 60): C[f'free・{d*45}°・{n}'] = {'press': SEQ, 'secs': 1.3, 'move': 'w', 'lead': n, 'at': [*o, d*math.pi/4]}
    for n in (44, 48, 52, 56, 60, 68, 76, 84): C[f'post・{n}'] = {'press': SEQ, 'secs': 1.3, 'move': 'w', 'lead': n}
    for d in (0, 2, 4, 6):
        for n in (40, 52, 64): C[f'press・{d*45}°・{n}'] = {'press': SEQ, 'secs': 1.3, 'move': 'w', 'lead': n, 'hold': True, 'foes': [['monkey', 0, 2.2]], 'at': [*o, d*math.pi/4]}
        for n in (24, 28, 32, 36): C[f'close・{d*45}°・{n}'] = {'press': SEQ, 'secs': 1.3, 'move': 'w', 'lead': n, 'hold': True, 'foes': [['monkey', 0, 6]], 'at': [*o, d*math.pi/4]}
    return C


async def run(b, f, on, o=None):
    html = Path(f).read_text(encoding='utf-8'); assert html.count(J.TIE[0]) == 1; ctx, p = await J.lab.page(b, html.replace(*J.TIE), 'par-cf1', clean=False); await ev(p, J.POSE+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, J.SETUP); await ev(p, f"window.__cf1?.set('A');window.__cf1f?.set('fix',{{run:{str(on).lower()}}});0"); await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0'); o = json.loads(await ev(p, 'JSON.stringify(__pose.spots().開けた所)'))[:2]; R = {}
    for k, sc in conds(o).items():
        r = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(sc)}))'))['R']; h = lambda i: round(min((J.hips(x) for x in r if (x['id'] or '')[:len(i)] == i), default=9), 2); i = next((n for n, x in enumerate(r) if x['id']), 1); R[k] = {'1コマの移動 m': round(math.hypot(r[i-1]['x']-r[max(0, i-2)]['x'], r[i-1]['z']-r[max(0, i-2)]['z']), 3), '第一段': h('N1'), '強攻撃': h('NH')}
    e = p.errs; await ctx.close(); return R, o, e


async def main():
    from playwright.async_api import async_playwright
    V = {'AR-7': (J.ROOT/J.REF['AR-7'][0], False), 'CF-1': (J.ROOT/J.REF['CF-1'][0], False), '今回・CF-1 のまま': (ARGV[1], False), '今回・AR-7 までと同じ': (ARGV[1], True)}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=J.ARGS, chromium_sandbox=False); r = dict(zip(V, await asyncio.gather(*[run(b, *v) for v in V.values()]))); await b.close()
    Path(ARGV[2]).write_text(json.dumps({v: x[0] for v, x in r.items()}, ensure_ascii=False, indent=1)); print('開けた所', r['AR-7'][1], '例外', [len(x[2]) for x in r.values()])
    for g, w in (('free', '自由に走る'), ('close', '離れた猿へ走り寄って切る'), ('press', '動かない猿に体を当てながら走る'), ('post', '門柱に当たって進めない')):
        for v, x in r.items():
            L = [y for k, y in x[0].items() if k.startswith(g)]; mv = sorted(y['1コマの移動 m'] for y in L); print(w, v, f"{len(L)}条件 押す直前の1コマの移動 {mv[0]}〜{mv[-1]}m", ' '.join(f"{i} 沈み {sum(y[i] < LOW for y in L)}（最低 {min(y[i] for y in L)}m）" for i in ('第一段', '強攻撃')))

if __name__ == '__main__': asyncio.run(main())
