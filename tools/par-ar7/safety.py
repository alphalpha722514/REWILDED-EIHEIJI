#!/usr/bin/env python3
"""AR-7：重大な欠陥2件（体の向きの反転・体が消える）の再発防止テスト。直す前の部品（AR-5 の途中のコミット）では不合格に、今の部品では全部合格になることを確かめる。
使い方：python3 -B tools/par-ar7/safety.py 今の表.json.gz Yの表.json.gz 出力.json Xの表.json.gz [--only=now|bugs] [--broken=わざと壊す物の名前の一部] [--pixels=8] [--job=場面の名前の一部,…]"""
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
for n, d in (('北', 0), ('東', 90), ('南', 180)):
    JOBS[f'第一段→走り {n}'] = {'dir': 0, 'press': [], 'after': [1, d*3.14159265/180, 1]}; JOBS[f'三段→走り {n}'] = {'dir': 0, 'press': LATE, 'after': [1, d*3.14159265/180, 3]}
    for nm, mag, f in (('歩いて', .45, 6), ('走って', 1, 6), ('走って', 1, 16)): JOBS[f'第二段→{nm}{f}コマ（{n}）→第三段'] = {'dir': 30, 'press': [['N1', .10]], 'gap': [mag, d*3.14159265/180, f]}
for nm, a in (('強攻撃', 'heavy'), ('反撃', 'counter')):
    for t in (.10, .30, .44): JOBS[f'第三段の{t}秒で{nm}'] = {'dir': 30, 'press': LATE, 'act': {'at': 'N3', 't': t, 'do': a}}
for nm, to in (('Y', 'Y'), ('旧第三段', None)):
    for t in (.02, .16, .32): JOBS[f'第三段の{t}秒で候補を{nm}へ切り替え'] = {'dir': 75, 'press': LATE, 'act': {'at': 'N3', 't': t, 'do': 'cand', 'to': to}}
PICK3 = ('第三段の0.3秒で強攻撃', '第三段の0.3秒で反撃')
PICK = ('向き 南 三段', '向き 東 三段', '途中で180°曲がる 第三段', '歩き→三段→止まる ふつう', '歩き→三段→止まる 早押し', '歩き→三段→止まる 空振り')
PICK2 = ('第一段→走り 北', '三段→走り 南', '第二段→走って6コマ（東）→第三段', '第二段→歩いて6コマ（北）→第三段', '向き 東 三段')
# わざと壊した部品（今の部品へ1行足す）。試験が見つけられるかを確かめる
WRAP = "(()=>{ const f=animatePlayer; animatePlayer=(...x)=>{ f(...x); const a=P.atk; if(a&&a.id==='N3'&&a.t>.1&&a.t<.2){ %s } }; })();0"
BROKEN = {'体が1.2mずれる': "pm.g.position.x+=1.2; pm.g.updateMatrixWorld(true);", '鉈が手から1m離れる': "weaponMesh.position.y+=1; weaponMesh.updateMatrixWorld(true);", '上体の骨の大きさ0': "pm.skin.skeleton.bones[1].scale.setScalar(0); setTimeout(()=>0);", '脚の骨の大きさ0': "pm.legs.forEach(l=>l.scale.setScalar(0));", '1コマだけ体を隠す': "if(a.t<.12) pm.g.visible=false;", '体が0.6m沈む': "pm.skin.skeleton.bones[0].position.y-=.6; pm.g.updateMatrixWorld(true);", '第三段の間に足首が裏返る（足の裏が上）': "pm.legs.forEach(l=>l.userData.shin.children[0].quaternion.multiply(new THREE.Quaternion(0,0,1,0)));", '頭が後ろを向く': "pm.skin.skeleton.bones[2].quaternion.multiply(new THREE.Quaternion(0,1,0,0));", '腕が1コマだけ90°飛ぶ': "if(a.t<.12) pm.skin.skeleton.bones[3].quaternion.multiply(new THREE.Quaternion(.7071,0,0,.7071));", '骨の数値の破損': "pm.skin.skeleton.bones[2].quaternion.x=NaN;"}
BUG = {'向きの反転（a478031 の部品）': 'a478031', '体が消える（e5e11cb の部品）': 'e5e11cb', '足首の裏返り・旧第三段への置き換わり（64c2c16 の部品）': '64c2c16:ar6'}


