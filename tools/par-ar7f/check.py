#!/usr/bin/env python3
"""AR-7-F：比較研究版を、利用者と同じ操作（マウス・ホイール・キー・タッチ・画面のボタン）だけで動かし、**本当に描かれた姿**を、測定済みの基準（refs.json）と照らして判定する。候補の処理が呼ばれた回数では合格にしない。
使い方：python3 -B tools/par-ar7f/check.py 調べる.html 出力.json [--only=場面,…] [--shots=フォルダ] [--n=3]
　場面 resume_ar7 は、修正前の公開版（previews/par-n3-ar7）で最初の鉈に替えて保存した物を、調べる版で「つづきから」始める。
判定：描いた瞬間の 体の右手・左手・鉈の先 の位置（主人公から見た）を、同じ攻撃の時計の基準と比べる。第三段＝旧・Y・Z、第一段＝採用版 F2／最初期、第二段＝D／最初期、歩き・走り＝改良版 PA-R／最初期。一番近い基準が期待どおりで、ずれが小さい事。帯＝第一段・第二段は専用の帯（SLF）、第三段は SLASH が描かれている事。
中の値は読むだけ（probe.js）。設定・武器・姿勢を、試験の側から変えない。"""
import asyncio, json, os, re, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT/'tools/par101')); from gamepage import ARGS, ev, router
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
REF = json.loads((ROOT/'docs/par/ar7f/refs.json').read_text()); PROBE = (HERE/'probe.js').read_text(encoding='utf-8')
PC = dict(viewport={'width': 640, 'height': 400}, device_scale_factor=.4); SP = dict(viewport={'width': 390, 'height': 844}, device_scale_factor=.4, is_mobile=True, has_touch=True)
PUB, NEW = 'http://game.local/previews/par-n3-ar7/index.html', 'http://game.local/previews/par-n3-ar7f/index.html'
dist = lambda a, b: sum((x-y)**2 for x, y in zip(a, b))**.5; PART = ('tip', 'rh', 'lh')
# 試験の時計：1回描くごとに、ゲームの時計を 1/60 秒だけ進める（実機の 60コマ/秒と同じ細かさ）。画面のない遅い機械で実時間のまま動かすと、1コマが 0.05〜0.15秒になり、帯が出る短い間のコマが撮れず、結果が機械の混み具合で変わった。待ち時間とクリックの間隔も、この時計で数える。--clock=real で実時間のまま動かす
CLOCK = '''(()=>{ if(window.__clk) return; const raf=window.requestAnimationFrame.bind(window), now=performance.now.bind(performance); let t=now(), q=[], id=1, live=false; const go=()=>{ live=false; t+=1000/60; const L=q; q=[]; for(const [,f] of L) f(t); }; window.requestAnimationFrame=f=>{ q.push([id,f]); if(!live){ live=true; raf(go); } return id++; }; window.cancelAnimationFrame=i=>{ q=q.filter(x=>x[0]!==i); }; performance.now=()=>t; window.__clk=()=>t; })();'''
FINE = O.get('clock') != 'real'


def gap(r, q):  # 描かれた姿 r と基準 q の、右手・左手・鉈の先のずれの平均。坂や段差では両足が届くように腰を下げ、敵や物に当たって前へ進めない時は体が主人公の位置より最大 0.25m 前に出る（どちらも本編の作り）ので、頭の高さをそろえ、前後は頭のずれの 0〜1倍のうち一番合う所で比べる。横と、手・刃・頭の間の形はそろえない
    dy, dz = r['hd'][1]-q['hd'][1], max(-.3, min(.3, r['hd'][2]-q['hd'][2])); return min(sum(dist((r[k][0], r[k][1]-dy, r[k][2]-dz*u), q[k]) for k in PART)/3 for u in (0, .25, .5, .75, 1))


def flip(r):  # KI-23（採用済みの第一段に前からある不具合。index.html だけで再現する）：体が前へ進めない時、振りかぶりの終わり（0.11〜0.155秒）の2〜3コマ、刃が後ろでなく前へ返る。腕の重み armW が 1 を超え（約1.14）、回す向きが逆になる。比べる版のせいではないので、不合格にせず、別に数えて出す
    return r['id'] == 'N1' and .10 < r['t'] < .156 and r['tip'] and r['tip'][2] > .1 and r['tip'][1] > 1.7


