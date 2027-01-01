#!/usr/bin/env python3
"""CF-1-H：**実際の公開 URL** を、本物の通信で開いて確かめる（raw.githack.com。画面のない Chromium）。
1 plain：届いた HTML に手を加えずに開き（初めての確認の画面は「Open the page」を押す）、画面のボタン・右クリック・左クリック・スマホの「強攻撃」・ホイール・再読み込みだけで動かす。画面の表示・例外・読めない物・写真を残す。
2 judge：届いた HTML の途中に読み取り用の1行（window.__ev）だけを足し、page.py と同じ判定で、描かれた物を調べる。
使い方：python3 -B tools/par-cf1h/public.py URL 出力フォルダ [plain,judge]"""
import asyncio, hashlib, importlib.util, json, os, sys
from pathlib import Path
ARGV = sys.argv; HERE = Path(__file__).resolve().parent; sys.argv = [ARGV[0], 'x', 'x']; _s = importlib.util.spec_from_file_location('cf1hpage', HERE/'page.py'); G = importlib.util.module_from_spec(_s); _s.loader.exec_module(G); K = G.K
URL, OUT = ARGV[1], Path(ARGV[2]); MODES = (ARGV[3] if len(ARGV) > 3 else 'plain,judge').split(','); OUT.mkdir(parents=True, exist_ok=True); ANCHOR = 'function updateNPCs(dt){'
async def notice(p):  # raw.githack.com の確認の画面（One more step）
    for _ in range(160):
        if await p.evaluate("()=>!!document.getElementById('title')"): return False
        if await p.evaluate("()=>!!document.querySelector('.phishing button[type=submit]')"): await p.click('.phishing button[type=submit]'); await p.wait_for_function("()=>!!document.getElementById('title')"); return True
        await p.wait_for_timeout(500)
    raise RuntimeError('ゲームの画面にならない')
async def plain(b):
    R = {}
    for name, view, touch in (('pc', (960, 540), False), ('phone', (390, 844), True)):
        ctx = await b.new_context(service_workers='block', viewport={'width': view[0], 'height': view[1]}, device_scale_factor=.6, **({'is_mobile': True, 'has_touch': True} if touch else {})); p = await ctx.new_page(); p.set_default_timeout(240000); errs = []; p.on('pageerror', lambda e: errs.append(str(e)[:200])); await p.goto(URL, timeout=240000); r = R[name] = {'確認の画面を押した': await notice(p)}; ready = "()=>document.getElementById('ar7Panel')&&!document.getElementById('title').hidden&&document.getElementById('fatal').hidden"; await p.wait_for_function(ready); await p.wait_for_timeout(1500); r['題名'] = await p.evaluate('()=>document.title')
        T = "()=>({hud:document.getElementById('ar7Hud')?.hidden===false?document.getElementById('ar7HudT').textContent:null,stat:document.getElementById('ar7Stat')?.textContent})"; playing = "()=>document.getElementById('title').hidden&&!document.getElementById('hud').hidden"
        async def pause(on):
            for _ in range(5):
                if (await p.evaluate("()=>!document.getElementById('pause').hidden")) == on: return
                await p.keyboard.press('Escape')
                for _ in range(40):
                    await p.wait_for_timeout(100)
                    if (await p.evaluate("()=>!document.getElementById('pause').hidden")) == on: return
        async def tap(s): await (p.tap(s) if touch else p.click(s))
        await tap('#btnNew'); await p.wait_for_function(playing); await p.wait_for_timeout(3000); r['始めた直後'] = await p.evaluate(T)
        async def btn(q): x = await p.evaluate("q=>{ const e=[...document.querySelectorAll('#touch button')].find(x=>x.textContent.trim()===q&&x.getBoundingClientRect().width>20), r=e.getBoundingClientRect(); return [r.left+r.width/2,r.top+r.height/2]; }", q); await p.touchscreen.tap(*x)
        async def Lt(): await (btn('攻撃') if touch else p.mouse.click(520, 215))
        async def H(): await (btn('強攻撃') if touch else p.mouse.click(520, 215, {'button': 'right'}))
        for m, w in (('hv_fix', '前の版'), ('hv_new', '作り直し'), ('ki_false', '沈みの直し 切'), ('ki_true', '沈みの直し 入')):
            await pause(True); await tap('#ar7_'+m); await p.wait_for_timeout(200); await tap('#ar7f_s1'); await pause(False); await p.wait_for_timeout(1000); q = r['選ぶ '+w] = {}
            for c in range(4):  # 通常 0〜3回の後に強攻撃
                for _ in range(c): await Lt(); await p.wait_for_timeout(230)
                await H(); await p.wait_for_timeout(330)
                if c == 0 and m[:2] == 'hv': await p.screenshot(path=str(OUT/f'{name}-{m}.jpg'), type='jpeg', quality=82)
                await p.wait_for_timeout(1300)
            t = await p.evaluate(T); q['遊ぶ画面'] = t['hud']; q['直前に出た強攻撃'] = (t['stat'] or '').split('直前に出た強攻撃は ')[-1].split('。')[0]; q['表示'] = (t['stat'] or '')[:160]
        if not touch: await p.mouse.move(500, 250); await p.mouse.wheel(0, 120); await p.wait_for_timeout(700); await p.keyboard.press('1'); await p.wait_for_timeout(700); r['ホイールと数字キー1の後'] = await p.evaluate(T)
        await pause(True); await tap('#btnSave'); await p.wait_for_timeout(500); r['保存のキー'] = await p.evaluate("()=>[...new Set(Object.keys(localStorage).map(k=>k.split('_').slice(0,2).join('_')))]"); await p.reload(); await notice(p); await p.wait_for_function(ready); await p.wait_for_timeout(1000); await tap('#btnContinue'); await p.wait_for_function(playing); await p.wait_for_timeout(3000); r['読み込み直して、つづきから'] = await p.evaluate(T)
        r['止まった'] = not await p.evaluate("()=>document.getElementById('fatal').hidden"); r['例外'] = errs; r['読めない物'] = await p.evaluate("()=>{ const L=performance.getEntriesByType('resource'), bad=L.filter(e=>e.responseStatus>=400).map(e=>e.name.split('/').pop()); return bad.filter(n=>!L.some(e=>e.name.endsWith('/'+n)&&e.responseStatus>0&&e.responseStatus<400)); }"); await ctx.close()
    return R