async def part(b, label, commit, tab, jobs, broken=None):
    out = []
    async with game(b, 'safety', 'pc', note=f'{label} {len(jobs)}場面', extra=('tools/par-ar7/safety.js',), live=commit or 'now') as page:
        await page.evaluate('t=>{window.__ar7Table=t}', table(tab)); await ev(page, 'window.__ar7Opt='+json.dumps(OPT5 if commit and not commit.endswith(':ar6') else {'hand': OPT5['hand'], 'ki15': 'ar6', 'next': 'off' if label.startswith('次の技のつなぎなし') else 'all'})+';__ar7Live.set(window.__ar7Table,window.__ar7Opt);0')
        if not commit: await page.evaluate('t=>{window.__ar7Tables=t}', {'Y': table(A[1])})
        if broken: await ev(page, WRAP % broken)
        home = json.loads(await ev(page, 'JSON.stringify([P.x,P.z])'))
        for n, J in jobs: out.append({'parts': label, 'job': n, **await ev(page, f"__safe.run({json.dumps({**J, 'home': home, 'pixels': int(O.get('pixels', 8))})})")})
    return out


async def main():
    from playwright.async_api import async_playwright
    L = [(k, v) for k, v in JOBS.items() if any(q in k for q in O.get('job', '').split(','))]; only = O.get('only')
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); T = []
        if only != 'bugs': T += [part(b, '今の部品', None, A[0], L[i::3]) for i in range(3)]
        if only != 'now' and 'broken' not in O: T += [part(b, n, c, A[0] if c.endswith(':ar6') else A[3], [(k, J) for k, J in L if k in (PICK2 if c.endswith(':ar6') else PICK)]) for n, c in BUG.items()]
        if only != 'now' and 'broken' not in O: T += [part(b, '次の技のつなぎなし（AR-6 までの状態）', None, A[0], [(k, J) for k, J in L if k in PICK3])]
        if only != 'now': T += [part(b, 'わざと壊す：'+n, None, A[0], [(k, J) for k, J in L if k == '向き 東 三段'], x) for n, x in BROKEN.items() if O.get('broken', '') in n]
        sem = asyncio.Semaphore(3)
        async def lim(c):
            async with sem: return await c
        T = [lim(c) for c in T]
        r = [x for y in await asyncio.gather(*T) for x in y]; await b.close()
    Path(A[2]).write_text(json.dumps(r, ensure_ascii=False, indent=0)); bad = 0
    for p in dict.fromkeys(x['parts'] for x in r):
        R = [x for x in r if x['parts'] == p]; ng = [x for x in R if not x['ok']]; print(f'# {p}：{len(R)}場面 不合格 {len(ng)}（コマ {sum(x["frames"] for x in R)}、描かれた画素の最小 {min(x["drawnMin"] or 0 for x in R)}/14400、体の高さの最小 {min(x["hMin"] or 0 for x in R)}px）')
        for x in ng[:8]: print('  NG', x['job'], x['ids'], x['bad'][:2], '…', len(x['bad']), '歩けた', x['moved'], '攻撃', x['canAttack'], '終わる', x['idle'])
        if p == '今の部品': print('  測った範囲：腰の高さ', [round(min(x['st']['hy'][0] for x in R), 2), round(max(x['st']['hy'][1] for x in R), 2)], '第三段の足の裏の向きの最小（1＝真下）', round(min(x['st']['ank'] for x in R), 2), '1コマの関節の動きの最大', round(max(x['st']['jump'] for x in R)), '頭の向きの最大', round(max(x['st']['head'] for x in R)))
        bad += len(ng) if p == '今の部品' else (0 if ng else 1)
    print('合格' if not bad else f'不合格 {bad}'); sys.exit(1 if bad else 0)

asyncio.run(main())
