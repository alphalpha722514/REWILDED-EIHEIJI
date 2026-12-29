#!/usr/bin/env python3
"""CF-1：動く敵との実戦を、乱数の種を変えて多く行い、命中・振り・被弾・停止の割合を A・B・C で比べる（計測だけ）。
1戦20秒・60コマ/秒、近い敵へ 0.13秒ごとに攻撃（run.js の live）。戦いの流れは候補ごとに違うので、1戦ずつではなく平均を見る。
使い方：python3 -B tools/par-cf1/live.py 出力フォルダ [始めの種=11] [終わりの種=35]"""
import asyncio, json, math, statistics as st, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; HTML = HERE.parents[1]/'previews/par-cf1/index.html'; OUT = Path(sys.argv[1]); S0, S1 = [int(x) for x in (sys.argv[2:4] or (11, 35))]
sys.argv = ['lab.py', str(HTML), '-', 'live']; sys.path.insert(0, str(HERE)); import lab; from gamepage import ARGS, ev
FOES = {'猿5': ['monkey']*5, '猿4・イタチ2': ['monkey']*4+['weasel']*2}


async def main():
    from playwright.async_api import async_playwright
    html = HTML.read_text(encoding='utf-8'); OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        async def one(m):
            _, p = await lab.page(b, html, 'par-cf1'); rows = []
            for seed in range(S0, S1):
                for k, foes in FOES.items():
                    j = {'kind': 'live', 'foes': foes, 'hz': 60, 'seed': seed, 'mode': m}
                    rows.append({**json.loads(await ev(p, f'JSON.stringify((()=>{{ const s=__lab.swings(), r=__run.go({json.dumps(j)}); return {{...r,振り:__lab.swings()-s}}; }})())')), '敵': k})
            (OUT/f'live-{m}.json').write_text(json.dumps(rows, ensure_ascii=False)); return m, rows, p.errs
        R = await asyncio.gather(*[one(m) for m in 'ABC']); await b.close()
    for k in FOES:
        for m, rows, errs in R:
            r = [x for x in rows if x['敵'] == k]; f = lambda q: f"{st.mean(x[q] for x in r):.3f}±{st.stdev(x[q] for x in r)/math.sqrt(len(r)):.3f}"
            print(k, m, f'{len(r)}戦', *[f'{q} {f(q)}' for q in ('停止の割合', '命中', '振り', '被弾')], '例外', len(errs))

if __name__ == '__main__': asyncio.run(main())
