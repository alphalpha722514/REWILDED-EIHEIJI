#!/usr/bin/env python3
"""AR-7-F：修正前（previews/par-n3-ar7）と修正後（previews/par-n3-ar7f）の HTML そのものを、利用者と同じ操作（ホイール1目盛り → 一時停止で候補を選ぶ → 左クリックの三連撃、W の走り・Shift＋W の歩き）で動かし、画面を 1/60 秒ずつ進めて撮る。
画面の時計（requestAnimationFrame と performance.now）だけを1コマずつにする。武器・候補・姿勢は、試験の側から変えない。
使い方：python3 -B tools/par-ar7f/film.py 出力フォルダ [--only=修正前-旧,…] ＝ 絵を撮る ｜ python3 -B tools/par-ar7f/film.py join 出力フォルダ 出力.mp4 attack|move ＝ 並べて動画にする"""
import asyncio, json, subprocess, sys, tempfile, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
A = [a for a in sys.argv[1:] if not a.startswith('--')]; O = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
SRC = {'修正前': 'par-n3-ar7', '修正後': 'par-n3-ar7f'}; WHO = {'旧': 'old', 'Y': 'Y', 'Z': 'Z'}; W, H = 1000, 600; NA, NM = 96, 140
CLOCK = """(()=>{ const raf=window.requestAnimationFrame.bind(window), now=performance.now.bind(performance); let on=false, t=0, q=[], id=1; window.requestAnimationFrame=f=>{ if(!on) return raf(f); q.push(f); return id++; }; performance.now=()=>on?t:now();
 window.__clk={start(){ t=now(); on=true; },stop(){ on=false; const L=q; q=[]; for(const f of L) raf(f); },step(n=1){ for(let i=0;i<n;i++){ t+=1000/60; const L=q; q=[]; for(const f of L) f(t); } return q.length; }}; })();"""


async def main():
    sys.path.insert(0, str(ROOT/'tools/par101')); from gamepage import ARGS, ev, router
    sys.argv = [sys.argv[0], 'x', 'x']; sys.path.insert(0, str(HERE)); import check as K; K.FINE = False  # 撮る時の時計は、この下の CLOCK で1コマずつ進める
    from playwright.async_api import async_playwright
    out = Path(A[0]); sem = asyncio.Semaphore(int(O.get('n', 3))); JOBS = [(v, c) for v in SRC for c in WHO]; JOBS = [j for j in JOBS if 'only' not in O or '-'.join(j) in O['only'].split(',')]
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=ARGS, chromium_sandbox=False)
        async def one(v, c):
            async with sem:
                html = (ROOT/f'previews/{SRC[v]}/index.html').read_text(encoding='utf-8'); url = f'http://game.local/previews/{SRC[v]}/index.html'; ctx = await b.new_context(service_workers='block', viewport={'width': W, 'height': H}, device_scale_factor=1); await ctx.route('**/*', router(ROOT, patch=lambda _: html))
                u = K.User(b, ctx, html, url, v+c); u.p = p = await ctx.new_page(); p.set_default_timeout(150000); await p.goto(url, timeout=150000); await p.evaluate(CLOCK); await u.title(); await u.begin(case='duel1')
                d = out/f'{v}-{c}'; d.mkdir(parents=True, exist_ok=True)
                async def shot(k, i): await p.evaluate('()=>{ __clk.step(1); }'); await p.screenshot(path=str(d/f'{k}-{i:03}.jpg'), type='jpeg', quality=88)
                p.set_default_timeout(300000); await p.mouse.move(W*.6, H*.4); await p.mouse.wheel(0, 120); await p.wait_for_timeout(600); await u.press('ar7_n3_'+WHO[c])
                if c == 'Z':  # 歩き（Shift＋W）→ 走り（W）
                    await p.evaluate('()=>__clk.start()'); await p.wait_for_timeout(200)
                    for i in range(NM):
                        if i == 4: await p.keyboard.down('Shift'); await p.keyboard.down('w')
                        if i == 74: await p.keyboard.up('Shift')
                        if i == 134: await p.keyboard.up('w')
                        await shot('move', i)
                    await p.evaluate('()=>__clk.stop()'); await p.wait_for_timeout(300)
                await u.press('ar7f_near'); await p.wait_for_timeout(600); await u.rows(); await p.evaluate('()=>__clk.start()'); await p.wait_for_timeout(200)
                for i in range(NA):  # 左クリックを 16コマごと（第一段・第二段・第三段）
                    if i in (6, 22, 38): await p.mouse.click(W*.6, H*.4)
                    await shot('attack', i)
                R = await u.rows(); m = [r['id'] for r in R if r['id']]; seq = [x for i, x in enumerate(m) if not i or m[i-1] != x]; A3 = K.attack([r for r in R if r['id'] == 'N3'][:40]) if 'N3' in seq else None
                info = {'武器': await ev(p, 'P.weapon'), '出た技': seq, '第三段の判定': A3 and {k: A3[k] for k in ('描かれた動き', 'ずれcm', '武器')}}; (d/'info.json').write_text(json.dumps(info, ensure_ascii=False)); print(v, c, json.dumps(info, ensure_ascii=False), flush=True); await ctx.close()
        await asyncio.gather(*[one(*j) for j in JOBS]); await b.close()


def join():
    from PIL import Image, ImageDraw, ImageFont
    d, out, kind = Path(A[1]), A[2], A[3]; F = lambda s: ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf', s); big, small = F(20), F(15); t = Path(tempfile.mkdtemp()); n = 0
    L = [[f'{v}-{c}' for c in WHO] for v in SRC] if kind == 'attack' else [['修正前-Z', '修正後-Z']]; N = NA if kind == 'attack' else NM; cw, ch = (426, 320) if kind == 'attack' else (640, 480); crop = (.28, .32, .72, .87) if kind == 'attack' else (.26, .25, .74, .85)
    note = {'修正前': '修正前（AR-7）：ホイール1目盛りで最初の鉈に替わった後', '修正後': '修正後（AR-7-F）：同じ操作'}
    for i in range(N):
        S = Image.new('RGB', (cw*len(L[0]), (ch+54)*len(L)), (18, 18, 20))
        for r, row in enumerate(L):
            for q, k in enumerate(row):
                v, c = k.split('-'); im = Image.open(d/k/f'{kind}-{i:03}.jpg'); im = im.crop((int(crop[0]*im.width), int(crop[1]*im.height), int(crop[2]*im.width), int(crop[3]*im.height))); S.paste(im.resize((cw, ch), Image.LANCZOS), (q*cw, r*(ch+54)+54)); D = ImageDraw.Draw(S)
                if q == 0 or kind == 'move': D.text((q*cw+8, r*(ch+54)+5), note[v], fill=(255, 220, 140) if v == '修正前' else (150, 230, 170), font=big)
                D.text((q*cw+8, r*(ch+54)+31), (f'選んだ候補：{c}' if kind == 'attack' else ('歩き（Shift＋W）' if 4 <= i < 74 else '走り（W）' if 74 <= i < 134 else '')), fill=(255, 255, 255), font=small)
        S.save(t/f's{i:03}.jpg', quality=93)
    for rep in (1, 4):
        for i in range(N):
            for _ in range(rep+(24 if i == N-1 else 0)): (t/f'f{n:05}.jpg').symlink_to(t/f's{i:03}.jpg'); n += 1
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '60', '-i', str(t/'f%05d.jpg'), '-c:v', 'libx264', '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True); shutil.rmtree(t); print(out, n, 'コマ（等速 → 1/4）')


join() if A and A[0] == 'join' else asyncio.run(main())