def curve(rows, t):  # 基準の時計 t の姿（前後のコマの間）
    for a in rows:
        if abs(a['t']-t) < .0015: return a  # 同じ時刻のコマがある時は、そのまま比べる（60コマ/秒の時計では、ほとんどがこれ。第三段の振り抜きのように速い所も判定できる）
    for a, b in zip(rows, rows[1:]):
        if a['t'] <= t <= b['t'] and b['t'] > a['t']:
            if dist(a['tip'], b['tip']) > .25: return 'fast'  # 1/60秒で刃先が 25cm を超えて動く所は、前後のコマを直線でつなぐと誤差が大きい。判定に使わない（第一段の 0.15〜0.18秒は 2.2m 動く）
            u = (t-a['t'])/(b['t']-a['t']); return {k: [x+(y-x)*u for x, y in zip(a[k], b[k])] for k in (*PART, 'hd')}
    return None  # 基準の外の時刻は比べない


CLASS = {'N1': {'採用版F2': ('old',), '最初期': ('nata1',)}, 'N2': {'D': ('old',), '最初期': ('nata1',)}, 'N3': {'旧': ('old',), 'Y': ('Y',), 'Z': ('Z',)}}; WIN = {'N1': (.09, .30), 'N2': (.06, .32), 'N3': (.14, .34)}
PX = 10  # 帯の色がついた画素（320×200 の絵で）の下限。帯を見えなくした写しでは、いつも 0。正しい版では、1回ごとの中央が 24〜88画素。技ごとに、判定した攻撃の中の一番多い物で見る（刃を真横から見る角度では、帯は細くなる）
MIXED = {'N1': .19, 'N2': .19, 'N3': .16}  # つなげて出した時、前の技の姿から混ぜている間（第一段・第二段 約0.18秒、第三段 0.12〜0.16秒）。種類の見分けには使うが、基準とのずれの上限は、混ざり終わったコマだけで見る
def attack(rows, chained=True):  # 1回の攻撃の、描かれた全コマ → 一番近い基準
    i = rows[0]['id']; lo, hi = WIN[i]; use = [r for r in rows if lo <= r['t'] <= hi and r['tip'] and not r['busy'] and not flip(r)]
    if not use: return None
    err, seen = {}, 0
    for c, src in CLASS[i].items():
        best = 9
        for s in src:
            for p in ('n1', 'n2', 'late', 'normal', 'early', 'f1', 'f2'):
                ref = REF['attack'][s][p][i]
                if not ref: continue
                Q = [curve(ref, r['t']) for r in use]; d = [gap(r, q) for r, q in zip(use, Q) if q and q != 'fast']
                if d and None not in Q: best = min(best, sum(d)/len(d)); seen = max(seen, len(d))  # 基準の中に全部のコマの時刻がある時だけ
        err[c] = round(best*100, 1)
    if not seen: return None
    o = sorted(err, key=err.get); band = 'slf' if i != 'N3' else 'sla'; on = [x['t'] for x in REF['attack'][CLASS[i][o[0]][0]]['n1' if i == 'N1' else 'n2' if i == 'N2' else 'late'][i] if x[band] > 0]; hits = [r for r in rows if r['t'] is not None and on and on[0]+.017 <= r['t'] <= (min(on[-1]-.017, .22) if o[0] in ('Y', 'Z') else min(on[-1]-.017, .30))]  # 帯が出るはずの時刻のコマ。候補の第三段の帯は、設計で 0.235秒から 0.05秒かけて消える（live.js）ので、それより前だけ。第一段・第二段は 0.30秒まで（その後は薄れて消えていく）
    # 帯：出始めの最初の1コマ（点が2つたまるまで描けない）を除き、出るはずのコマに全部描かれ、画面の絵にも色がついている事。第三段は、帯の全部が描かれている事（KI-18 の直し）
    late = hits[1:] if hits and hits[0]['t'] < on[0]+.05 else hits; px = [r['px'] for r in rows if r['px'] is not None]; off = [r['t'] for r in late if not r[band] > 0]; part = [r['full'] for r in late if i == 'N3' and r['full'] is not None and r['full'] < .98]
    okband = None if not late else not off and not part
    ref = REF['attack'][CLASS[i][o[0]][0]]; W = [(round(min(gap(r, q) for q in Q)*100, 1), r['t'], r['turn'], r['sp']) for r in use for Q in [[q for p in ref.values() if p[i] for q in [curve(p[i], r['t'])] if q and q != 'fast']] if Q]
    done = [w[0] for w in W if not chained or w[1] >= MIXED[i]]
    return {'技': i, '描かれた動き': o[0], 'ずれcm': err, '混ざり終わった後のずれcm': round(sum(done)/len(done), 1) if done else None, 'コマ': seen, '一番ずれたコマ': max(W) if W else None, '頭の高さm': round(min(r['hd'][1] for r in use), 2), '帯': okband, '帯の画素': max(px) if px else None, '帯の問題': [*[f'{t}秒に無い' for t in off], *[f'一部だけ {x}' for x in part]], '刃の返り（KI-23）のコマ': sum(bool(flip(r)) for r in rows), '見えている': all(r['v'] for r in rows), '武器': rows[0]['w'], '高さm': round(max(r['tip'][1] for r in use), 2)}


