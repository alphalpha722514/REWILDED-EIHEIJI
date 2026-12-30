#!/usr/bin/env python3
"""CF-1-F：強攻撃の比較の動画。左＝前の版（CF-1 で出ていた旧い動き）、右＝修正版。同じ敵・同じ入力・同じ時計。等速のあと、4分の1の速さ。
使い方：python3 -B tools/par-cf1f/film.py 比較版.html 出力.mp4 [--view=pc|phone|side] [--foes=1|5] [--three] [--run]　--three を付けると、AR-7 の版（改良版の基準）も左に並べる。--run は、走りながら「通常 → 強攻撃」を、走り寄る・自由に走る・門柱に当たる の3つの状況で、4つの版を並べる（真横から）"""
import asyncio, base64, io, json, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; ARGV = sys.argv[:]; A = [a for a in ARGV[1:] if not a.startswith('--')]; O = dict((a[2:].split('=', 1)+['1'])[:2] for a in ARGV[1:] if a.startswith('--'))
import importlib.util; sys.argv = ['x', 'x', 'x']; sp = importlib.util.spec_from_file_location('judge', HERE/'judge.py'); J = importlib.util.module_from_spec(sp); sp.loader.exec_module(J); ev = J.ev
from PIL import Image, ImageDraw, ImageFont
V = O.get('view', 'pc'); SIZE = (390, 844) if V == 'phone' else (1280, 720) if V == 'pc' else (960, 540); CROP = (.21, .3, .71, .8) if V == 'pc' else (0, 0, 1, 1)  # PC のゲームのカメラは主人公が小さいので、まわりだけを切り出す
W = 300 if V == 'phone' else 450 if 'run' in O else 600; NAME = {'単発': '強攻撃だけ（振り下ろし）', '一段→強': '通常1回 → 強攻撃（踏み込み斬り）', '二段→強': '通常2回 → 強攻撃（回転斬り）', '三段→強': '通常3回 → 強攻撃（振り下ろし）'}
SIDE = "{ const R0=renderer.render.bind(renderer); renderer.render=(s,c)=>{ if(c===camera&&S.mode==='playing'){ const p=c.position.clone(), q=c.quaternion.clone(), a=P.facing; c.position.set(P.x+Math.cos(a)*4.2+Math.sin(a)*.6,groundH(P.x,P.z)+1.5,P.z-Math.sin(a)*4.2+Math.cos(a)*.6); c.lookAt(P.x+Math.sin(a)*.6,groundH(P.x,P.z)+1.05,P.z+Math.cos(a)*.6); c.updateMatrixWorld(); const r=R0(s,c); c.position.copy(p); c.quaternion.copy(q); c.updateMatrixWorld(); return r; } return R0(s,c); }; }"  # 真横から見る（主人公の体の右側）


