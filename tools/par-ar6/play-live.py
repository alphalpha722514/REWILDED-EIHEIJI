#!/usr/bin/env python3
"""AR-6：隔離した研究版（build.py）を、本物の画面の更新（requestAnimationFrame）と本物の入力（マウス・キー・タッチ）で遊んで確かめる。時計は止めない・進めない。
使い方：source tools/qa/setup.sh; python3 -B tools/par-ar6/play-live.py 研究版.html 出力.json [pc,sp,pcn,pcn7,spn]（pc＝マウスとキー、sp＝タッチ。n＝描く処理だけを止めて更新の速さを上げる、7＝約7ミリ秒ごとの更新。分けて同時に動かせる）"""
import asyncio, json, random, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT/'tools/par101'))
from play import ARGS, ev, router, now, SCREENS
HTML, OUT = Path(sys.argv[1]), Path(sys.argv[2])
WATCH = """(()=>{ window.__errs=[]; addEventListener('error',e=>__errs.push(String(e.error&&e.error.stack||e.message).slice(0,500))); addEventListener('unhandledrejection',e=>__errs.push('rejection '+String(e.reason&&e.reason.stack||e.reason).slice(0,500)));
  window.__c={start:{},hit:{},from:[],dodge:0,hurt:0}; let prev=null;  let d=P.dodge; Object.defineProperty(P,'dodge',{configurable:true,enumerable:true,get(){ return d; },set(v){ if(v&&!d) __c.dodge++; d=v; }});
  const d0=damageEnemy; damageEnemy=(...a)=>{ if(P.atk) __c.hit[P.atk.id]=(__c.hit[P.atk.id]||0)+1; return d0(...a); }; window.__dts=[]; let l=performance.now(); const t=()=>{ const n=performance.now(); __dts.push(n-l); l=n; const a=P.atk; if(a&&(!prev||prev.id!==a.id||a.t<prev.t-1e-6)) __c.start[a.id]=(__c.start[a.id]||0)+1; prev=a?{id:a.id,t:a.t}:null; if(!pm.skin.skeleton.bones.every(b=>b.quaternion.toArray().every(isFinite)&&b.position.toArray().every(isFinite))) __c.nan=(__c.nan||0)+1; { const v=new THREE.Vector3(0,0,1).applyQuaternion(pm.g.getWorldQuaternion(new THREE.Quaternion())), d=Math.abs(angDiff(P.facing,Math.atan2(v.x,v.z)))*180/Math.PI; if(!P.dodge&&d>5){ const fresh=P.atk&&P.atk.t===0; __c[fresh?'offFresh':'off']=(__c[fresh?'offFresh':'off']||0)+1; if(!fresh) (__c.offAt??=[]).push([a?a.id+':'+a.t.toFixed(4):'-',Math.round(d),window.__ar6Live?__ar6Live.state().phase:null]); } } requestAnimationFrame(t); }; requestAnimationFrame(t); return 0; })()"""
FOE = """((d,deg,stun,dir)=>{ P.facing=dir*Math.PI/180; pm.g.rotation.set(0,P.facing,0); __c.off=0; __c.offFresh=0; __c.nan=0; __c.offAt=[]; for(const e of enemies.slice()) if(!e.removed&&Math.hypot(e.x-P.x,e.z-P.z)<30) removeEnemy(e); const w=P.facing+deg*Math.PI/180, e=spawnEnemy('monkey',P.x+Math.sin(w)*d,P.z+Math.cos(w)*d,'duel',{aggro:true}); e.hp=e.maxHp=99999; if(stun){ setState(e,'stun'); e.stunT=999; } P.hp=P.maxHp||100; P.st=100; return 0; })"""