def move(rows):  # 歩き・走り → 改良版か最初期か（鉈の先と右手の平均の位置）
    L = [r for r in rows if not r['id'] and not r['ph'] and not r['busy'] and r['tip'] and r['sp'] > .5]
    if len(L) < 4: return None
    m = lambda R, k: [sum(x[k][q] for x in R)/len(R) for q in range(3)]; kind = 'run' if sorted(r['sp'] for r in L)[len(L)//2] > 3 else 'walk'
    M = {k: m(L, k) for k in (*PART, 'hd')}; err = {c: round(min(gap(M, {k: m(REF['move'][s][q], k) for k in (*PART, 'hd')}) for q in (('run', 'crun') if kind == 'run' else ('walk', 'cwalk')))*100, 1) for c, s in (('改良版PA-R', 'old'), ('最初期', 'nata1'))}
    return {'動き': '走り' if kind == 'run' else '歩き', '描かれた動き': min(err, key=err.get), 'ずれcm': err, 'コマ': len(L), '速さ': round(sorted(r['sp'] for r in L)[len(L)//2], 2), '武器': L[-1]['w']}


LIM = {'採用版F2': 25, 'D': 25, 'Y': 8, 'Z': 8, '旧': 15}  # 1回ごとの、基準とのずれの上限（cm）。第一段・第二段は、敵に当たって前へ進めない時に腕の形が最大 23cm 変わる（KI-23 と同じ原因）。最初期の動きとは 76cm 以上違う
MID = {'採用版F2': 6, 'D': 3, 'Y': 2, 'Z': 2, '旧': 5} if FINE else {'採用版F2': 6, 'D': 6, 'Y': 5, 'Z': 5, '旧': 10}  # 中央の値の上限（cm）。1回ごとの上限を広くした分、動き全体のずれはこちらで見る。どの攻撃も、次に近い基準の 0.6倍以下も求める
# 旧の上限は初め 50cm にして「1コマの長さに左右される」と書いていたが、誤り。前の AR-7 の試遊版では、比較試作（ATK_PROTO.on）の体の動きが旧第三段に混ざり、右手が 60〜115cm・頭が 34〜60cm 違っていた（刃先は 7cm 以内）。この上限で見つけられる


class User:
    def __init__(s, b, ctx, html, url, name, touch=False): s.b, s.ctx, s.html, s.url, s.name, s.touch, s.log, s.ng, s.errs, s.mark, s.px = b, ctx, html, url, name, touch, [], [], [], 0, {}
    async def open(s, html=None, url=None):
        s.html, s.url = html or s.html, url or s.url; s.p = await s.ctx.new_page(); p = s.p; p.set_default_timeout(150000); p.on('pageerror', lambda e: s.errs.append(str(e)[:200])); await p.goto(s.url, timeout=150000); await s.title()
    async def title(s): await s.p.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'&&$('fatal').hidden\")"); await s.p.wait_for_function("document.getElementById('ar7Panel')"); await s.p.wait_for_timeout(500); await s.p.evaluate(CLOCK) if FINE else None
    async def wait(s, ms):  # ゲームの時計で待つ
        if not FINE: return await s.p.wait_for_timeout(ms)
        t = await s.p.evaluate('()=>window.__clk()')
        for _ in range(6000):
            if await s.p.evaluate('()=>window.__clk()') >= t+ms: return
            await s.p.wait_for_timeout(8)
    async def reload(s): await s.p.reload(); await s.title()
    async def click(s, sel):
        await s.p.evaluate("q=>{ const e=document.querySelector(q); for(let d=e.closest('details');d;d=d.parentElement.closest('details')) d.open=true; e.scrollIntoView({block:'center'}); }", sel); await s.p.wait_for_timeout(80); await (s.p.tap(sel) if s.touch else s.p.click(sel))
    async def begin(s, btn='#btnNew', case=None):
        if case: await s.p.evaluate("c=>{ const q=document.getElementById('shopCheckCase'); q.value=c; q.dispatchEvent(new Event('change',{bubbles:true})); }", case)
        await s.click(btn)
        for i in range(120):
            m = await ev(s.p, 'S.mode')
            if m == 'dialog': await s.p.keyboard.press('e')
            if m in ('playing', 'dead') and i > 4: break
            await s.p.wait_for_timeout(200)
        await ev(s.p, PROBE+'\n;0'); await s.wait(500); s.mark = 0
    async def shut(s, on):
        for _ in range(3):
            if (not await s.p.evaluate("()=>document.getElementById('pause').hidden")) == on: return
            if s.touch and on: await s.p.evaluate("()=>{ const e=[...document.querySelectorAll('button,div')].find(x=>x.textContent.trim()==='止める'&&x.getBoundingClientRect().width>10); e&&e.click(); }")
            if not (s.touch and on) or (await s.p.evaluate("()=>document.getElementById('pause').hidden")) == on: await s.p.keyboard.press('Escape')
            for _ in range(40):
                await s.p.wait_for_timeout(100)
                if (not await s.p.evaluate("()=>document.getElementById('pause').hidden")) == on: return
        raise RuntimeError('一時停止が'+('開かない' if on else '閉じない'))
    async def press(s, *ids):
        await s.shut(True)
        for i in ids: await s.click('#'+i); await s.p.wait_for_timeout(150)
        await s.shut(False); await s.wait(700)
    async def rows(s): R = json.loads(await ev(s.p, f'JSON.stringify(__draw.rows({s.mark}))')); s.mark += len(R); return R
    async def walk(s, ms=900, slow=False, back=False):
        await s.rows()
        if s.touch:  # 画面の左下をなぞる（本物のタッチ）
            c = await s.ctx.new_cdp_session(s.p) if hasattr(s.ctx, 'new_cdp_session') else None; w, h = SP['viewport'].values(); x, y = w*.25, h*.62
            await s.p.evaluate("([x,y,r])=>{ const cv=document.elementFromPoint(x,y), f=(t,X,Y)=>{ const o=new Touch({identifier:7,target:cv,clientX:X,clientY:Y}); cv.dispatchEvent(new TouchEvent(t,{bubbles:true,cancelable:true,touches:t==='touchend'?[]:[o],targetTouches:t==='touchend'?[]:[o],changedTouches:[o]})); cv.dispatchEvent(new PointerEvent({touchstart:'pointerdown',touchmove:'pointermove',touchend:'pointerup'}[t],{bubbles:true,cancelable:true,pointerId:7,pointerType:'touch',isPrimary:true,clientX:X,clientY:Y,buttons:1})); }; window.__t=f; f('touchstart',x,y); f('touchmove',x,y-r); }", [x, y, (22 if slow else 60)*(-1 if back else 1)]); await s.wait(ms); await s.p.evaluate("([x,y])=>window.__t('touchend',x,y)", [x, y-40])
        else:
            if slow: await s.p.keyboard.down('Shift')
            await s.p.keyboard.down('s' if back else 'w'); await s.wait(ms); await s.p.keyboard.up('s' if back else 'w')
            if slow: await s.p.keyboard.up('Shift')
        await s.wait(300); return move(await s.rows())
    async def hit(s, n=12, gap=130):
        await s.rows(); b = await s.p.evaluate("()=>{ const e=[...document.querySelectorAll('button,div')].find(x=>x.textContent.trim()==='攻撃'&&x.getBoundingClientRect().width>20); if(!e) return null; const r=e.getBoundingClientRect(); return [r.left+r.width/2,r.top+r.height/2]; }") if s.touch else None
        for k in range(n): await (s.p.touchscreen.tap(*b) if b else s.p.mouse.click(380, 165)); await s.wait(gap[k % len(gap)] if isinstance(gap, tuple) else gap)
        await s.wait(1100); R = await s.rows(); G = {}
        for r in R:
            if r['id'] in WIN and r['px'] is not None: s.px[r['id']] = max(s.px.get(r['id'], 0), r['px'])  # 帯の画素は、種類の判定に使えない（途中で切れた）攻撃の分も数える
            if r['id'] in WIN and not (r['mode'] != 'playing'): G.setdefault(r['n'], []).append(r)
        L = list(G.values()); return [x for x in (attack(g, k > 0 and g[0]['time']-L[k-1][-1]['time'] < .6) for k, g in enumerate(L)) if x]
    async def texts(s): return await s.p.evaluate("()=>({hud:document.getElementById('ar7Hud')&&!document.getElementById('ar7Hud').hidden?document.getElementById('ar7HudT').textContent:null,stat:document.getElementById('ar7Stat')?.textContent||document.getElementById('ar7Now')?.textContent,want:[...document.querySelectorAll('#ar7Main button')].filter(b=>b.getAttribute('aria-pressed')==='true').map(b=>b.id.slice(7))})")
    # 1つの候補について、歩き・走り・三連撃を描かせて判定する
    async def judge(s, want, where, moves=True):
        e = {'旧': '旧', 'Y': 'Y', 'Z': 'Z'}[want]; bad = []; M = []
        if moves: M = [m for m in [await s.walk(1300, True), await s.walk(900)] if m]
        await s.press('ar7f_near'); await ev(s.p, '__draw.again();0'); s.px = {}; H = []
        for k in range(6):  # 判定できるコマがそろうまで（多くて6回）。間をあけた押し方と、連打を交互に（連打だと、第一段・第二段は帯が出る前に次へ移る）
            h = await (s.hit() if k % 2 else s.hit(9, (300, 350, 420))); n1 = [x for x in h if x['技'] == 'N1']; stuck = bool(n1) and 2*sum(x['刃の返り（KI-23）のコマ'] > 0 for x in n1) >= len(n1); H += [{**x, '体が進めない所': stuck} for x in h]
            if stuck: await s.walk(700, back=True); await s.press('ar7f_near'); continue  # 壁ぎわなどで体が前へ進めず、KI-23 が続く時は、利用者がするように離れて続ける。その間の攻撃も、動きの種類・武器・1回ごとの上限は見る（中央の値だけ除く）
            if sum(h['技'] == 'N3' for h in H) >= 3 and all(sum(h['技'] == i and not h['体が進めない所'] and h['帯'] is not None and h['混ざり終わった後のずれcm'] is not None for h in H) >= 2 and s.px.get(i, 0) >= PX for i in WIN): break
        if moves and not M: bad.append('歩き・走りを描いたコマが足りない')
        for m in M:
            if min(m['ずれcm'].values()) > .6*max(m['ずれcm'].values()): bad.append(f"{m['動き']}：改良版か最初期か、はっきりしない {m['ずれcm']}")
            if m['描かれた動き'] != '改良版PA-R': bad.append(f"{m['動き']}が最初期の動き（武器 {m['武器']}）")
        for i, good in (('N1', '採用版F2'), ('N2', 'D'), ('N3', e)):
            L = [h for h in H if h['技'] == i]
            if not L: bad.append(i+' が描かれていない'); continue
            for h in L:
                x = sorted(h['ずれcm'].values()); d = h['混ざり終わった後のずれcm']
                if h['描かれた動き'] != good: bad.append(f"{i} が「{h['描かれた動き']}」で描かれた（期待 {good}、武器 {h['武器']}、ずれ {h['ずれcm']}）")
                elif h['武器'] != 'nata2': bad.append(f"{i}：武器が {h['武器']}")
                elif x[0] > .6*x[1]: bad.append(f"{i}：どの動きか、はっきりしない {h['ずれcm']}")
                elif d is not None and d > LIM[good]: bad.append(f"{i}：混ざり終わった後も、基準「{good}」から {d}cm 離れている")
                if not h['見えている']: bad.append(i+'：体か鉈が消えたコマ')
            D = sorted(h['混ざり終わった後のずれcm'] for h in L if h['描かれた動き'] == good and h['混ざり終わった後のずれcm'] is not None and not h['体が進めない所'])
            if D and good in MID and D[(len(D)-1)//2] > MID[good]: bad.append(f'{i}：基準「{good}」とのずれの中央の値が {D[(len(D)-1)//2]}cm（上限 {MID[good]}）')
            if any(h['帯'] is False for h in L): bad.append(f"{i}：帯が出るはずのコマに、斬撃の帯が正しく描かれていない {[h['帯の問題'] for h in L if h['帯'] is False]}")
            if not any(h['帯'] for h in L): bad.append(i+'：斬撃の帯を確かめられるコマが無い')
            elif s.px.get(i, 0) < PX: bad.append(f"{i}：帯が、画面の絵に見えていない（一番多い時で {s.px.get(i, 0)}画素）")
            if not any(h['混ざり終わった後のずれcm'] is not None for h in L): bad.append(i+'：混ざり終わった後のコマが無い')
        if not any(h['技'] == 'N1' and not h['体が進めない所'] for h in H): bad.append('第一段：体が進む所での攻撃が1回も無い（刃の返り KI-23 が毎回続く）')
        t = await s.texts()
        if t['hud'] is not None or 'ar7Hud' in s.html or s.url.find('par-n3-ar7f') >= 0:  # 画面の表示も、描かれた物と同じか（表示が無かった前の公開版では見ない）
            name = {'旧': '旧第三段', 'Y': 'Y（前回の候補）', 'Z': 'Z（今回の候補）'}[want]
            if not (t['hud'] or '').startswith('比較中：'+name): bad.append(f"遊ぶ画面の表示が「比較中：{name}」でない：{t['hud']}")
            if f'実際に動いているのは {name}' not in (t['stat'] or '') or '※' in (t['stat'] or ''): bad.append(f"パネルの表示が {name} でない：{(t['stat'] or '')[:60]}")
            if f"三段目 {want}" not in (t['stat'] or ''): bad.append(f"「直前に出た動き」の三段目が {want} でない：{(t['stat'] or '')[-40:]}")
            if t['want'] and t['want'] != [{'旧': 'old'}.get(want, want)]: bad.append(f"押されて見えるボタンが違う：{t['want']}")
        s.log.append({'所': where, '候補': want, '歩き・走り': M, '攻撃': H, '帯の画素の最大': s.px, '画面': t, '不合格': sorted(set(bad))}); s.ng += [where+'・'+want+'：'+x for x in sorted(set(bad))]
        if O.get('shots'): Path(O['shots']).mkdir(parents=True, exist_ok=True); await s.p.screenshot(path=f"{O['shots']}/{s.name}-{len(s.log)}.jpg", type='jpeg', quality=75)
    async def three(s, where, order=('旧', 'Y', 'Z')):
        for i, w in enumerate(order): await s.press('ar7_n3_'+{'旧': 'old', 'Y': 'Y', 'Z': 'Z'}[w]); await s.judge(w, where, moves=i == len(order)-1)


async def fresh(u): await u.open(); await u.begin(case='duel1'); await u.judge('Z', '始めた直後'); await u.three('一時停止から選ぶ')
async def start(u): await u.open(); await u.begin(case='duel1'); await u.judge('Z', '始めた直後')
async def three(u): await u.open(); await u.begin(case='duel1'); await u.three('一時停止から選ぶ')
async def wheel(u):  # 遊んでいる時のホイール・数字キー・R・持ち物
    await u.open(); await u.begin(case='duel1'); await u.p.mouse.move(330, 200); await u.p.mouse.wheel(0, 120); await u.p.wait_for_timeout(500); await u.judge('Z', 'ホイール1目盛りの後'); await u.p.keyboard.press('1'); await u.p.wait_for_timeout(400); await u.three('数字キー1の後', ('旧', 'Y')); await u.p.keyboard.press('r'); await u.p.wait_for_timeout(400); await u.judge('Y', 'R キーの後', False)
async def other(u):  # 別の武器にしてから比べる
    await u.open(); await u.begin(case='duel1'); await u.press('ar7w_axeIron'); u.log.append({'所': '斧に替えた', '画面': await u.texts()}); await u.press('ar7w_spear'); await u.three('別の武器に替えた後', ('Y', 'Z'))
async def reload(u): await u.open(); await u.begin(case='duel1'); await u.press('ar7_n3_Y'); await u.p.mouse.wheel(0, 120); await u.p.wait_for_timeout(300); await u.shut(True); await u.click('#btnSave') if await u.p.evaluate("()=>!!document.getElementById('btnSave')") else None; await u.p.wait_for_timeout(400); await u.reload(); await u.begin('#btnContinue'); await u.judge('Z', '読み込み直して、つづきから'); await u.three('つづきから、選ぶ', ('旧',))
async def resume(u):  # 修正前の公開版で、最初の鉈にして保存 → 調べる版で「つづきから」
    pub = (ROOT/'previews/par-n3-ar7/index.html').read_text(encoding='utf-8'); mine = u.html; await u.open(pub, PUB); await u.begin(case='duel1'); await u.p.mouse.move(330, 200); await u.p.mouse.wheel(0, 120); await u.p.wait_for_timeout(500); await ev(u.p, 'saveGame();0'); a = await u.p.evaluate("()=>localStorage['eiheiji_parN3ar7_save']"); assert json.loads(a)['weapon'] == 'nata1'; await u.p.close() if hasattr(u.p, 'close') else None
    await u.open(mine, u.home); await u.begin('#btnContinue'); await u.judge('Z', '前の版の保存（最初の鉈）から再開'); await u.three('再開の後、選ぶ', ('Y',))
    if u.home != PUB: b = await u.p.evaluate("()=>localStorage['eiheiji_parN3ar7_save']"); u.log.append({'所': '前の版の保存', '元のまま': a == b}); u.ng += [] if a == b else ['前の版の保存が変わった']
async def dead(u): await u.open(); await u.begin(case='retry'); await u.p.wait_for_timeout(600); u.log.append({'所': '倒れた画面', 'mode': await ev(u.p, 'S.mode')}); await u.click('#btnRetry'); await u.p.wait_for_function("window.__ev(\"S.mode==='playing'&&!P.dead\")"); await u.p.wait_for_timeout(1500); await u.judge('Z', '倒れて、拠点で立て直した後', False); await u.three('立て直した後、選ぶ', ('旧',))
async def phone(u): await u.open(); await u.begin(case='duel1'); await u.judge('Z', 'スマホ縦・始めた直後'); await u.three('スマホ縦・選ぶ', ('旧', 'Y'))
async def phoneswap(u):  # スマホの「持替」を押した後
    await u.open(); await u.begin(case='duel1'); await u.p.evaluate("()=>{ const e=document.getElementById('tbSwap'), r=e.getBoundingClientRect(); window.__sw=[r.left+r.width/2,r.top+r.height/2]; }"); await u.p.touchscreen.tap(*await u.p.evaluate('()=>window.__sw')); await u.p.wait_for_timeout(500); await u.judge('Z', 'スマホの「持替」の後'); await u.three('「持替」の後、選ぶ', ('旧',))
async def unlock(u):  # 武器の固定を外して、最初の鉈へ替えた時：黙って旧い動きで検収させず、理由を出すか。その場のボタンで戻れるか
    await u.open(); await u.begin(case='duel1'); await u.press('ar7Lock'); await u.p.mouse.move(330, 200); await u.p.mouse.wheel(0, 120); await u.p.wait_for_timeout(900); t = await u.texts(); await u.shut(True); await u.p.wait_for_timeout(500); t2 = await u.texts(); u.log.append({'所': '固定を外してホイール', '武器': await ev(u.p, 'P.weapon'), '遊ぶ画面': t, '一時停止': t2})
    if await ev(u.p, 'P.weapon') != 'nata1': u.ng.append('固定を外しても持ち替えられない')
    if '比較できません' not in (t['hud'] or '') or '鉈' not in (t['hud'] or ''): u.ng.append(f"遊ぶ画面に、比べられない理由が出ない：{t['hud']}")
    if '比較できません' not in t2['stat'] or t2['want']: u.ng.append(f"一時停止で、候補が動いているように見える：{t2['want']} {t2['stat'][:60]}")
    if O.get('shots'): await u.p.screenshot(path=f"{O['shots']}/unlock-bad-pause.jpg", type='jpeg', quality=80)
    await u.shut(False); await u.p.wait_for_timeout(500)
    if O.get('shots'): await u.p.screenshot(path=f"{O['shots']}/unlock-bad.jpg", type='jpeg', quality=80)
    await u.p.click('#ar7HudB'); await u.p.wait_for_timeout(700); await u.judge('Z', '「比較の条件に戻す」を押した後')
CASES = {'unlock': (unlock, PC), 'fresh': (fresh, PC), 'start': (start, PC), 'three': (three, PC), 'wheel': (wheel, PC), 'other': (other, PC), 'reload': (reload, PC), 'resume_ar7': (resume, PC), 'dead': (dead, PC), 'phone': (phone, SP), 'phone_swap': (phoneswap, SP)}


async def main():
    from playwright.async_api import async_playwright
    html = Path(A[0]).read_text(encoding='utf-8'); home = NEW if 'eiheiji_parN3ar7f_' in html else PUB; names = O.get('only', ','.join(k for k in CASES if k not in ('start', 'three'))).split(','); sem = asyncio.Semaphore(int(O.get('n', 3)))
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        async def one(k):
            async with sem:
                f, scr = CASES[k]; t = time.time(); ctx = await b.new_context(service_workers='block', **scr); u = User(b, ctx, html, home, k, scr is SP); u.home = home; rt = router(ROOT, patch=lambda _: u.html); await ctx.route('**/*', rt)
                try: await f(u)
                except Exception as e: u.ng.append('試験が止まった：'+repr(e)[:300])
                if u.errs: u.ng.append('例外：'+u.errs[0])
                print(f"{'合格  ' if not u.ng else '不合格'} {k}（{time.time()-t:.0f}秒、攻撃 {sum(len(x.get('攻撃', [])) for x in u.log)}回を判定）", flush=True); [print('     ', x[:230], flush=True) for x in u.ng[:7]]; await ctx.close(); return {'場面': k, '不合格': u.ng, '例外': u.errs, '記録': u.log}
        r = await asyncio.gather(*[one(k) for k in names]); await b.close()
    Path(A[1]).write_text(json.dumps({'html': A[0], '結果': r}, ensure_ascii=False, indent=1)); H = [h for x in r for l in x['記録'] for h in l.get('攻撃', [])]; n1 = [h for h in H if h['技'] == 'N1']; print(f"第一段 {len(n1)}回のうち、刃の返り（前からある KI-23）が描かれた物 {sum(h['刃の返り（KI-23）のコマ'] > 0 for h in n1)}回"); ng = sum(bool(x['不合格']) for x in r); print(f'場面 {len(r)-ng}/{len(r)} 合格、描かれた攻撃 {len(H)}回'); sys.exit(1 if ng else 0)

if __name__ == '__main__': asyncio.run(main())
