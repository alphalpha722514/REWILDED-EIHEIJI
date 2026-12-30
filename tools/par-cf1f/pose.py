#!/usr/bin/env python3
"""CF-1-F：配った HTML そのものを開き、本物の入力（右クリック＝強攻撃、左クリック＝通常）で動かして、描いた瞬間の姿を時間順に記録する。
使い方：python3 -B tools/par-cf1f/pose.py 出力.json 名前=調べる.html [名前=…] [--set=組み合わせ] [--js=後から足す部品.js]　組み合わせは SETS"""
import asyncio, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT/'tools/par101')); from gamepage import ARGS, ev
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')); POSE = (HERE/'pose.js').read_text(encoding='utf-8')
M = lambda *a: [['monkey', x, 1.7] for x in a]
SEQ = {'単発': [[0, 'H']], '一段→強': [[0, 'L'], [.12, 'H']], '二段→強': [[0, 'L'], [.12, 'L'], [.32, 'H']], '三段→強': [[0, 'L'], [.12, 'L'], [.32, 'L'], [.62, 'H']], '強→一段': [[0, 'H'], [.7, 'L']], '一段': [[0, 'L']], '三連撃': [[0, 'L'], [.12, 'L'], [.32, 'L']]}
SETS = {'base': {k: {'press': v, 'foes': M(0), 'secs': 1.9} for k, v in SEQ.items()}}
MORE = {'強→強': [[0, 'H'], [.7, 'H']], '強→構え→強': [[0, 'H'], [1.3, 'H']], '一段→強→一段': [[0, 'L'], [.12, 'H'], [.5, 'L']], '一段→強→強': [[0, 'L'], [.12, 'H'], [.55, 'H']], '強→回避': [[0, 'H'], [.55, 'D']], '回避→強': [[0, 'D'], [.45, 'H']], '一段→回避': [[0, 'L'], [.2, 'D']], '反撃': [[0, 'C']], '一段→反撃': [[0, 'L'], [.2, 'C']], '二段の後→強': [[0, 'L'], [.12, 'L'], [.62, 'H']], '早押し': [[0, 'L'], [.03, 'H']]}
SETS['more'] = {k: {'press': v, 'foes': M(0), 'secs': 2.4} for k, v in MORE.items()}
SETS['move'] = {f'{n}・{k}': {'press': [[a+.1, b] for a, b in SEQ[k]], 'secs': 2, 'move': 'w', 'lead': lead, **e} for n, lead, e in (('走り', 60, {}), ('止まる', 60, {'stopAt': .1})) for k in ('単発', '一段→強', '二段→強', '三段→強')}
SETS['twice'] = {f'単発{i}': {'press': SEQ['単発'], 'foes': M(0), 'secs': 1.0} for i in range(3)}
SETS['ki20'] = {f'{n}{i}': {'press': [[.1, 'L']], 'secs': .7, 'move': 'w', 'lead': i} for n, i in (('走り', i) for i in range(20, 62, 2))}  # 走り始めてからのコマ数を変えて、第一段の腰の高さを見る（KI-20）
SETS['whiff'] = {k: {'press': v, 'secs': 1.9} for k, v in SEQ.items()}
# Z を働かせ、設定を CF-1 の版と同じにそろえる（部品のある版だけ）
SETUP = "(()=>{ if(window.__ar7Live&&window.__ar7Z){ __ar7Live.set(window.__ar7Z,{...window.__ar7Opt,ki18:'fix',ki15:'ar6',fx:{fx:false,stop:false,bal:'A'}}); } if(window.__cf1) __cf1.set('A'); if(window.__cf1f) __cf1f.set(window.__hv||'fix'); if(P.weapon!=='nata2'){ if(prog.arms.nata2==null) prog.arms.nata2=WEAPONS.nata2.maxDur; equipArm('nata2'); } return 0; })()"


async def main():
    from playwright.async_api import async_playwright
    import importlib.util
    sys.argv = ['x', 'x', 'x']; sp = importlib.util.spec_from_file_location('lab', ROOT/'tools/par-cf1/lab.py'); lab = importlib.util.module_from_spec(sp); sp.loader.exec_module(lab)
    jobs = [a.split('=', 1) for a in A[1:]]; C = SETS[O.get('set', 'base')]; out = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        async def one(n, f):
            html = (ROOT/f if not f.startswith('/') else Path(f)).read_text(encoding='utf-8'); html = html if 'id="shopCheckCase"' in html else html.replace('<button', '<select id="shopCheckCase" hidden><option value="duel1"></option></select><button', 1)  # 本編は、開始の場面を選ぶ欄が無い（同じ手順で始めるための、働かない欄を足す）
            ctx, p = await lab.page(b, html, O.get('page', 'par-cf1'), clean=False)
            await ev(p, POSE+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, (f"window.__hv='{O['hv']}';" if 'hv' in O else '')+SETUP)
            r = {'conf': json.loads(await ev(p, 'JSON.stringify(__pose.conf())'))}; await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0'); r['場所'] = json.loads(await ev(p, 'JSON.stringify(__pose.spots())'))
            for k, sc in C.items(): r[k] = json.loads(await ev(p, f'JSON.stringify(__pose.go({json.dumps(sc)}))'))
            r['例外'] = p.errs; await ctx.close(); return n, r
        out = dict(await asyncio.gather(*[one(*j) for j in jobs])); await b.close()
    Path(A[0]).write_text(json.dumps(out, ensure_ascii=False)); print({n: [len(r[k]['R']) for k in C]+[r['例外'][:1]] for n, r in out.items()})

if __name__ == '__main__': asyncio.run(main())
