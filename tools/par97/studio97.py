#!/usr/bin/env python3
"""PA-R 全身動作の再建試験（2026-12-11）の撮影と時系列の記録。QA 専用で本編に入れない。
使い方：source tools/qa/setup.sh; python3 tools/par97/studio97.py <作業ツリー> <出力フォルダ> <場面>
場面：
  ref-stand  現行（試遊版のまま）：構え（敵 1.9m）→ 通常攻撃1段目 → 戻る。1/60秒ずつ
  ref-run    現行：敵 6m 先へ走り、敵の手前で通常攻撃1段目 → 戻る
  proto      試作（tools/par97/body97.js）：ゲームの時計を止め、試作の時刻 τ を 1/60秒ずつ進めて姿勢を作る（構え→1段目→構え）
環境変数：
  S97_VIEWS（既定 "game"。game・side・front・back・oblique をカンマで。視点ごとに別の実行の中で撮り直す）
  S97_W・S97_H（既定 960×540）、S97_NOFX=1（流線・火花・命中の粒子（従来の破片を含む）・F2 の流線と命中の印・判定線を隠す。既定 1）、S97_MESH=1（貫通の検査を毎コマ）
  S97_CFG（試作の設定の JS。例 "B97.cfg.head=0"）、S97_FRAMES（コマ数の上書き）、S97_HZ（現行の記録の1コマ＝1/HZ 秒。既定 60）
出すもの：<視点>/NNN.png、series.json（毎コマの __m97()）、<視点>.mp4（30fps・等速）、<視点>-slow.mp4（1/4）。
"""
import asyncio, json, os, sys, subprocess
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
SCENE = sys.argv[3]
VIEWS = os.environ.get('S97_VIEWS', 'game').split(',')
W, H = int(os.environ.get('S97_W', '960')), int(os.environ.get('S97_H', '540'))
HERE = Path(__file__).resolve().parent
QA = ROOT / 'tools' / 'qa'
SETUP = (QA / 'pose-capture.py').read_text(encoding='utf-8')
SETUP = SETUP[SETUP.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]
NOHUD = r"""(()=>{ const cv=renderer.domElement, keep=window.__keepLabels?document.getElementById('labels'):null; for(const el of document.body.querySelectorAll('*')){ if(el===cv||el.contains(cv)||cv.contains(el)) continue; if(keep&&(el===keep||el.contains(keep)||keep.contains(el))) continue; if(el.parentElement===document.body||el.parentElement&&el.parentElement.contains(cv)) el.style.visibility='hidden'; } return 0; })()"""
# 2026-12-14：S97_LABELS=1 でダメージの数字・敵の体力の帯（#labels、3D の上に重ねる文字）を残す（命中と空振りの見分けの確かめ。今までの審査の資料は隠していた）
# 視点：(右への割合, 前への割合, 距離 m, カメラの高さ m, 見る点の高さ m, 画角)。phone＝総監督の iPhone の録画に近い右後ろの斜め上（分析用の固定カメラ）
CAM = {'side': (1.0, 0.0, 3.4, .95, .72, 40), 'lside': (-1.0, 0.0, 3.4, .95, .72, 40), 'front': (0.0, 1.0, 3.4, .95, .72, 40), 'back': (0.0, -1.0, 3.4, .95, .72, 40),
       'oblique': (0.7071, 0.7071, 3.4, .95, .72, 40), 'phone': (0.82, -0.57, 2.5, 1.55, .85, 46), 'phoneL': (-0.6, -0.8, 2.6, 1.6, .85, 46)}


