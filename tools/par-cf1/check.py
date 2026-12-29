#!/usr/bin/env python3
"""CF-1：比較研究版を、利用者と同じ操作（画面のボタン・左クリック・ホイール・キー・タッチ）だけで動かし、**本当に描かれた物**で判定する。
①画面が止まっていた時間：描くたびにゲームの時計が進んだか・描かれた刃先が動いたかを見る（部品の自己申告は使わない。自己申告と画面の表示が、それと合うかも見る）
②動き：第一段＝採用版 F2、第二段＝D、第三段＝Z、歩き・走り＝PA-R に、描かれた手・刃先が合うか（tools/par-ar7f/check.py と refs.json をそのまま使う。基準は緩めない）③武器 ④敵の見た目の反応（C だけにある傾き。当たった敵の数だけ、主人公から離れる向きに出るか）⑤威力・押し出し・三段目が出る事が、決まった値のままか ⑥音の大きさ・火花の数 ⑦空振りで止まらない事
使い方：python3 -B tools/par-cf1/check.py 調べる.html 出力.json [--only=場面,…] [--n=3]　公開 URL は public.py"""
import asyncio, json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; ARGV = sys.argv; sys.path.insert(0, str(ROOT/'tools/par-ar7f')); sys.argv = [ARGV[0], 'x', 'x']; import check as K; sys.argv = ARGV
A = [a for a in ARGV[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in ARGV[1:] if a.startswith('--')); ev = K.ev; HOME = 'http://game.local/previews/par-cf1/index.html'
WHO = {'A': 'A（今のまま）', 'B': 'B（停止は一振り1回）', 'C': 'C（B＋敵ごとの反応）'}
# 描くたびの記録：試験の時計・ゲームの時計・技・刃先・命中の数・敵の見た目と本当の位置の差と傾き
REC = """window.__rec=(()=>{ const R=[], O=renderer.render, v=new THREE.Vector3(), U=new THREE.Vector3(), UP=new THREE.Vector3(0,1,0); let hits=0, sw=0, pa=null, dmg=[], hs=0, lean={}, snd=[], near=[]; const D=damageEnemy;
  // 命中：渡された威力が、武器と技の決まった値か・減った体力が、決まった倍率（隙 1.2・気絶 1.25・体勢崩れ 1.3）のどれかか・押し出した距離
  damageEnemy=(e,d,k,a,i)=>{ const hp=e.hp, x=e.x, z=e.z, A=P.atk; const r=D(e,d,k,a,i); if(A&&!i?.sz&&i?.mv===A.mv){ hits++; hs=sw+(A!==pa?1:0); const raw=weaponDmg(A.kind)*A.mul, got=hp-e.hp; dmg.push([hs,e.id,+got.toFixed(2),A.id,Math.abs(d-raw)<1e-6&&[1,1.2,1.25,1.3,1.6].some(m=>Math.abs(got-Math.round(d*m))<.01),0]); near.push([dmg.at(-1),e,x,z,hp,got]); } return r; };
  // 音：打撃音の関数に渡された大きさ。火花・破片：命中の処理の中で出した数
  for(const n of ['C','C2s','C2h','C3']){ const S0=NATA_SND[n]; if(!S0) continue; const h=S0.hit; S0.hit=function(w=1,m=false){ snd.push([hs,+w.toFixed(3),!!m]); return h.call(this,w,m); }; }
  let n=0; const parts0=()=>parts.reduce((s,p)=>s+(p.m.visible?1:0),0); let vis0=0;
  renderer.render=(s,c)=>{ const o=O(s,c); if(s===scene&&c===camera&&S.mode==='playing'){ n++; for(const q of near.splice(0)){ if(Math.abs((q[4]-q[1].hp)-q[5])>.01) q[0][4]=false; /* 描いた時の体力でも、減った分が合うか（後から書き戻されていないか） */ q[0][5]=+Math.hypot(q[1].x-q[2],q[1].z-q[3]).toFixed(3); } /* 命中したコマを描いた時に、敵の本当の位置が何 m 動いたか */ const a=P.atk; if(a!==pa){ if(a) sw++; pa=a; } let off=0, top=0; for(const e of enemies) if(!e.removed&&e.m?.g&&dist(e.x,e.z,P.x,P.z)<7){ off=Math.max(off,Math.hypot(e.m.g.position.x-e.x,e.m.g.position.z-e.z)); if(e.state!=='dead'&&e.state!=='broken'&&!(e.poise!=null&&e.poise<e.poiseMax*.3)){ U.set(0,1,0).applyQuaternion(e.m.g.quaternion); const L=U.angleTo(UP); top=Math.max(top,L); if(L>.03){ const w=Math.hypot(e.x-P.x,e.z-P.z)||1, k=(U.x*(e.x-P.x)+U.z*(e.z-P.z))/w/Math.hypot(U.x,U.z); const q=lean[hs+':'+e.id]; if(!q||L>q[0]) lean[hs+':'+e.id]=[+L.toFixed(3),+k.toFixed(2)]; } } }
      if(weaponMesh) weaponMesh.getWorldPosition(v); const r=[+performance.now().toFixed(3),+S.time.toFixed(6),a?.id||null,sw,hits,+v.x.toFixed(4),+v.y.toFixed(4),+v.z.toFixed(4),+off.toFixed(3),+top.toFixed(3),P.weapon,+(P.stagger||0).toFixed(3),__cf1.mode(),hs,parts0()]; if(R.length<30000) R.push(r); } return o; };
  return {take:()=>{ const q={R:R.splice(0),dmg:dmg.splice(0),lean,snd:snd.splice(0),ac:!!AC&&!S.muted}; lean={}; return q; }}; })();0"""


def swings(q):  # 描いたコマ → 一振りごとの、止まった時間・回数・命中。命中と停止は、当てた時の振りの分に数える（次の技が同じコマで始まる事がある）
    R, S = q['R'], {}
    for w, e, d, i, ok, kb in q['dmg']: s = S.setdefault(w, {'技': i, '停止秒': 0., '停止回': 0, '命中': 0, '長い停止': 0., '武器': None, '刃も止まった': True, '威力が正しい': True, '押し出し': [], '傾き': [], '音': [], '粒': 0, '敵': []}); s['命中'] += 1; s['敵'].append(e); s['威力が正しい'] &= ok; s['押し出し'].append(kb); s['傾き'] += [q['lean'][f'{w}:{e}']] if f'{w}:{e}' in q['lean'] else []
    for w, v, m in q['snd']:
        if w in S: S[w]['音'].append(v)
    on = None; now = 0.
    for a, b in zip(R, R[1:]):
        dt, gt = (b[0]-a[0])/1000, b[1]-a[1]
        for w in (a[3], b[3]):
            if w in S and S[w]['武器'] is None: S[w]['武器'] = b[10]
        o = S.get(b[13])
        if o: o['粒'] = max(o['粒'], b[14])
        if gt < dt*.5 and dt > 0 and b[11] <= 0 and o:
            o['停止秒'] += dt-gt; now = now+dt-gt if on == b[13] else dt-gt
            if on != b[13]: o['停止回'] += 1
            on = b[13]; o['長い停止'] = max(o['長い停止'], now)
            if sum((x-y)**2 for x, y in zip(a[5:8], b[5:8]))**.5 > .002: o['刃も止まった'] = False
        else: on = None
    for s in S.values(): s['停止秒'] = round(s['停止秒'], 4); s['長い停止'] = round(s['長い停止'], 4); s['二重の命中'] = len(s['敵']) != len(set(s.pop('敵')))
    return [s for s in S.values() if s['技'] in ('N1', 'N2', 'N3')]


class User(K.User):
    async def begin(s, *a, **k): await super().begin(*a, **k); await ev(s.p, REC); await ev(s.p, '__rec.take();0')
    async def once(s):  # 攻撃を1回だけ押す
        if s.touch: x = await s.p.evaluate("()=>{ const e=[...document.querySelectorAll('button,div')].find(x=>x.textContent.trim()==='攻撃'&&x.getBoundingClientRect().width>20), r=e.getBoundingClientRect(); return [r.left+r.width/2,r.top+r.height/2]; }"); await s.p.touchscreen.tap(*x)
        else: await s.p.mouse.click(380, 165)
    async def whiff(s, mode, where):  # 空振り：敵のいない方へ離れて振る。止まらない事・連続攻撃が続く事
        await s.press('ar7_cf_'+mode, 'ar7f_s1'); await s.walk(1000, back=True); bad = []
        for _ in range(4):
            await ev(s.p, '__rec.take();0'); await s.rows(); b = [330, 60] if not s.touch else None
            for k in range(3):
                if s.touch: x = await s.p.evaluate("()=>{ const e=[...document.querySelectorAll('button,div')].find(x=>x.textContent.trim()==='攻撃'&&x.getBoundingClientRect().width>20), r=e.getBoundingClientRect(); return [r.left+r.width/2,r.top+r.height/2]; }"); await s.p.touchscreen.tap(*x)
                else: await s.p.mouse.click(320, 370)  # 手前（敵と反対の向き）
                await s.wait(300)
            await s.wait(700); q = json.loads(await ev(s.p, 'JSON.stringify(__rec.take())'))
            if not q['dmg']: break
            await s.walk(700, back=True)
        else: s.log.append({'所': where, '候補': mode, '空振り': '敵から離れられなかった', '振り': []}); s.ng.append(f'{where}・{mode}：空振りを確かめられなかった'); return
        R = q['R']; fz = sum((b[0]-a[0])/1000-(b[1]-a[1]) for a, b in zip(R, R[1:]) if (b[1]-a[1]) < (b[0]-a[0])/2000); T = [r[2] for r in R if r[2]]; seq = [x for i, x in enumerate(T) if not i or T[i-1] != x]
        if fz > 1e-3: bad.append(f'空振りなのに {fz:.3f}秒止まった')
        if seq[:3] != ['N1', 'N2', 'N3']: bad.append(f'空振りで三連撃が出ない {seq}')
        s.log.append({'所': where, '候補': mode, '空振り': seq, '停止秒': round(fz, 4), '振り': [], '不合格': bad}); s.ng += [f'{where}・{mode}：{b}' for b in bad]
    async def fight(s, mode, foe, where, moves=False, rounds=2, strong=False, part=None):
        bad, M = [], []; await s.press('ar7_cf_'+mode, 'ar7f_'+foe)
        if moves: M = [m for m in [await s.walk(1300, True), await s.walk(900)] if m]; await s.press('ar7f_'+foe)
        await ev(s.p, '__draw.again();__rec.take();0'); s.px = {}; H, W, Q, N3 = [], [], [], []
        for r in range(rounds):
            H += await s.hit(9, (300, 350, 420)) if r % 2 == 0 else await s.hit(12, 130); q = json.loads(await ev(s.p, 'JSON.stringify(__rec.take())')); w = swings(q); W += w; Q += q['R']
            if r % 2 == 0: T = [x[2] for x in q['R'] if x[2]]; seq = [x for i, x in enumerate(T) if not i or T[i-1] != x]; N3.append(seq.count('N3')); snd = q['ac']
        say = json.loads(await ev(s.p, 'JSON.stringify(__cf1.last())')); n = {'s1': 1, 's3': 3, 's5': 5, 's6': 6}.get(foe, 0); live = foe[0] == 'm'
        if not live and part is None:  # 早押し：当たる前（始まりから約0.1秒）に1回だけ押した分が、残って次の技になるか
            for _ in range(3):
                await ev(s.p, '__rec.take();0'); await s.p.evaluate("()=>{}"); await s.once(); await s.wait(85); await s.once(); await s.wait(1100); q = json.loads(await ev(s.p, 'JSON.stringify(__rec.take())')); T = [x[2] for x in q['R'] if x[2]]; seq = [x for i, x in enumerate(T) if not i or T[i-1] != x]
                if len(seq) < 2 or not q['dmg']: bad.append(f'早押しの入力が消えた：出た技 {seq}（命中 {len(q["dmg"])}）'); break
        if not W: bad.append('命中した振りが無い')
        if not live and min(N3) < 3: bad.append(f'9回押して、第三段が {min(N3)}回しか出ない（3回のはず。受付が消えた）')
        for m in M:
            if m['描かれた動き'] != '改良版PA-R' or min(m['ずれcm'].values()) > .6*max(m['ずれcm'].values()): bad.append(f"{m['動き']}が改良版でない {m['ずれcm']}")
        for i, good in (('N1', '採用版F2'), ('N2', 'D'), ('N3', 'Z')):  # 描かれた動き（AR-7-F と同じ基準・同じ上限）
            L = [h for h in H if h['技'] == i]
            if not L: bad.append(i+' が描かれていない') if not live else None; continue
            for h in L:
                x = sorted(h['ずれcm'].values()); d = h['混ざり終わった後のずれcm']
                if h['描かれた動き'] != good or x[0] > .6*x[1]: bad.append(f"{i} が「{h['描かれた動き']}」で描かれた（期待 {good}、ずれ {h['ずれcm']}、武器 {h['武器']}）")
                elif h['武器'] != 'nata2': bad.append(f"{i}：武器が {h['武器']}")
                elif d is not None and d > K.LIM[good]: bad.append(f"{i}：基準「{good}」から {d}cm")
            if any(h['帯'] is False for h in L): bad.append(i+'：斬撃の帯が正しく描かれていない')
        for w in W:
            first = .05+(1/60 if strong and w['技'] == 'N3' else 0); top = first+1/60+.002  # 設定の長さ〜終わりのコマの端数まで
            if w['二重の命中']: bad.append(f"{w['技']}：1回の振りで同じ敵に2回当たった")
            if not w['威力が正しい']: bad.append(f"{w['技']}：威力が、武器と技の決まった値でない")
            if max(w['押し出し']) > .85: bad.append(f"{w['技']}：敵が {max(w['押し出し'])}m 押し出された（通常攻撃は 0.6m。敵どうしの押し合いを足しても 0.85m まで）")
            if w['武器'] != 'nata2': bad.append(f"武器が {w['武器']}")
            if not w['刃も止まった'] and w['停止秒'] > .03: bad.append(f"{w['技']}：止まっている間に刃が動いた")
            if w['長い停止'] > top: bad.append(f"{w['技']}：1回の停止が {w['長い停止']}秒")
            if mode != 'A' and (w['停止回'] > 1 or w['停止秒'] > top): bad.append(f"{w['技']}：{w['命中']}体に当てて、停止が {w['停止回']}回・{w['停止秒']}秒（{mode} は1回・{top:.3f}秒まで）")
            if w['停止秒'] < first-.002 and not live: bad.append(f"{w['技']}：停止が {w['停止秒']}秒しかない（単体と同じ {first:.3f}秒は残すはず）")
            react = mode == 'C' and part != 'react'
            if react and not live and (len(w['傾き']) < w['命中']-1 or min(x[0] for x in w['傾き'] or [[0]]) < .04): bad.append(f"{w['技']}：C なのに、{w['命中']}体のうち {len(w['傾き'])}体しか傾いていない")
            if react and any(x[1] <= 0 for x in w['傾き']): bad.append(f"{w['技']}：敵が主人公の方へ傾いた {w['傾き']}")
            if not react and not live and w['傾き']: bad.append(f"{w['技']}：{mode} なのに、C の敵の傾きが描かれている")
            tune = mode == 'C' and part != 'sound'
            if snd and w['音'] and not live:
                if tune and w['命中'] >= 2 and any(v > .5 for v in w['音'][1:]) or tune and w['命中'] >= 3 and len(w['音']) >= 3 and min(w['音']) > .37: bad.append(f"{w['技']}：C なのに、2体目からの音が小さくなっていない {w['音']}")
                if not tune and any(v not in (1, .5) for v in w['音']): bad.append(f"{w['技']}：{mode} なのに、音の大きさが変わっている {w['音']}")
            if snd and not w['音']: bad.append(f"{w['技']}：当てたのに音が無い")
            if not strong and w['技'] == 'N3' and w['命中'] >= 4 and not live:  # 火花・破片（同時に見えた数）
                if mode == 'C' and part != 'spark' and w['粒'] > w['命中']*15*.62: bad.append(f"C なのに、火花・破片が減っていない（{w['粒']}）")
                if (mode != 'C' or part == 'spark') and w['粒'] < w['命中']*15*.8: bad.append(f"{mode} なのに、火花・破片が減っている（{w['粒']}）")
        multi = max([w['停止回'] for w in W] or [0])
        if mode == 'A' and n >= 3 and multi < 3: bad.append(f'A なのに、集団での張り直しが起きていない（停止は最大 {multi}回）')
        off = [r[8] for r in Q]
        if not live and max(off or [0]) > (1. if mode == 'C' else .7): bad.append(f'敵の見た目が、本当の位置から {max(off)}m 離れた')
        if off and off[-1] > .02: bad.append(f'敵の見た目が、本当の位置へ戻っていない（{off[-1]}m）')
        if any(r[12] != mode for r in Q): bad.append('部品の状態が、選んだ候補と違う')
        x = await s.texts()
        if not (x['hud'] or '').startswith('比較中：'+WHO[mode]): bad.append(f"遊ぶ画面の表示が違う：{x['hud']}")
        if f'実際に働いているのは {WHO[mode]}' not in (x['stat'] or '') or '※' in (x['stat'] or ''): bad.append(f"パネルの表示が違う：{(x['stat'] or '')[:70]}")
        if W and say and not live and abs(say['ms']/1000-W[-1]['停止秒']) > .02: bad.append(f"画面の停止の秒数（{say['ms']/1000:.3f}）が、描かれた停止（{W[-1]['停止秒']}）と合わない")
        s.log.append({'所': where, '候補': mode, '敵': foe, '振り': W, '攻撃': H, '歩き・走り': M, '見た目の差m': max(off or [0]), '音を確かめた': snd, '画面': x, '不合格': sorted(set(bad))}); s.ng += [f'{where}・{mode}・{foe}：{b}' for b in sorted(set(bad))]


async def fresh(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); await u.fight('A', 's5', '始めてすぐ'); await u.fight('B', 's5', '選ぶ'); await u.fight('C', 's5', '選ぶ', True)
async def single(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); [await u.fight(m, 's1', '単体', rounds=1) for m in 'ABC']
async def six(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); [await u.fight(m, 's6', '6体', rounds=1) for m in 'CBA']
async def wheel(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); await u.press('ar7_cf_B'); await u.p.mouse.move(330, 200); await u.p.mouse.wheel(0, 120); await u.wait(400); await u.p.keyboard.press('1'); await u.wait(300); await u.p.keyboard.press('r'); await u.wait(400); await u.fight('B', 's5', 'ホイール・1・R の後', rounds=1); await u.fight('C', 's3', 'ホイール・1・R の後', rounds=1)
async def again(u):  # AR-7-F の版で遊んだ保存 → この版で「つづきから」→ 読み込み直し → また「つづきから」
    f = (ROOT/'previews/par-n3-ar7f/index.html').read_text(encoding='utf-8'); url = 'http://game.local/previews/par-n3-ar7f/index.html'; HTML[1][u.name] = f; await u.open(f, url); await K.User.begin(u, case='duel1'); await ev(u.p, 'saveGame();0'); a = await u.p.evaluate("()=>localStorage['eiheiji_parN3ar7f_save']"); assert a; await u.p.close(); HTML[1][u.name] = HTML[0]
    await u.open(HTML[0], HOME); await u.begin('#btnContinue'); await u.fight('B', 's5', 'AR-7-F の保存から', rounds=1); await u.shut(True); await u.click('#btnSave'); await u.p.wait_for_timeout(300); await u.reload(); await u.begin('#btnContinue'); await u.fight('A', 's3', '読み込み直して、つづきから', rounds=1); await u.fight('C', 's5', '読み込み直して、つづきから', rounds=1)
    if a != await u.p.evaluate("()=>localStorage['eiheiji_parN3ar7f_save']"): u.ng.append('AR-7-F の版の保存が変わった')
async def phone(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); [await u.fight(m, 's5', 'スマホ縦', rounds=1) for m in 'ABC']
async def dead(u): await u.open(HTML[0], HOME); await u.begin(case='retry'); await u.p.wait_for_timeout(600); await u.click('#btnRetry'); await u.p.wait_for_function("window.__ev(\"S.mode==='playing'&&!P.dead\")"); await u.p.wait_for_timeout(1500); [await u.fight(m, 's5', '倒れて立て直した後', rounds=1) for m in 'BA']
async def quick(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); [await u.fight(m, 's5', '短い', rounds=1) for m in 'ABC']; await u.whiff('B', '短い')
async def whiff(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); [await u.whiff(m, '空振り') for m in 'ABC']
async def strong(u):  # 第三段の演出「改良」・停止「強調」（AR-7 の物）と一緒に使う
    await u.open(HTML[0], HOME); await u.begin(case='duel1'); await u.press('ar7_fx_true', 'ar7_stop_true'); [await u.fight(m, f, '第三段の強調', rounds=1, strong=True) for m, f in (('A', 's1'), ('B', 's1'), ('B', 's5'), ('C', 's5'))]
async def parts(u):  # C の中身を1つずつ切る
    await u.open(HTML[0], HOME); await u.begin(case='duel1')
    for k in ('react', 'sound', 'spark'): await u.press(f'ar7_{k}_false'); await u.fight('C', 's5', f'C の {k} を切', rounds=1, part=k); await u.press(f'ar7_{k}_true')
async def live(u): await u.open(HTML[0], HOME); await u.begin(case='duel1'); [await u.fight(m, f, '動く敵', rounds=2) for m, f in (('B', 'm3'), ('C', 'm5'), ('B', 'mix'))]
CASES = {'fresh': (fresh, K.PC), 'single': (single, K.PC), 'six': (six, K.PC), 'wheel': (wheel, K.PC), 'again': (again, K.PC), 'phone': (phone, K.SP), 'dead': (dead, K.PC), 'whiff': (whiff, K.PC), 'strong': (strong, K.PC), 'parts': (parts, K.PC), 'live': (live, K.PC), 'quick': (quick, K.PC)}
HTML = [None, {}]


async def main():
    from playwright.async_api import async_playwright
    HTML[0] = Path(A[0]).read_text(encoding='utf-8'); names = O.get('only', ','.join(k for k in CASES if k != 'quick')).split(','); sem = asyncio.Semaphore(int(O.get('n', 3)))
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=K.ARGS, chromium_sandbox=False)
        async def one(k):
            async with sem:
                f, scr = CASES[k]; t = time.time(); ctx = await b.new_context(service_workers='block', **scr); u = User(b, ctx, HTML[0], HOME, k, scr is K.SP); u.home = HOME; HTML[1][k] = HTML[0]; await ctx.route('**/*', K.router(ROOT, patch=lambda _: HTML[1][k]))
                try: await f(u)
                except Exception as e: u.ng.append('試験が止まった：'+repr(e)[:300])
                if u.errs: u.ng.append('例外：'+u.errs[0])
                W = [w for l in u.log for w in l['振り']]; print(f"{'合格  ' if not u.ng else '不合格'} {k}（{time.time()-t:.0f}秒、振り {len(W)}回）", flush=True); [print('     ', x[:230], flush=True) for x in u.ng[:7]]; await ctx.close(); return {'場面': k, '不合格': u.ng, '例外': u.errs, '記録': u.log}
        r = await asyncio.gather(*[one(k) for k in names]); await b.close()
    ng = sum(bool(x['不合格']) for x in r); Path(A[1]).write_text(json.dumps({'html': A[0], '結果': r}, ensure_ascii=False)); print(f'場面 {len(r)-ng}/{len(r)} 合格'); sys.exit(1 if ng else 0)

if __name__ == '__main__': asyncio.run(main())
