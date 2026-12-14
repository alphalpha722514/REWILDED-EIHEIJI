#!/usr/bin/env python3
"""KI-01 の場面の画面を、カメラの修正の前と後で同じ条件で撮る（2026-12-14、Phase 1-B の審査の資料。QA 専用）。
使い方：source tools/qa/setup.sh; python3 tools/par101/camshots.py <作業ツリー> <出力フォルダ> [fps（既定 60）]
- カメラ・ダメージの数字・体力の帯は、ゲームの時計（1コマずつ）だけで進める（撮る間の実際の時間で動かない。2026-12-14 の1回目は実際のコマも進めてしまい、0.9m の動きに見えた）。
- tools/par101/camstab.py の ki01 と同じ立ち位置（左柵の端・正面 1.9m の敵・試作のカメラあり）で、ゲームの時計を止めて1コマずつ進め、
  1/10秒ごとに画面を撮る（old＝CAM_FIX.on=false、fix＝修正）。主人公の画面の表示（体力・手持ちなど）はそのまま。
- 出すもの：<old|fix>/NNN.png と、横に並べた sheet-old.png・sheet-fix.png（撮った時刻を下に書く）、cam.json（コマごとのカメラの位置）。
"""
import asyncio, json, math, os, sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gamepage import ARGS, start, ev
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
FPS = int(sys.argv[3]) if len(sys.argv) > 3 else 60
INIT = r"""((fix)=>{ F11.hold=true; S.hitstop=0; S.slowmo=0; S.shake=0; CAM_FIX.on=fix; PAR.on=true; ATK_PROTO.on=true; ATK_PROTO.step=true; ATK_PROTO.cam=true; cam.atkP=0; cam.atkHold=0; cam.manualT=0;
  const L=P3F_SITE.left, e=enemies.find(o=>o.mode==='duel'&&!o.removed&&o.state!=='dead'); for(const o of enemies) if(o!==e&&o.mode==='duel'&&!o.removed){ o.x=L.x-30; o.z=L.z; setState(o,'stun'); o.stunT=999; }
  e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=999; e.pk=0; if(e.h36){ e.h36.x=0; e.h36.z=0; }
  P.x=L.x+1.4; P.z=L.z+1.2; P.facing=-Math.PI/2; P.atk=null; P.buffer=null; P.st=100; P.lastMv=null; P.lastMvEnd=-9; e.x=P.x+Math.sin(P.facing)*1.9; e.z=P.z+Math.cos(P.facing)*1.9;
  if(!window.__uc){ window.__uc=updateCamera; window.__ul=updateLabels; updateCamera=()=>{}; updateLabels=()=>{}; } // 実際のコマがカメラと数字を進めないように（撮る間の時間で動かない）
  setCam(P.facing); cam.init=false; window.__cs={dt:1/%FPS%,i:0,e}; return 0; })"""
TICK = r"""((n,press)=>{ const c=window.__cs; if(press){ P.lastMv=null; P.lastMvEnd=-9; P.buffer=null; tryAttack('light',P.facing); }
  for(let k=0;k<n;k++){ f11Sim(c.dt); window.__uc(Math.min(c.dt,0.05)); window.__ul(c.dt); c.i++; }
  renderer.render(scene,camera); const p=cam.pos; return [c.i,+(c.i*c.dt).toFixed(3),+p.x.toFixed(3),+p.y.toFixed(3),+p.z.toFixed(3),+cam.curDist.toFixed(3)]; })"""


async def main():
    res = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=ARGS)
        for tag, fix in (('old', False), ('fix', True)):
            ctx, pg, errs = await start(b, ROOT, 1280, 720, 'mixed')
            await ev(pg, "for(const e of enemies) if(e.mode==='duel'&&!e.removed){ e.aggro=false; setState(e,'stun'); e.stunT=999; } SZ.x=P3F_SITE.left.x+25; SZ.z=P3F_SITE.left.z; SZ.order='wait'; 0")
            await ev(pg, INIT.replace('%FPS%', str(FPS)) + f"({'true' if fix else 'false'})")
            await ev(pg, f"({TICK})({round(1.5 * FPS)},false)")
            d = OUT / tag; d.mkdir(exist_ok=True); rows = []
            step = max(1, round(FPS / 10))
            for k in range(26):
                r = await ev(pg, f"({TICK})({step if k else 0},{'true' if k == 1 else 'false'})")
                rows.append(r)
                await pg.screenshot(path=str(d / f'{k:03d}.png'))
            res[tag] = rows
            await ctx.close()
        await b.close()
    (OUT / 'cam.json').write_text(json.dumps(res), encoding='utf-8')
    for tag in res:
        ims = [Image.open(OUT / tag / f'{k:03d}.png').convert('RGB').resize((320, 180)) for k in range(26)]
        sheet = Image.new('RGB', (320 * 6, 200 * 5), 'white'); dr = ImageDraw.Draw(sheet)
        for k, im in enumerate(ims[1:]):
            x, y = (k % 6) * 320, (k // 6) * 200; sheet.paste(im, (x, y))
            r = res[tag][k + 1]; prev = res[tag][k]
            mv = math.dist(r[2:5], prev[2:5])
            dr.text((x + 4, y + 182), f'{tag} t={round(r[1] - 1.5, 2)}s move {mv:.2f}m', fill='black')
        sheet.save(OUT / f'sheet-{tag}.png')
    print('[camshots]', OUT, flush=True)

asyncio.run(main())
