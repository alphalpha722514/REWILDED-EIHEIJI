#!/usr/bin/env python3
"""CF-1-H-S：比較試遊版を、利用者と同じ操作（画面のボタン・右クリック・K・左クリック・スマホの「攻撃」「強攻撃」「回避」）だけで動かし、本当に描かれた物で確かめる。CF-1-H の検査（tools/par-cf1h/page.py）を土台にする。
跳躍が、選んだ表（仕上げ・前の版）で全部のコマ描かれたか（__HS.ver）・突進と回転が CF-1-H の部品で描かれたか・画面の表示が描かれた物と合うか・武器・命中・停止。頭が c_ の場面は、CF-1 の検査（第一段・第二段・第三段 Z・歩き・走り・命中の感じ C）をそのまま流す。
使い方：python3 -B tools/par-cf1hs/page.py 調べる.html 出力.json [--only=場面,…] [--n=2]"""
import asyncio, importlib.util, json, math, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; _s = importlib.util.spec_from_file_location('cf1hpage', HERE.parent/'par-cf1h'/'page.py'); G = importlib.util.module_from_spec(_s); _s.loader.exec_module(G); A, O, K, C1, L, ev = G.A, G.O, G.K, G.C1, G.L, G.ev
HOME = 'http://game.local/previews/par-cf1hs/index.html'; C1.HOME = G.HOME = HOME; G.URL[0] = HOME; NAME = {'new': '仕上げ', 'fix': '前の版'}; P0 = L.pose
def pose(): s = P0(); a = 'h:window.__cf1h?.state()||null,'; assert s.count(a) == 1; return s.replace(a, a+'ver:window.__HS?.ver?.()||null,')
L.pose = pose
class User(G.User):
    async def texts(s):  # CF-1 の検査が読む形に直す
        t = await s.raw(); w = C1.WHO[await ev(s.p, '__cf1.mode()')]; n = NAME['new' if await ev(s.p, '__cf1h.tables()===__HS.new') else 'fix']
        if t['hud'] and t['hud'].startswith(f'跳躍の強攻撃：{n}'): t['hud'] = '比較中：'+w+t['hud']
        if t['stat'] and f'跳躍の強攻撃は {n}' in t['stat'] and f'命中の感じは {w}' in t['stat']: t['stat'] = f'実際に働いているのは {w}。'+t['stat']
        return t
    async def heavy(s, want, where, foe='s1', rounds=2):
        bad = []; rows = []; await s.press('ar7_hv_'+want, 'ar7f_'+foe)
        for k, (r, c) in enumerate([(r, c) for r in range(rounds) for c in range(4)]):
            await ev(s.p, '__pose.take();0')
            for _ in range(c): await s.light(); await s.wait(235)
            await s.strong(key=bool(r)); await s.wait(1500); Gs = G.groups(json.loads(await ev(s.p, 'JSON.stringify(__pose.take())'))['R'])
            if len(Gs) != 1 or Gs[0][0]['id'] != G.IDS[c]: bad.append(f'通常{c}回の後の強攻撃が {[g[0]["id"] for g in Gs]}（{G.IDS[c]} が1回のはず）'); continue
            g = Gs[0]; far = max(math.dist(x['B']['grip'][:3], x['B']['haL'][:3]) for x in g); part = sum(bool(x['h'] and x['h']['id'] == x['id']) for x in g); ver = {x['ver'] for x in g}; rows.append({'技': g[0]['id'], 'コマ': len(g), '部品が描いたコマ': part, '表': sorted(map(str, ver)), '命中': g[-1]['n']-g[0]['n']})
            if far >= .2 or part != len(g): bad.append(f"{g[0]['id']}：新しい強攻撃の部品で描かれていない（握りと右手 {far:.2f}m・部品 {part}/{len(g)}コマ）")
            if g[0]['id'] == 'NH0' and ver != {want}: bad.append(f"跳躍が {NAME[want]} の表で描かれていない {ver}")
            if any(x['w'] != 'nata2' or not x['vis'] for x in g): bad.append(f"{g[0]['id']}：武器が違う・見えないコマがある")
            if foe[0] == 's' and c == r == 0 and not rows[-1]['命中']: bad.append('単発の強攻撃が当たらない')
            await s.wait(250)
        t = await s.raw(); hud, st = t['hud'] or '', t['stat'] or ''
        if not hud.startswith('跳躍の強攻撃：'+NAME[want]): bad.append(f'遊ぶ画面の表示が違う：{hud}')
        if f'跳躍の強攻撃は {NAME[want]}' not in st or f'直前に出た跳躍は {NAME[want]}' not in st or '命中の感じは C' not in st or '走りの足は ②' not in st or '（KI-20R）は 入' not in st: bad.append(f'パネルの表示が違う：{st[:160]}')
        await ev(s.p, '__pose.live();0'); s.log.append({'所': where, '版': want, '敵': foe, '強攻撃': rows, '画面': t, '不合格': sorted(set(bad)), '振り': []}); s.ng += [f'{where}・{NAME[want]}・{foe}：{b}' for b in sorted(set(bad))]
    async def dodged(s, want, rounds=4):
        await s.press('ar7_hv_'+want, 'ar7f_s1'); bad = []; rows = []
        for i in range(rounds):
            await ev(s.p, '__pose.take();0'); await (s.tap('回避') if s.touch else s.p.keyboard.press(' ')); await s.wait(150+i*100); await s.strong(key=bool(i % 2)); await s.wait(1700); Gs = G.groups(json.loads(await ev(s.p, 'JSON.stringify(__pose.take())'))['R'])
            if not Gs: bad.append(f'回避の後の強攻撃が出ない（{i}）'); continue
            g = Gs[0]; ver = {x['ver'] for x in g}; rows.append({'技': g[0]['id'], 'コマ': len(g), '表': sorted(map(str, ver))})
            if ver != {want}: bad.append(f'回避の後の跳躍が {NAME[want]} の表で描かれていない {ver}')
        await ev(s.p, '__pose.live();0'); s.log.append({'所': '回避の後', '版': want, '強攻撃': rows, '画面': await s.raw(), '振り': [], '不合格': bad}); s.ng += bad
