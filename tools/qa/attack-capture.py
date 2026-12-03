#!/usr/bin/env python3
"""鍛えた鉈（Lv2）の通常攻撃を、ゲームの時計を止めて1/60秒ずつ進め、各コマの画面と出来事を記録する。
使い方：source tools/qa/setup.sh; python3 tools/qa/attack-capture.py <作業ツリー> <出力フォルダ> [cur|A|B] [幅 高さ]
CAP_SEQ（既定 "w0,h40,h80"）：w=空振り（背を向けて振る）・h=命中、数字は押すコマ。CAP_FRAMES で全体のコマ数。
記録はゲームの時計を1/60秒ずつ進めたもの（等速の動画にするときは60コマ/秒で並べる）。"""
import asyncio, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
VAR = sys.argv[3] if len(sys.argv) > 3 else 'cur'
PROTO = VAR != 'cur'
SEQ = [(x[0], int(x[1:])) for x in os.environ.get('CAP_SEQ', 'w0,h40,h80').split(',')]
W, H = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1280, 720)
FRAMES = int(os.environ.get('CAP_FRAMES', '110'))

SETUP = r"""(async()=>{
  window.__log=[];
  const _sfx=sfx; sfx=function(k,...a){ window.__log.push({t:+S.time.toFixed(3),ev:'sfx',k}); return _sfx(k,...a); };
  const _de=damageEnemy; damageEnemy=function(e,d,kind,...a){ const r=_de(e,d,kind,...a); window.__log.push({t:+S.time.toFixed(3),ev:'damage',d:Math.round(d),kind,state:e.state,hp:e.hp}); return r; };
  for(const e of enemies.slice()) if(e.mode==='duel'&&!e.removed) removeEnemy(e);
  F11.hold=true; S.slowmo=0; S.hitstop=0;
  const t=P3F_SITE.tower; P.x=t.x-4; P.z=t.z-2; P.facing=Math.PI*0.5; setCam(P.facing);
  const e=spawnEnemy('monkey',P.x+Math.sin(P.facing)*1.9,P.z+Math.cos(P.facing)*1.9,'duel',{aggro:true});
  e.rot=P.facing+Math.PI; e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=99; e.ind.visible=false; e.stars.visible=false;
  window.__foe=e; P.st=100; P.atk=null; P.buffer=null;
  if(window.__proto!==undefined&&typeof ATK_PROTO!=='undefined'){ ATK_PROTO.on=window.__proto; if(window.__snd) ATK_PROTO.snd=window.__snd; }
  for(let i=0;i<20;i++) f11Sim(1/60);
  return true;
})()"""

STEP = r"""(()=>{
  f11Sim(1/60);
  const a=P.atk, e=window.__foe;
  const tip=a?swingPts(a,a.t)[2]:null;
  return {t:+S.time.toFixed(3), atk:a?{id:a.id,t:+a.t.toFixed(3),a0:+a.a0.toFixed(3),a1:+a.a1.toFixed(3),dur:+a.dur.toFixed(3),landed:a.landed}:null,
    tip:tip?[+tip.x.toFixed(2),+tip.y.toFixed(2),+tip.z.toFixed(2)]:null,
    foe:{state:e.state,hp:e.hp,flash:+(e.flash||0).toFixed(3),push:e.h36?+Math.hypot(e.h36.x,e.h36.z).toFixed(3):0},
    hitstop:+S.hitstop.toFixed(3), shake:+S.shake.toFixed(3), log:window.__log.splice(0)};
})()"""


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

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await browser.new_context(viewport={'width': W, 'height': H}, has_touch=W < 600, is_mobile=W < 600)
        await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(300000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=300000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await page.select_option('#shopCheckCase', 'duel1') if False else None
        await page.evaluate("()=>window.__ev(\"$('shopCheckCase').value='duel1'\")")
        await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await page.evaluate(f"()=>{{window.__proto={'true' if PROTO else 'false'};window.__snd='{VAR if PROTO else ''}';}}")
        await page.evaluate("()=>window.__ev(" + json.dumps(SETUP) + ")")
        await page.wait_for_timeout(800)
        rows = []
        acts = dict((f, k) for k, f in SEQ)
        for i in range(FRAMES):
            if i in acts:
                js = "P.x=window.__foe.x-1.9;P.z=window.__foe.z;P.st=100;" + ("P.facing=-Math.PI/2;" if acts[i] == 'w' else "P.facing=Math.PI/2;") + "tryAttack('light',P.facing)"
                await page.evaluate("()=>window.__ev(" + json.dumps(js) + ")")
            row = await page.evaluate("()=>window.__ev(" + json.dumps(STEP) + ")")
            await page.wait_for_timeout(120)
            await page.screenshot(path=str(OUT / f'f{i:02d}.png'))
            rows.append(row)
        (OUT / 'timeline.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
        await browser.close()

asyncio.run(main())