async def main():
    from playwright.async_api import async_playwright
    html = Path(A[0]).read_text(encoding='utf-8'); ar7 = (ROOT/J.REF['AR-7'][0]).read_text(encoding='utf-8'); C = {k: {'press': v, 'foes': J.fan(int(O.get('foes', 1))), 'secs': 1.9 if k == '三段→強' else 1.6, 'cf': 'C'} for k, v in J.SEQ.items()}
    if 'run' in O: C = {k: {**J.G['move'][k], 'secs': 1.2, 'stopAt': .6, 'cf': 'C'} for k in ('走り寄る・一段→強', '自由に走る52・一段→強', '門柱に当たる・一段→強')}; NAME.update({'走り寄る・一段→強': '離れた猿へ走り寄って、通常1回 → 強攻撃（沈まない時の例）', '自由に走る52・一段→強': '走りながら、通常1回 → 強攻撃（沈む時の例。どの版でも3回に1回ほど起きる）', '門柱に当たる・一段→強': '門柱に当たって進めない時に、通常1回 → 強攻撃'})
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=J.ARGS, chromium_sandbox=False)
        async def one(h, m):
            ctx, p = await J.lab.page(b, h, 'par-cf1', view=SIZE, dsf=1, clean=False)
            if V == 'side': await ev(p, SIDE+';0')
            await ev(p, J.POSE+'\n;0'); await ev(p, '__pose.start();0'); await p.wait_for_timeout(300); await ev(p, J.SETUP)
            if m == 'ar7': await ev(p, (ROOT/'tools/par-cf1/cf1.js').read_text(encoding='utf-8')+'\n;0')
            else: await ev(p, f"__cf1f.set('{m.split('+')[0]}',{{run:{str('+' in m).lower()}}});0")
            await ev(p, "__cf1.set('C');0"); await ev(p, '__pose.go({press:[[0,"H"]],secs:1});0'); r = {}; at = json.loads(await ev(p, 'JSON.stringify(__pose.spots())'))
            for k, sc in C.items(): r[k] = json.loads(await ev(p, f"JSON.stringify(__pose.go({json.dumps({**sc, **({'at': [*at[sc['at']][:2], J.math.radians(sc.get('dir', 0))]} if 'at' in sc else {}), 'draw': True, 'shots': True})}))"))
            await ctx.close(); return r
        who = ([('ar7', '基準：AR-7 の版')] if 'three' in O else [])+([('ar7', '基準：AR-7 の版'), ('cf1', '前の版（CF-1）'), ('fix', '修正版：足は CF-1 のまま（始めの設定）'), ('fix+run', '修正版：足は AR-7 までと同じ')] if 'run' in O else [('cf1', '前の版（CF-1）'), ('fix', '修正版（CF-1-F）')]); R = await asyncio.gather(*[one(ar7 if m == 'ar7' else html, m) for m, _ in who]); await b.close()
    fnt = lambda n: ImageFont.truetype(next(str(f) for f in Path('/usr/share/fonts').rglob('*') if f.suffix in ('.ttc', '.otf', '.ttf') and any(q in f.name.lower() for q in ('notosanscjk', 'ipag', 'gothic', 'takao'))), n); f1, f2 = fnt(20), fnt(15); H = round(W*SIZE[1]/SIZE[0]); t = Path(tempfile.mkdtemp()); n = 0
    for k in C:
        N = min(len(r[k]['shots']) for r in R); pics = []
        for i in range(N):
            im = Image.new('RGB', (W*len(R)+8*(len(R)-1), H+58), (17, 17, 19)); d = ImageDraw.Draw(im); d.text((10, 5), NAME[k], font=f1, fill=(255, 236, 200))
            for j, (r, (_, w)) in enumerate(zip(R, who)):
                q = Image.open(io.BytesIO(base64.b64decode(r[k]['shots'][i].split(',')[1]))).convert('RGB'); q = q.crop([round(c*z) for c, z in zip(CROP, (*q.size, *q.size))]).resize((W, H)); im.paste(q, (j*(W+8), 58)); d.text((j*(W+8)+10, 33), w, font=f2, fill=(150, 220, 160) if j == len(R)-1 else (230, 170, 150))
            f = t/f'{k}-{i:03}.jpg'; im.save(f, quality=90); pics.append((f, im))
        for rep in (1, 4):
            for i, (f, im) in enumerate(pics):
                g = f
                if rep == 4: g = t/f'{k}-{i:03}s.jpg'; ImageDraw.Draw(im).text((im.width-150, 8), '4分の1の速さ', font=f2, fill=(255, 210, 120)); im.save(g, quality=90)
                for _ in range(rep+(18 if i == N-1 else 0)): (t/f'v{n:05}.jpg').symlink_to(g); n += 1
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '60', '-i', str(t/'v%05d.jpg'), '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', A[1]], check=True); print(A[1], n, 'コマ', Path(A[1]).stat().st_size)

if __name__ == '__main__': asyncio.run(main())