async def run(b, case):
    blank = 'n' in case; screen = case[:2]; slow = case.endswith('7')
    ctx = await b.new_context(service_workers='block', **SCREENS[screen]); r = {'screen': screen, 'slowRaf': slow, 'blank': blank, 'scenes': []}
    page_html = HTML.read_text(encoding='utf-8'); await ctx.route('**/*', router(ROOT, patch=lambda _: page_html)); page = await ctx.new_page(); page.set_default_timeout(240000)
    if slow: await page.add_init_script("window.requestAnimationFrame=cb=>setTimeout(()=>cb(performance.now()),7);")
    await page.goto('http://game.local/index.html', timeout=240000); await page.wait_for_function("window.__ev && window.__ev(\"S.mode==='title' && $('fatal').hidden\")"); await ev(page, WATCH)
    if blank: await ev(page, 'renderer.render=()=>{};0')
    await ev(page, "(async()=>{ startNew(); dlgQueue.length=0; dlgOnEnd=null; nextDialog(); const t=P3F_SITE.tower; await regionTravel('kamishihi',{x:t.x+2,z:t.z-24,facing:0},{force:true}); prog.arms.nata2=WEAPONS.nata2.maxDur; equipArm('nata2'); await Promise.all([wglbFile('normalNata'),wglbFile('sheath')]); return 0; })()")
    await page.wait_for_timeout(1500); w, h = SCREENS[screen]['viewport'].values()
    btn = await page.evaluate("()=>{ const e=[...document.querySelectorAll('button,div')].find(x=>x.textContent.trim()==='攻撃'&&x.getBoundingClientRect().width>20); if(!e) return null; const r=e.getBoundingClientRect(); return [r.left+r.width/2,r.top+r.height/2]; }") if screen == 'sp' else None
    async def attack():
        if btn: await page.touchscreen.tap(*btn)
        else: await page.mouse.click(w/2+40, h/2-60)
    scenes = [('連打・命中', 1.6, 0, 1, [('hit', 14, 90)]), ('一定の間・命中', 1.6, 0, 1, [('hit', 12, 260)]), ('ゆっくり・命中', 1.6, 0, 1, [('hit', 9, 420)]), ('連打・空振り', 12, 0, 1, [('hit', 14, 100)]), ('攻撃の後に歩く', 1.6, 0, 1, [('hit', 4, 200), ('walk', 900), ('hit', 4, 200), ('walk', 700)]), ('攻撃の途中で回避', 1.6, 0, 1, [('hit', 4, 170), ('dodge',), ('hit', 4, 170), ('dodge',), ('hit', 3, 170)]), ('動く猿と戦う', 4, 20, 0, [('hit', 16, 180)]), ('横の猿', 1.4, -80, 1, [('hit', 10, 200)]), ('歩いてから三段・止まる', 9, 0, 1, [('go', 600, True), ('hit', 6, 130), ('wait', 700), ('go', 500, True), ('hit', 5, 260), ('wait', 700)]), ('走ってから三段・止まる', 12, 0, 1, [('go', 600, False), ('hit', 6, 130), ('wait', 700), ('go', 500, False), ('hit', 5, 260), ('wait', 700)]), ('三段の後に横走り', 1.6, 0, 1, [('hit', 5, 230), ('keys', 'd', 700), ('hit', 5, 230), ('keys', 'a', 700)]), ('三段の後に後ろ走り', 1.6, 0, 1, [('hit', 5, 230), ('keys', 's', 700), ('hit', 5, 150), ('keys', 's', 600)]), ('三段の途中でのけぞる', 1.6, 0, 1, [('hit', 3, 200), ('hurt',), ('wait', 500), ('hit', 4, 170), ('hurt',), ('wait', 600), ('hit', 3, 170)]), ('壁・柵へ走って三段', 12, 0, 1, [('go', 2600, False), ('hit', 6, 150), ('wait', 500), ('hit', 6, 260)]), ('走りながら連打', 5, 0, 1, [('runhit', 9, 170), ('wait', 600)]), ('第二段の後に動いて第三段', 3, 0, 1, [('hit', 2, 330), ('keys', 'w', 130), ('hit', 1, 700), ('hit', 2, 330), ('keys', 'd', 130), ('hit', 1, 700), ('hit', 2, 330), ('keys', 'w', 60), ('hit', 1, 700)])]
    for q, (name, d, deg, stun, acts) in enumerate(scenes):
        await ev(page, FOE+f'({d},{deg},{stun},{[180, 90, -90, 135, 0, -135, 45, 180][q % 8]})'); await page.wait_for_timeout(500); c0 = json.loads(await ev(page, 'JSON.stringify(__c)')); l0 = await ev(page, 'window.__ar6Live?__ar6Live.log().length:0')
        for a in acts:
            if a[0] == 'hit':
                for _ in range(a[1]): await attack(); await page.wait_for_timeout(a[2])
            elif a[0] == 'keys': await page.keyboard.down(a[1]); await page.wait_for_timeout(a[2]); await page.keyboard.up(a[1])
            elif a[0] == 'hurt': await ev(page, 'hurtPlayer(8,P.x+Math.sin(P.facing),P.z+Math.cos(P.facing),2.5,null);0')
            elif a[0] == 'runhit':
                await page.keyboard.down('w')
                for _ in range(a[1]): await attack(); await page.wait_for_timeout(a[2])
                await page.keyboard.up('w')
            elif a[0] == 'wait': await page.wait_for_timeout(a[1])
            elif a[0] == 'go':
                if a[2]: await page.keyboard.down('Shift')
                await page.keyboard.down('w'); await page.wait_for_timeout(a[1]); await page.keyboard.up('w')
                if a[2]: await page.keyboard.up('Shift')
            elif a[0] == 'walk':
                if screen == 'pc': await page.keyboard.down('w'); await page.wait_for_timeout(a[1]); await page.keyboard.up('w')
                else: await page.wait_for_timeout(a[1])
            else:
                if screen == 'pc': await page.keyboard.press('Space')
                else: await page.evaluate("()=>{ const e=[...document.querySelectorAll('button,div')].find(x=>x.textContent.trim()==='回避'); e&&['pointerdown','pointerup'].forEach(t=>e.dispatchEvent(new PointerEvent(t,{bubbles:true,pointerId:9,pointerType:'touch'}))); }")
                await page.wait_for_timeout(250)
        await page.wait_for_timeout(700); c = json.loads(await ev(page, 'JSON.stringify(__c)')); dif = {k: {q: c[k].get(q, 0)-c0[k].get(q, 0) for q in c[k]} for k in ('start', 'hit')}
        st = json.loads(await ev(page, "JSON.stringify({mode:S.mode,fatal:!$('fatal').hidden,atk:P.atk?.id||null,phase:window.__ar6Live?__ar6Live.state().phase:null,nan:[P.x,P.z,P.facing,...pm.skin.skeleton.bones.flatMap(b=>b.quaternion.toArray())].some(v=>!isFinite(v)),errs:__errs})"))
        r['scenes'].append({'name': name, **dif, 'dodge': c['dodge']-c0['dodge'], 'off': c.get('off', 0), 'offFresh': c.get('offFresh', 0), 'nanFrames': c.get('nan', 0), 'offAt': c.get('offAt', [])[:4], 'dir': [180, 90, -90, 135, 0, -135, 45, 180][q % 8], 'live': json.loads(await ev(page, f'JSON.stringify(window.__ar6Live?__ar6Live.log().slice({l0}):[])')), **st})
    d = sorted(await page.evaluate('()=>window.__dts')) if False else sorted(json.loads(await ev(page, 'JSON.stringify(__dts)'))); r['frameMs'] = {'n': len(d), 'median': round(d[len(d)//2]), 'p90': round(d[int(len(d)*.9)]), 'max': round(d[-1])}; await ctx.close(); return r


async def main():
    from playwright.async_api import async_playwright
    t = now()
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False); res = await asyncio.gather(*[run(b, c) for c in (sys.argv[3].split(',') if len(sys.argv) > 3 else ('pc', 'sp', 'pcn', 'pcn7', 'spn'))]); await b.close()
    bad = 0
    for r in res:
        print('\n#', HTML.name, r['screen'], '描かない' if r['blank'] else '描く', '7ms 更新' if r['slowRaf'] else 'ふつうの更新', r['frameMs'])
        for s in r['scenes']:
            s['oldN3'] = max(0, s['start'].get('N3', 0)-sum('N3from' in e for e in s['live']))  # 第三段を始めた回数のうち、新しい候補の記録が無い回数＝旧第三段に置き換わった
            ok = not s['oldN3'] and s['mode'] == 'playing' and not s['fatal'] and not s['nan'] and not s['errs'] and not s['off'] and not s['nanFrames']; bad += not ok
            k = {}
            for e in s['live']: q = 'N3 '+e['kind'] if 'N3from' in e else '次 '+e['next'] if 'next' in e else '出口 '+e['exit'] if 'exit' in e else 'ほか'; k[q] = k.get(q, 0)+1
            print('ok' if ok else 'NG', s['name'], f"向き{s['dir']}", '壊れたコマ', s['nanFrames'], '体の向きのずれ', s['off'], 'コマ', s['offAt'], '（攻撃を始めた直後で、まだ描く前', s['offFresh'], '回）', '始め', {a: v for a, v in s['start'].items() if v}, '命中', {a: v for a, v in s['hit'].items() if v}, '回避', s['dodge'], '旧第三段', s['oldN3'], '第三段の内訳', k, s['errs'][:1])
    OUT.write_text(json.dumps(res, ensure_ascii=False)); (ROOT/'docs/par/ar6/ledger.jsonl').open('a').write(json.dumps({'tool': 'play-live', 'note': HTML.name, 'environment': 'chromium', 'start': t, 'end': now(), 'exit': bad, 'officialPoints': 0})+'\n'); print('不合格の場面', bad)

asyncio.run(main())