def cam_js(v):
    if v not in CAM:
        return "cam.override=null; 0"
    ox, oz, dd, hc, hl, fov = CAM[v]
    # 分析用の視点は、攻撃を始めた時の位置（__m97o）を中心に固定する（主人公が進んでもカメラは動かない）。見る点は P の 0.45m 前
    return ("(()=>{ const o=window.__m97o||{x:P.x,z:P.z,f:P.facing}; const fx=Math.sin(o.f), fz=Math.cos(o.f), gy=groundH(o.x,o.z); const rx=-fz, rz=fx;"
            " const cx=o.x+fx*0.45+(rx*%s+fx*%s)*%s, cz=o.z+fz*0.45+(rz*%s+fz*%s)*%s;"
            " cam.override={p:new THREE.Vector3(cx,gy+%s,cz),l:new THREE.Vector3(o.x+fx*0.45,gy+%s,o.z+fz*0.45),fov:%s}; return 0; })()") % (ox, oz, dd, ox, oz, dd, hc, hl, fov)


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

    series_all = {}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        for view in VIEWS:
            ctx = await browser.new_context(viewport={'width': W, 'height': H})
            await ctx.route('**/*', route)
            page = await ctx.new_page(); page.set_default_timeout(300000)
            ev = lambda s: page.evaluate('(s)=>window.__ev(s)', s)
            await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=300000)
            await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
            await ev("$('shopCheckCase').value='duel1'; 0")
            await page.locator('#btnNew').click()
            await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
            await ev("window.__proto=true; window.__move=false; window.__site=[6,-22]; 0")
            await ev(SETUP)
            await ev((HERE / 'metrics97.js').read_text(encoding='utf-8') + '; 0')
            if os.environ.get('S97_SET'):  # 例 "PAR_BODY97.on=true"（第2関門：ゲームの中の1段目を試作の作りで）
                await ev(os.environ['S97_SET'] + '; 0')
            if os.environ.get('S97_MESH'):
                await ev((QA / 'mesh-check.js').read_text(encoding='utf-8') + '; 0')
            if os.environ.get('S97_NOFX', '1') == '1':  # 体の動きだけを見る：流線・判定線・火花を出さない
                await ev("(()=>{ slashInit(); SLASH.mesh.layers.set(31); if(typeof parts!=='undefined') for(const p of parts) p.m.traverse(o=>o.layers.set(31)); if(typeof slashF2Init==='function'){ slashF2Init(); SLF.mesh.layers.set(31); SLF.acc.g.traverse(o=>o.layers.set(31)); } return 0; })()")  # 2026-12-13：命中の粒子（従来の破片を含む）・F2 の流線と命中の印も隠す
            if os.environ.get('S97_LABELS'): await ev('window.__keepLabels=true; 0')
            if os.environ.get('S97_HUD') != '1': await ev(NOHUD)  # 2026-12-14：S97_HUD=1 で通常のゲーム画面（画面の表示をすべて残す。Phase 2-D の2種類目の資料）
            HZ = int(os.environ.get('S97_HZ', '60'))  # 2026-12-12：現行の記録（ref-*）だけ、1コマの時間を 1/HZ 秒に（20/30Hz での演出の確かめ）
            step = lambda n: ev(f"for(let i=0;i<{n};i++) f11Sim(1/60); 0")
            stepHz = lambda n: ev(f"for(let i=0;i<{n};i++) f11Sim(1/{HZ}); 0")
            near = "(()=>{ const e=window.__foe; e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9; e.rot=P.facing+Math.PI; return 0; })()"
            frames = []
            hide_foe = view in ('front', 'oblique', 'lside') or bool(os.environ.get('S97_HIDEFOE'))
            if SCENE == 'proto':
                await ev((HERE / os.environ.get('S97_BODY', 'body97.js')).read_text(encoding='utf-8') + '; 0')  # 2026-12-12：S97_BODY=bodyE.js で E の試作
                if os.environ.get('S97_CFG'):
                    await ev(os.environ['S97_CFG'] + '; 0')
                await ev(near); await step(90)
                if hide_foe:  # 敵の体が主人公を隠す視点：的の位置だけ残して敵を遠くへ
                    await ev("(()=>{ const e=window.__foe; window.__b97target={x:e.x,z:e.z}; e.x+=Math.sin(P.facing)*40; e.z+=Math.cos(P.facing)*40; return 0; })()"); await step(2)
                await ev("window.__m97origin(); B97.begin(); 0")
                n = int(os.environ.get('S97_FRAMES', '0')) or await ev("Math.round(B97.cfg.T*60)+1")
                await ev(cam_js(view)); await page.wait_for_timeout(300)
                taus = [float(x) for x in os.environ['S97_TAUS'].split(',')] if os.environ.get('S97_TAUS') else [i / 60 for i in range(n)]  # 2026-12-12：主要ポーズだけ撮る時の時刻の列
                for i, tau in enumerate(taus):
                    if os.environ.get('S97_TAUS') and i == 0 and tau > 0:
                        for k in range(int(tau * 60)):  # 頭のばねを 0 から積分するため、前の時刻を通しておく
                            await ev(f"B97.frame({k}/60); 0")
                    await ev(f"B97.frame({tau}); 0")
                    await page.wait_for_timeout(60)
                    f = OUT / view / f'{i:03d}.png'; f.parent.mkdir(exist_ok=True)
                    await page.screenshot(path=str(f))
                    m = await ev("window.__m97()")
                    if os.environ.get('S97_MESH'):
                        m['mesh'] = await ev('window.__meshCheck()')
                    m['tau'] = round(tau, 4); frames.append(m)
                await ev("B97.end(); 0")
            else:
                await ev(near); await step(90)
                if hide_foe:  # 現行の記録は命中とヒットストップを残すため、敵は同じ場所で見えなくするだけ
                    await ev("(()=>{ window.__foe.m.g.traverse(o=>o.layers.set(31)); return 0; })()")
                if SCENE == 'ref-run':
                    await ev("(()=>{ const e=window.__foe; e.x=P.x+Math.sin(P.facing)*7.5; e.z=P.z+Math.cos(P.facing)*7.5; return 0; })()")
                    await ev("joy.id=99; joy.x=0; joy.y=-1; 0")
                    # 走り：敵まで約 2.4m になったら攻撃（走りの速さは毎回同じなので、同じコマで押す）
                    for _ in range(200):
                        await step(1)
                        d = await ev("Math.hypot(window.__foe.x-P.x,window.__foe.z-P.z)")
                        if d < 2.4:
                            break
                if os.environ.get('S97_MISS'):  # 2026-12-12：空振り（敵を遠くへ。頭は前を見る）
                    await ev("(()=>{ const e=window.__foe; e.x=P.x+Math.sin(P.facing)*40; e.z=P.z+Math.cos(P.facing)*40; return 0; })()"); await step(2)
                await ev("window.__m97origin(); 0")
                await ev(cam_js(view));
                await ev("P.lastMv=null; P.lastMvEnd=-9; P.buffer=null; tryAttack('light',P.facing); 0")
                if SCENE == 'ref-run':
                    await ev("joy.id=null; joy.x=0; joy.y=0; 0")
                n = int(os.environ.get('S97_FRAMES', '0')) or 48
                combo = json.loads(os.environ.get('S97_COMBO', '[]'))  # 2026-12-15（N2 の研究）：[[コマ, 'light'], …] そのコマを進める前に次の入力を足す
                for i in range(n):
                    if i:
                        for c in combo:
                            if c[0] == i:
                                await ev(f"tryAttack('{c[1]}',P.facing); 0")
                        await stepHz(1)
                    await page.wait_for_timeout(60)
                    f = OUT / view / f'{i:03d}.png'; f.parent.mkdir(exist_ok=True)
                    await page.screenshot(path=str(f))
                    m = await ev("window.__m97()")
                    if os.environ.get('S97_MESH'):
                        m['mesh'] = await ev('window.__meshCheck()')
                    m['tau'] = round(i / HZ, 4); frames.append(m)
            series_all[view] = frames
            await ctx.close()
        await browser.close()
    # 1つ目の視点の記録を時系列として残す（視点が変わっても姿勢は同じ。ref は毎回同じ入力）
    (OUT / 'series.json').write_text(json.dumps(series_all[VIEWS[0]], ensure_ascii=False), encoding='utf-8')
    for view in VIEWS:
        d = OUT / view
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '60', '-i', str(d / '%03d.png'), '-vf', 'fps=30,scale=960:-2', '-pix_fmt', 'yuv420p', str(OUT / f'{view}.mp4')], check=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '15', '-i', str(d / '%03d.png'), '-vf', 'scale=960:-2', '-pix_fmt', 'yuv420p', str(OUT / f'{view}-slow.mp4')], check=True)
    print('[studio97]', SCENE, VIEWS, len(series_all[VIEWS[0]]), 'frames', flush=True)

asyncio.run(main())