G.User = User; H0 = G.H0
async def start(u): await u.open(H0(), HOME if G.URL[0] == HOME else G.URL[0]); await u.begin(case='duel1')
async def fresh(u): await start(u); t = await u.raw(); u.ng += [] if (t['hud'] or '').startswith('跳躍の強攻撃：仕上げ') else [f'始めの設定が違う：{t["hud"]}']; await u.heavy('new', '始め')
async def both(u): await start(u); await u.heavy('fix', '選ぶ', rounds=1); await u.heavy('new', '選ぶ', 's3', rounds=1); await u.heavy('fix', '選ぶ', 's5', rounds=1); await u.heavy('new', '選ぶ', 's5', rounds=1)
async def phone(u): await start(u); await u.heavy('new', 'スマホ縦', rounds=1); await u.heavy('fix', 'スマホ縦', 's3', rounds=1); await u.heavy('new', 'スマホ縦', 's5', rounds=1)
async def dodge(u): await start(u); await u.dodged('new'); await u.dodged('fix', 2)
async def again(u):  # CF-1-H の版で遊んだ保存 → この版で「つづきから」→ 読み込み直し → また「つづきから」。元の保存には触れない
    f = (G.ROOT/'previews/par-cf1h/index.html').read_text(encoding='utf-8'); url = 'http://game.local/previews/par-cf1h/index.html'; C1.HTML[1][u.name] = f; await u.open(f, url); await K.User.begin(u, case='duel1'); await ev(u.p, 'saveGame();0'); a = await u.p.evaluate("()=>localStorage['eiheiji_parCF1H_save']"); assert a; await u.p.close(); C1.HTML[1][u.name] = H0()
    await u.open(H0(), HOME); await u.begin('#btnContinue'); await u.heavy('new', 'CF-1-H の保存から', rounds=1); await u.shut(True); await u.click('#btnSave'); await u.p.wait_for_timeout(300); k = await u.p.evaluate("()=>Object.keys(localStorage).filter(k=>!k.startsWith('eiheiji_parCF1HS_')&&!k.startsWith('eiheiji_parCF1H_'))"); await u.reload(); await u.begin('#btnContinue'); await u.heavy('new', '読み込み直して、つづきから', 's5', rounds=1)
    if a != await u.p.evaluate("()=>localStorage['eiheiji_parCF1H_save']"): u.ng.append('CF-1-H の版の保存が変わった')
    if k: u.ng.append(f'ほかの保存のキーに触れた：{k}')
CASES = {'fresh': (fresh, K.PC), 'both': (both, K.PC), 'phone': (phone, K.SP), 'dodge': (dodge, K.PC), 'again': (again, K.PC), **{'c_'+k: v for k, v in C1.CASES.items() if k not in ('quick', 'again')}}
G.CASES = CASES
if __name__ == '__main__': asyncio.run(G.main())