class Pub(G.User):
    async def open(s, html=None, url=None): s.p = await s.ctx.new_page(); s.p.set_default_timeout(200000); s.p.on('pageerror', lambda e: s.errs.append(str(e)[:200])); await s.p.goto(URL, timeout=200000); await notice(s.p); await s.title()
async def judge(b):
    c = await asyncio.create_subprocess_exec('curl', '-sS', '--fail', URL, stdout=asyncio.subprocess.PIPE); o, _ = await c.communicate(); t = o.decode('utf-8'); assert t.count(ANCHOR) == 1; seen = {'sha256': hashlib.sha256(o).hexdigest()}; body = t.replace(ANCHOR, 'window.__ev=s=>eval(s);\n'+ANCHOR, 1); R = {'届いた HTML': seen}; G.C1.HTML[0] = t; G.URL[0] = URL
    for name, f, scr in (('fresh', G.fresh, K.PC), ('both', G.both, K.PC), ('run', G.run, K.PC), ('phone', G.phone, K.SP)):
        ctx = await b.new_context(service_workers='block', **scr)
        async def route(r): await (r.fulfill(status=200, body=body, content_type='text/html; charset=utf-8') if r.request.url.split('?')[0] == URL else r.continue_())
        await ctx.route(URL+'*', route); u = Pub(b, ctx, t, URL, name, scr is K.SP); u.home = URL
        try: await f(u)
        except Exception as e: u.ng.append('試験が止まった：'+repr(e)[:300])
        R[name] = {'不合格': u.ng, '例外': u.errs, '記録': u.log}; print(name, '合格' if not u.ng and not u.errs else '不合格', u.ng[:3], u.errs[:1], '強攻撃', sum(len(l.get('強攻撃', [])) for l in u.log), flush=True); await ctx.close()
    return R
async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=[*K.ARGS, *([f"--proxy-server={os.environ['HTTPS_PROXY']}"] if os.environ.get('HTTPS_PROXY') else [])], chromium_sandbox=False)
        for m in MODES:
            r = await {'plain': plain, 'judge': judge}[m](b); (OUT/f'{m}.json').write_text(json.dumps(r, ensure_ascii=False, indent=1))
            if m == 'plain': [print(k, a, json.dumps(v, ensure_ascii=False)[:330], flush=True) for k, q in r.items() for a, v in q.items()]
            else: print(r['届いた HTML'])
        await b.close()
asyncio.run(main())
