#!/usr/bin/env python3
"""AR-7-F：**実際の公開 URL** を、本物の通信で開いて確かめる（raw.githack.com。画面のない Chromium）。
1 plain：届いた HTML に手を加えずに開き、画面の表示とボタンだけで、始める → 旧・Y・Z を選ぶ → 三連撃 → ホイールを回す、を行う。例外・読めない物・画面の文字・写真を残す。
2 judge：HTML だけ、届いた中身の途中に読み取り用の1行（window.__ev）を足し（ほかの素材は公開先からそのまま）、check.py と同じ判定で、描かれた姿を照らす。
使い方：python3 -B tools/par-ar7f/public.py URL 出力フォルダ [plain,judge]"""
import asyncio, hashlib, json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.argv, ARGV = [sys.argv[0], 'x', 'x'], sys.argv; import check as K
URL, OUT = ARGV[1], Path(ARGV[2]); MODES = (ARGV[3] if len(ARGV) > 3 else 'plain,judge').split(','); OUT.mkdir(parents=True, exist_ok=True)
ANCHOR = 'function updateNPCs(dt){'


async def notice(p):  # raw.githack.com は、初めて開くブラウザーに確認の画面（One more step）をはさむ。利用者と同じように「Open the page」を押す
    for _ in range(120):
        if await p.evaluate("()=>!!document.getElementById('title')"): return False
        if await p.evaluate("()=>!!document.querySelector('.phishing button[type=submit]')"): await p.click('.phishing button[type=submit]'); await p.wait_for_function("()=>!!document.getElementById('title')"); return True
        await p.wait_for_timeout(500)
    raise RuntimeError('ゲームの画面にならない')


async def plain(b):
    ctx = await b.new_context(service_workers='block', viewport={'width': 960, 'height': 540}, device_scale_factor=.5); p = await ctx.new_page(); p.set_default_timeout(180000); errs = []
    p.on('pageerror', lambda e: errs.append(str(e)[:200])); await p.goto(URL, timeout=180000); R0 = await notice(p)
    await p.wait_for_function("()=>document.getElementById('ar7Panel')&&!document.getElementById('title').hidden&&document.getElementById('fatal').hidden"); await p.wait_for_timeout(1500); R = {'確認の画面（Open the page）を押した': R0, '題名': await p.evaluate('()=>document.title'), '場所': await p.evaluate('()=>location.href')}; await p.screenshot(path=str(OUT/'plain-title.jpg'), type='jpeg', quality=80)
    T = "()=>({hud:document.getElementById('ar7Hud')?.hidden===false?document.getElementById('ar7HudT').textContent:null,stat:document.getElementById('ar7Stat')?.textContent||document.getElementById('ar7Now')?.textContent})"
    await p.click('#btnNew'); await p.wait_for_function("()=>document.getElementById('title').hidden&&!document.getElementById('hud').hidden"); await p.wait_for_timeout(4000); R['始めた直後'] = await p.evaluate(T)
    async def pause(on):
        for _ in range(4):
            if (await p.evaluate("()=>!document.getElementById('pause').hidden")) == on: return
            await p.keyboard.press('Escape')
            for _ in range(40):
                await p.wait_for_timeout(100)
                if (await p.evaluate("()=>!document.getElementById('pause').hidden")) == on: return
    for k in ('old', 'Y', 'Z'):
        await pause(True); await p.click('#ar7_n3_'+k); await p.wait_for_timeout(150); await p.click('#ar7f_near'); await pause(False); await p.wait_for_timeout(1200)
        for i in range(60):
            await p.mouse.click(560, 230); await p.wait_for_timeout(90)
            t = await p.evaluate(T)
            if '三段目' in (t['hud'] or ''): break
        await p.wait_for_timeout(1200); R['選ぶ '+k] = {**await p.evaluate(T), 'クリック': i+1}; await p.screenshot(path=str(OUT/f'plain-{k}.jpg'), type='jpeg', quality=80)
    await p.mouse.move(500, 250); await p.mouse.wheel(0, 120); await p.wait_for_timeout(700); await p.keyboard.press('1'); await p.wait_for_timeout(700); R['ホイールと数字キー1の後'] = await p.evaluate(T); await p.screenshot(path=str(OUT/'plain-wheel.jpg'), type='jpeg', quality=80)
    R['止まった'] = not await p.evaluate("()=>document.getElementById('fatal').hidden"); R['例外'] = errs; R['読み込んだ所'] = await p.evaluate("()=>{ const o={}; for(const e of performance.getEntriesByType('resource')){ const h=new URL(e.name).host; o[h]=o[h]||{'読んだ数':0,'404など':[]}; o[h]['読んだ数']++; if(e.responseStatus>=400) o[h]['404など'].push(e.name.split('/').pop()); } /* 試遊版は、まず自分のフォルダを探し、無ければ本編の置き場所から読む（前の試遊版と同じ作り）。そちらで読めたか */ const L=performance.getEntriesByType('resource'); for(const h in o) o[h]['404のうち、本編の置き場所でも読めない物']=o[h]['404など'].filter(n=>!L.some(e=>e.name.endsWith('/'+n)&&e.responseStatus>0&&e.responseStatus<400)); return o; }"); await ctx.close(); return R


