#!/usr/bin/env python3
"""主要ポーズを見ながら直すための撮影（2026-12-08、PA-R 第95回の仕上げ。QA 専用で本編に入れない）。
使い方：source tools/qa/setup.sh; python3 tools/qa/pose-studio.py <作業ツリー> <出力フォルダ> [上書きの JS ファイル]
- ブラウザーを1回開き、PA-R の状態（立つ・歩く・止まる・構える）を作って時計を止め、同じ姿を複数の視点で撮る。
  pose-capture.py は一続きを視点ごとに撮り直すので遅い。こちらは「表を直す→すぐ見る」ための道具。
- 上書きの JS（任意）：PA-R の表（PAR_IDLE・PAR_GUARD・PAR_WALK・PAR_GRIP など。const の配列・物は中身を書き換える）や関数を、撮る前に差し替える。本編のファイルは変えない。
- 状態 atk<コマ数>：構えから通常攻撃1段目を出して<コマ数>進めた所（atk10 が接触 0.167秒）。
- STUDIO_STATES（既定 "idle,walk0,walk1,walk2,walk3,stop,guard0,guard1"）・STUDIO_VIEWS（既定 "game,front,side,back,oblique,hand,sheath"）。
- STUDIO_MESHC：貫通の検査の格子の大きさ（既定 0.012m）。
- STUDIO_WALKSTEP：walk<k> の間隔（コマ。既定 6）。歩きの1周（2歩）を8つに分けて見る時は 3。
- STUDIO_PROBE：状態ごとに評価する JS の式（刃先の高さなど）。結果は studio.json の「<状態>:probe」。
- 出すもの：<状態>-<視点>.png、各状態の並べた画像 sheet-<状態>.png、各状態の表示の面の貫通（mesh-check.js）を studio.json に。
"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit

src = (Path(__file__).with_name('pose-capture.py')).read_text(encoding='utf-8')
head = src[:src.index('async def main():')]
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], 'on', 's'] + sys.argv[3:4]
OVERRIDE = Path(sys.argv[5]).read_text(encoding='utf-8') if len(sys.argv) > 5 else ''
exec(head)  # ROOT・OUT・W・H・SETUP・CLOSE・NOHUD などを使う（pose-capture.py と同じ定義）
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw

STATES = os.environ.get('STUDIO_STATES', 'idle,walk0,walk1,walk2,walk3,stop,guard0,guard1').split(',')
VIEWS = os.environ.get('STUDIO_VIEWS', 'game,front,side,back,oblique,hand,sheath').split(',')
CAM = {'side': (1.0, 0.0), 'front': (0.0, 1.0), 'oblique': (0.7071, 0.7071), 'back': (0.0, -1.0)}


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()

    async def route(request):
        url = urlsplit(request.request.url)
        if url.path.endswith('/three.min.js'):
            return await request.fulfill(body=three, content_type='application/javascript')
        if url.netloc != 'game.local':
            return await request.abort()
        file = (ROOT / url.path.lstrip('/')).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file():
            return await request.fulfill(status=404, body='')
        if file.suffix == '.html':
            html = file.read_text(encoding='utf-8')
            anchor = 'function updateNPCs(dt){'
            html = html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor)
            return await request.fulfill(body=html, content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))

    ev = lambda pg, s: pg.evaluate('(s)=>window.__ev(s)', s)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await browser.new_context(viewport={'width': W, 'height': H})
        await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(300000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=300000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await ev(page, "$('shopCheckCase').value='duel1'; 0")
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, "window.__proto=true; window.__move=false; window.__site=[6,-22]; 0")
        await ev(page, SETUP)
        if os.environ.get('STUDIO_MESHC'):  # 貫通の検査の格子の大きさ（浅い重なりを見る時 0.006）
            await ev(page, f"window.__meshC={float(os.environ['STUDIO_MESHC'])}; 0")
        await ev(page, (Path(__file__).with_name('mesh-check.js')).read_text(encoding='utf-8') + "; 0")
        if OVERRIDE:
            await ev(page, OVERRIDE + "\n; 0")
        await ev(page, NOHUD)
        far = "(()=>{ const e=window.__foe; e.x=P.x+Math.sin(P.facing)*40; e.z=P.z+Math.cos(P.facing)*40; return 0; })()"
        near = "(()=>{ const e=window.__foe; e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; e.rot=P.facing+Math.PI; return 0; })()"
        step = lambda n: ev(page, f"for(let i=0;i<{n};i++) f11Sim(1/60); 0")
        report = {}
        for st in STATES:
            # 状態を作る（毎回、遠い敵・止まった所から）
            await ev(page, "joy.id=null; joy.x=0; joy.y=0; " + far + "; 0"); await step(150)
            if st.startswith('walk'):
                k = int(st[4:] or 0)
                await ev(page, "joy.id=99; joy.x=0; joy.y=-0.25; 0"); await step(60 + int(os.environ.get('STUDIO_WALKSTEP', '6')) * k)
            elif st == 'stop':
                await ev(page, "joy.id=99; joy.x=0; joy.y=-0.25; 0"); await step(60)
                await ev(page, "joy.id=null; joy.x=0; joy.y=0; 0"); await step(9)
            elif st.startswith('guard'):
                k = int(st[5:] or 0)
                await ev(page, near); await step(60 + 55 * k)
            elif st.startswith('atk'):  # 構えてから通常攻撃1段目を出し、<コマ数>（1/60秒）進めた所。atk10＝接触（0.167秒）
                k = int(st[3:] or 10)
                await ev(page, near); await step(60)
                await ev(page, "P.lastMv=null; P.lastMvEnd=-9; P.buffer=null; tryAttack('light',P.facing); 0"); await step(k)
            elif st.startswith('idle'):
                k = int(st[4:] or 0)
                await step(70 * k)
            ims = []
            for v in VIEWS:
                if v in ('hand', 'sheath'):
                    await ev(page, "(" + CLOSE + ")('" + v + "')")
                elif v in CAM:
                    ox, oz = CAM[v]
                    await ev(page, "(()=>{ const fx=Math.sin(P.facing), fz=Math.cos(P.facing), gy=groundH(P.x,P.z); const rx=-fz, rz=fx; const ox=" + str(ox) + ", oz=" + str(oz) + ";"
                                   " const cx=P.x+rx*3.2*ox+fx*(0.6+3.2*oz), cz=P.z+rz*3.2*ox+fz*(0.6+3.2*oz);"
                                   " cam.override={p:new THREE.Vector3(cx,gy+1.05,cz),l:new THREE.Vector3(P.x+fx*0.3,gy+0.7,P.z+fz*0.3),fov:42}; return 0; })()")
                else:
                    await ev(page, "cam.override=null; 0")
                await page.wait_for_timeout(250)
                f = OUT / f'{st}-{v}.png'
                await page.screenshot(path=str(f)); ims.append((v, f))
            await ev(page, "cam.override=null; 0")
            report[st] = await ev(page, 'window.__meshCheck()')
            if os.environ.get('STUDIO_PROBE'):  # 状態ごとに測る式（例：刃先の高さ）。結果を studio.json の <状態>:probe に
                report[st + ':probe'] = await ev(page, os.environ['STUDIO_PROBE'])
            # 並べた画像（体の部分を切り出す）
            tiles = []
            for v, f in ims:
                im = Image.open(f).convert('RGB'); w, h = im.size
                box = (0.1, 0, 0.9, 1) if v in ('hand', 'sheath') else ((0.3, 0.25, 0.7, 0.9) if v == 'game' else (0.3, 0.05, 0.7, 0.95))
                c = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))); c = c.resize((300, int(300 * c.height / c.width)))
                d = ImageDraw.Draw(c); d.rectangle((0, 0, 130, 14), fill=(0, 0, 0)); d.text((3, 2), f'{st} {v}', fill=(255, 255, 0)); tiles.append(c)
            hh = max(t.height for t in tiles); S = Image.new('RGB', (300 * len(tiles), hh), (30, 30, 30))
            for i, t in enumerate(tiles): S.paste(t, (300 * i, 0))
            S.save(OUT / f'sheet-{st}.png')
        (OUT / 'studio.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
        print('[pose-studio]', ' '.join(STATES), flush=True)
        await browser.close()

asyncio.run(main())
