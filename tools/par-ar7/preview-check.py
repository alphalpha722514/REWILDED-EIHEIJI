#!/usr/bin/env python3
"""AR-7：比較研究版（preview.py の出力）を Chromium で開き、タイトルから本物の入力（マウス・キー・タッチ）で始めて、切り替え・敵の出し直し・攻撃の途中の切り替え・保存のキー・例外を確かめる。
使い方：python3 -B tools/par-ar7/preview-check.py 比較研究版.html 出力フォルダ [pc,sp]"""
import asyncio, json, sys
from pathlib import Path
from play import ARGS, ev, router, SCREENS, ROOT


async def one(b, src, screen, out):
    R = {'screen': screen, 'errors': [], 'ng': []}; ctx = await b.new_context(service_workers='block', **SCREENS[screen]); ok = lambda c, m: None if c else R['ng'].append(m)
    await ctx.route('**/*', router(ROOT, patch=lambda _: src)); page = await ctx.new_page(); page.set_default_timeout(100000); page.on('pageerror', lambda e: R['errors'].append(str(e)[:300])); page.on('console', lambda m: R['errors'].append('console '+m.text[:200]) if m.type == 'error' and 'WebGL' not in m.text and 'Failed to load' not in m.text else None)
    await page.add_init_script("if(!localStorage.getItem('eiheiji_vs_beasts_v010')){ localStorage.setItem('eiheiji_vs_beasts_v010','本編の保存の代わり');localStorage.setItem('eiheiji_parN2_x','ほかの試遊版の代わり'); }")
    await page.goto('http://game.local/index.html'); await page.wait_for_function("window.__ev && window.__ev(\"S.mode==='title' && $('fatal').hidden\")"); await page.wait_for_function("document.getElementById('ar7Panel')")
    tap = (lambda s: page.tap(s)) if screen == 'sp' else (lambda s: page.click(s)); R['title'] = await page.evaluate('()=>document.title'); await page.screenshot(path=f'{out}/{screen}-title.jpg', type='jpeg', quality=80)
    R['始めるボタン'] = await page.evaluate("()=>{ const L=[...document.querySelectorAll('button')].filter(b=>b.getBoundingClientRect().width>20&&!b.disabled), b=L.find(x=>/始/.test(x.textContent))||L[0]; b.click(); return b.textContent.trim().slice(0,30); }")
    await page.wait_for_function("window.__ev(\"S.mode==='playing'\")"); await page.wait_for_timeout(1500)
    for _ in range(12):  # 始めの会話を、本物の入力で送る
        if not await ev(page, "!!(typeof dlgCur!=='undefined'&&dlgCur)||S.mode==='dialog'"): break
        await page.keyboard.press('e'); await page.wait_for_timeout(120)
    R['始めの武器'] = await ev(page, 'P.weapon'); ok(R['始めの武器'] == 'nata2', '始めの武器が鍛えた鉈ではない'); ok(await ev(page, 'S.mode') == 'playing', '遊べる状態にならない'); vw, vh = SCREENS[screen]['viewport'].values()
    btn = await page.evaluate("()=>{ const e=[...document.querySelectorAll('button,div')].find(x=>x.textContent.trim()==='攻撃'&&x.getBoundingClientRect().width>20); if(!e) return null; const r=e.getBoundingClientRect(); return [r.left+r.width/2,r.top+r.height/2]; }") if screen == 'sp' else None
    hit = (lambda: page.touchscreen.tap(*btn)) if btn else (lambda: page.mouse.click(vw/2+40, vh/2-60))
    await ev(page, "(()=>{ window.__pv={ids:[],bad:0,foes:null,hits:[]}; let p=null; const f=animatePlayer; animatePlayer=(...a)=>{ const r=f(...a); const x=P.atk; if(x&&x!==p){ __pv.ids.push(x.id); p=x; } if(!pm.skin.skeleton.bones.every(b=>b.quaternion.toArray().every(isFinite))||!pm.g.visible&&!(P.stagger>0)) __pv.bad++; return r; }; const d=damageEnemy; damageEnemy=(...a)=>{ __pv.hits.push([P.atk?.id,Math.round(a[1])]); return d(...a); }; })();0")
    async def pause(on):
        for _ in range(4):
            if (not await page.evaluate("()=>document.getElementById('pause').hidden")) == on: return
            await page.keyboard.press('Escape')
            for _ in range(60):  # 機械が混んでいる時は、画面の更新が遅れる。変わるまで待ってから、次のキーを押す
                await page.wait_for_timeout(100)
                if (not await page.evaluate("()=>document.getElementById('pause').hidden")) == on: return
        raise RuntimeError('一時停止の画面が'+('開かない' if on else '閉じない')+' '+await ev(page, "JSON.stringify({mode:S.mode,hp:P.hp,dead:P.dead,foes:enemies.filter(e=>!e.removed&&e.mode==='duel').length,shown:[...document.querySelectorAll('.ov')].filter(o=>!o.hidden).map(o=>o.id)})"))
    async def use(i): await page.evaluate("i=>{ const e=document.getElementById(i); for(let d=e.closest('details');d;d=d.parentElement.closest('details')) d.open=true; e.scrollIntoView({block:'center'}); }", i); await page.wait_for_timeout(60); await tap('#'+i)
    async def use_near(): await pause(True); await use('ar7f_near'); await pause(False); await page.wait_for_timeout(400)
    async def fight(tag, n=8, gap=170, wait=900):
        l0 = await ev(page, '__ar7Live.log().length'); await ev(page, '__pv.ids=[];__pv.hits=[];0')
        for _ in range(n): await hit(); await page.wait_for_timeout(gap)
        await page.wait_for_timeout(wait); r = json.loads(await ev(page, f"JSON.stringify({{ids:[...new Set(__pv.ids)],n3:__pv.ids.filter(x=>x==='N3').length,cand:__ar7Live.log().slice({l0}).filter(e=>'N3from' in e).length,hits:__pv.hits.length,bad:__pv.bad,mode:S.mode}})")); R[tag] = r; ok(not r['bad'], tag+'：体が消えた・数値が壊れた'); ok(r['mode'] == 'playing', tag+'：遊べない'); return r
    pos = "JSON.stringify(enemies.filter(e=>!e.removed&&e.mode==='duel').map(e=>[e.type,+(e.x-P.x).toFixed(2),+(e.z-P.z).toFixed(2)]))"
    # 並んだ動かない敵で、Z・Y・旧を順に比べる
    for who, cand in (('Z', True), ('Y', True), ('old', False), ('Z', True)):
        await pause(True); await use('ar7_n3_'+who); await use('ar7f_near'); R['いまの設定 '+who] = await page.evaluate("()=>document.getElementById('ar7Now').textContent"); ok(await page.evaluate("i=>document.getElementById(i).getAttribute('aria-pressed')", 'ar7_n3_'+who) == 'true', who+'：選んだ印が付かない')
        if who == 'Z' and '一時停止の画面' not in R: await page.evaluate("document.getElementById('ar7Panel').scrollIntoView({block:'start'})"); R['一時停止の画面'] = await page.evaluate("()=>[...document.querySelectorAll('#ar7Panel button')].map(b=>{ const r=b.getBoundingClientRect(); return [b.textContent,Math.round(r.width),Math.round(r.height)]; })"); await page.screenshot(path=f'{out}/{screen}-panel.jpg', type='jpeg', quality=85)
        await pause(False); await page.wait_for_timeout(500); p0 = await ev(page, pos); r = await fight('動かない敵 '+who); ok(r['n3'] > 0, who+'：第三段が出ない'); ok(r['hits'] > 0, who+'：当たらない'); ok((r['cand'] > 0) == cand, who+'：第三段の中身が選んだ物と違う')
        ok(await ev(page, '__ar7Switch.pending()') == 0, who+'：切り替えが終わらない'); await pause(True); await use('ar7Foe'); await pause(False); await page.wait_for_timeout(400); p1 = await ev(page, pos); ok(p0 == p1, f'{who}：出し直した敵が同じ場所でない {p0[:90]} → {p1[:90]}')
    # 追加の切り替えを全部入れて戦う → 途中で候補を替える → 敵を替える
    await pause(True)
    for i in ('ar7_ki15_false', 'ar7_fx_true', 'ar7_stop_true', 'ar7_bal_B', 'ar7_ki18_art'): await use(i)
    R['追加の切り替え'] = await page.evaluate("()=>document.getElementById('ar7Now').textContent"); await page.screenshot(path=f'{out}/{screen}-extra.jpg', type='jpeg', quality=85); await pause(False); await fight('演出・停止・集団B・帯'); R['演出の設定'] = await ev(page, 'JSON.stringify([__ar7Fx.opt(),__ki18.mode(),__ki15.mode?.()])'); ok('"fx":true' in R['演出の設定'] and '"art"' in R['演出の設定'], '追加の切り替えが効いていない')
    for who in ('Y', 'old', 'Z'):  # 攻撃の途中で一時停止して替える
        for _ in range(4): await hit(); await page.wait_for_timeout(150)
        await pause(True); mid = await ev(page, 'P.atk?.id||null'); await use('ar7_n3_'+who); await pause(False); await page.wait_for_timeout(1500); ok(await ev(page, '__ar7Switch.pending()') == 0, '途中の切り替えが終わらない'); await fight('途中で切り替え→'+who+'（'+str(mid)+'）', 5)
    # 攻撃の途中で替えて、休まずに連打する（待たされ続けないか）
    for who, cand in (('old', False), ('Z', True)):
        for _ in range(2): await hit(); await page.wait_for_timeout(120)
        await pause(True); await use('ar7_n3_'+who); await pause(False); t = 0
        while await ev(page, '__ar7Switch.pending()') and t < 40: await hit(); await page.wait_for_timeout(120); t += 1
        R['連打しながら切り替え→'+who] = f'{t} 回押す間に終わった'; ok(t < 14, '連打すると切り替わらない'); await use_near(); r = await fight('連打の切り替えの後 '+who); ok(r['n3'] > 0 and (r['cand'] > 0) == cand, '連打の切り替えの後、選んだ第三段でない')
    # 建物の中では敵を出し直せない（外の座標へ飛ばされない）
    x0 = await ev(page, "(()=>{ if(typeof P3A==='undefined') return null; P3A.inside=true; const x=[P.x,P.z]; document.getElementById('ar7Foe').click(); return JSON.stringify(x); })()"); await page.wait_for_timeout(500); x1 = await ev(page, "(()=>{ const x=JSON.stringify([P.x,P.z]); P3A.inside=false; return x; })()"); ok(x0 is None or x0 == x1, f'建物の中で出し直すと、場所が動く {x0}→{x1}')
    for k in ('m1', 'w1', 'mix'): await pause(True); await use('ar7f_'+k); await pause(False); await page.wait_for_timeout(300); R['敵 '+k] = await ev(page, pos); await fight('戦い '+k, 10, 200, 400)
    # 倒れた後に、画面のボタンでやり直して、切り替えと攻撃を続けられるか（戦いの途中で倒れていれば、そのまま使う）
    if not await ev(page, 'P.dead'): await ev(page, "(()=>{ P.hp=0; playerDie('試験'); })();0")
    await page.wait_for_function("window.__ev(\"S.mode==='dead'\")"); await page.wait_for_timeout(600); R['倒れた画面'] = await page.evaluate("()=>[...document.querySelectorAll('#dead button')].filter(b=>b.getBoundingClientRect().width>20).map(b=>b.textContent.trim())"); await tap('#dead button'); await page.wait_for_function("window.__ev(\"S.mode==='playing'&&!P.dead\")"); await page.wait_for_timeout(800)
    await pause(True); await use('ar7_n3_Y'); await use('ar7f_near'); await pause(False); await page.wait_for_timeout(500); r = await fight('倒れてやり直した後 Y'); ok(r['cand'] > 0 and r['hits'] > 0, 'やり直した後に、選んだ第三段が出ない'); await pause(True); await use('ar7_n3_Z'); await pause(False)
    for w in ('axeIron', 'spear', 'club', 'scNata', 'nata2'): await pause(True); await use('ar7w_'+w); await pause(False); await page.wait_for_timeout(400); ok(await ev(page, 'P.weapon') == w, '持ち替えられない '+w); await fight('武器 '+w, 5, 200, 600)
    if screen == 'pc': await page.keyboard.down('w'); await page.wait_for_timeout(500); await page.keyboard.up('w'); await page.keyboard.press('Space'); await page.wait_for_timeout(700)
    await pause(True); await use('ar7Reset'); await pause(False); await page.wait_for_timeout(300); await ev(page, "typeof saveGame==='function'&&saveGame();0")
    K = await page.evaluate("()=>Object.fromEntries(Object.keys(localStorage).map(k=>[k,String(localStorage[k]).slice(0,24)]))"); R['keys'] = sorted(K); ok(K.get('eiheiji_vs_beasts_v010') == '本編の保存の代わり', '本編の保存が変わった'); ok(K.get('eiheiji_parN2_x') == 'ほかの試遊版の代わり', 'ほかの試遊版の保存が変わった'); ok(all(k.startswith('eiheiji_parN3ar7_') or k in ('eiheiji_vs_beasts_v010', 'eiheiji_parN2_x') for k in K), '専用でない保存のキーがある'); ok(not R['errors'], '例外がある'); R['fatal'] = await ev(page, "!$('fatal').hidden"); ok(not R['fatal'], '致命的な停止'); await ctx.close(); return R


async def main():
    from playwright.async_api import async_playwright
    src, out = Path(sys.argv[1]).read_text(encoding='utf-8'), sys.argv[2]; Path(out).mkdir(parents=True, exist_ok=True); L = (sys.argv[3] if len(sys.argv) > 3 else 'pc,sp').split(',')
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); r = await asyncio.gather(*[one(b, src, s, out) for s in L]); await b.close()
    Path(out, f'check-{"-".join(L)}.json').write_text(json.dumps(r, ensure_ascii=False, indent=1))
    for x in r: print('#', x['screen'], '合格' if not x['ng'] else '不合格', x['ng'][:12], x['errors'][:4]); [print('  ', k, str(v)[:230]) for k, v in x.items() if k not in ('ng', 'errors', 'screen')]
    sys.exit(any(x['ng'] for x in r))

asyncio.run(main())