class Pub(K.User):
    async def open(s, html=None, url=None): s.p = await s.ctx.new_page(); s.p.set_default_timeout(150000); s.p.on('pageerror', lambda e: s.errs.append(str(e)[:200])); await s.p.goto(s.url); await notice(s.p); await s.title()


async def judge(b):
    ctx = await b.new_context(service_workers='block', **K.PC); seen = {}
    async def route(r):
        if r.request.url.split('?')[0] != URL: return await r.continue_()
        # 届いた HTML：公開 URL を本物の通信で読む（curl には確認の画面が出ない。確認の画面から進む起動は plain で見る）
        c = await asyncio.create_subprocess_exec('curl', '-sS', '--fail', '-w', '%{stderr}%{http_code}', URL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE); o, e = await c.communicate(); t = o.decode('utf-8'); assert t.count(ANCHOR) == 1, e[-200:]; seen['sha256'] = hashlib.sha256(o).hexdigest()
        seen['長さ'] = len(t.encode()); seen['状態'] = e.decode()[-3:]; await r.fulfill(status=200, body=t.replace(ANCHOR, 'window.__ev=s=>eval(s);\n'+ANCHOR, 1), content_type='text/html; charset=utf-8')
    await ctx.route(URL+'*', route); u = Pub(b, ctx, '', URL, 'public'); u.home = URL
    try: await K.fresh(u)
    except Exception as e: u.ng.append('試験が止まった：'+repr(e)[:300])
    n = len(u.log); await u.p.close() if hasattr(u.p, 'close') else None
    v = Pub(b, ctx, '', URL, 'public-wheel'); v.home = URL
    try: await K.wheel(v)
    except Exception as e: v.ng.append('試験が止まった：'+repr(e)[:300])
    await ctx.close(); return {'届いた HTML': seen, 'fresh': {'不合格': u.ng, '例外': u.errs, '記録': u.log}, 'wheel': {'不合格': v.ng, '例外': v.errs, '記録': v.log}}


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=[*K.ARGS, *([f"--proxy-server={os.environ['HTTPS_PROXY']}"] if os.environ.get('HTTPS_PROXY') else [])], chromium_sandbox=False)
        for m in MODES:
            r = await {'plain': plain, 'judge': judge}[m](b); (OUT/f'{m}.json').write_text(json.dumps(r, ensure_ascii=False, indent=1))
            if m == 'plain': [print(' ', k, json.dumps(v, ensure_ascii=False)[:330]) for k, v in r.items()]
            else: print(r['届いた HTML']); [print(k, '合格' if not r[k]['不合格'] else '不合格', r[k]['不合格'][:4], '攻撃', sum(len(x.get('攻撃', [])) for x in r[k]['記録'])) for k in ('fresh', 'wheel')]
        await b.close()

asyncio.run(main())
