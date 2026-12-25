#!/usr/bin/env python3
"""AR-6：重大な欠陥2件（体の向きの反転・体が消える）の再発防止テスト。直す前の部品（AR-5 の途中のコミット）では不合格に、今の部品では全部合格になることを確かめる。
使い方：python3 -B tools/par-ar6/safety.py 今の表.json.gz Xの表.json.gz 出力.json [--only=now|bugs] [--pixels=8]"""
import asyncio
from play import *
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
DIRS = {'北': 0, '北東': 45, '東': 90, '南東': 135, '南': 180, '南西': -135, '西': -90, '北西': -45}  # 世界の向き（度）
LATE, FAST = [['N1', .10], ['N2', .32]], [['N1', .10], ['N2', .05]]; CHAIN = LATE+[['N3', .10]]
JOBS = {}
for n, d in DIRS.items():
    JOBS[f'向き {n} 三段'] = {'dir': d, 'press': LATE}; JOBS[f'向き {n} 三段→第一段'] = {'dir': d, 'press': CHAIN}; JOBS[f'向き {n} 走りから'] = {'dir': d, 'press': LATE, 'pre': [1, 26]}
for deg in (45, 90, 180, -90):
    for at, nm in ((2, '第二段'), (3, '第三段'), (4, '次の第一段')): JOBS[f'途中で{deg}°曲がる {nm}'] = {'dir': 0 if at != 3 else 135, 'press': CHAIN, 'turn': {'at': at, 'deg': deg}}
for nm, mag in (('歩き', .5), ('走り', 1)):
    for pn, p in (('ふつう', LATE), ('早押し', FAST), ('連携', CHAIN)): JOBS[f'{nm}→三段→止まる {pn}'] = {'dir': 60, 'press': p, 'pre': [mag, 40]}
for nm, a in (('回避', 'dodge'), ('のけぞり', 'hurt'), ('持ち替え', 'swap'), ('持ち替えて攻撃', 'swapAttack'), ('倒れてやり直し', 'die')):
    for t in (.02, .16, .32): JOBS[f'走り→第三段の{t}秒で{nm}'] = {'dir': -120, 'press': LATE, 'pre': [1, 30], 'act': {'at': 'N3', 't': t, 'do': a}}
for nm, mag in (('歩き', .5), ('走り', 1)): JOBS[f'{nm}→三段→止まる 敵なし'] = {'dir': 150, 'press': LATE, 'pre': [mag, 40], 'foe': 0}; JOBS[f'{nm}→三段→止まる 空振り'] = {'dir': 150, 'press': LATE, 'pre': [mag, 40], 'foe': 7}
BUG = {'向きの反転（a478031 の部品）': 'a478031', '体が消える（e5e11cb の部品）': 'e5e11cb'}


async def part(b, label, commit, tab, jobs):
    out = []
    async with game(b, 'safety', 'pc', note=f'{label} {len(jobs)}場面', extra=('tools/par-ar6/safety.js',), live=commit or 'ar6') as page:
        await page.evaluate('t=>{window.__ar6Table=t}', table(tab)); await ev(page, '__ar6Live.set(window.__ar6Table,'+json.dumps(OPT5 if commit else {'hand': OPT5['hand'], 'ki15': 'ar6'})+');0')
        home = json.loads(await ev(page, 'JSON.stringify([P.x,P.z])'))
        for n, J in jobs: out.append({'parts': label, 'job': n, **await ev(page, f"__safe.run({json.dumps({**J, 'home': home, 'pixels': int(O.get('pixels', 8))})})")})
    return out


async def main():
    from playwright.async_api import async_playwright
    L = list(JOBS.items()); only = O.get('only')
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); T = []
        if only != 'bugs': T += [part(b, '今の部品', None, A[0], L[i::3]) for i in range(3)]
        if only != 'now': T += [part(b, n, c, A[1], [(k, J) for k, J in L if k in ('向き 南 三段', '向き 東 三段', '途中で180°曲がる 第三段', '歩き→三段→止まる ふつう', '歩き→三段→止まる 早押し', '歩き→三段→止まる 空振り')]) for n, c in BUG.items()]
        r = [x for y in await asyncio.gather(*T) for x in y]; await b.close()
    Path(A[2]).write_text(json.dumps(r, ensure_ascii=False, indent=0)); bad = 0
    for p in dict.fromkeys(x['parts'] for x in r):
        R = [x for x in r if x['parts'] == p]; ng = [x for x in R if not x['ok']]; print(f'# {p}：{len(R)}場面 不合格 {len(ng)}（コマ {sum(x["frames"] for x in R)}、描かれた画素の最小 {min(x["drawnMin"] or 0 for x in R)}/14400、体の高さの最小 {min(x["hMin"] or 0 for x in R)}px）')
        for x in ng[:8]: print('  NG', x['job'], x['ids'], x['bad'][:2], '…', len(x['bad']), '歩けた', x['moved'], '攻撃', x['canAttack'], '終わる', x['idle'])
        bad += len(ng) if p == '今の部品' else (0 if ng else 1)
    print('合格' if not bad else f'不合格 {bad}'); sys.exit(1 if bad else 0)

asyncio.run(main())
