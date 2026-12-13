#!/usr/bin/env python3
"""F2 の音（音 案C のまま）の時刻・重なり・音割れの確かめ（2026-12-12、E-Final。QA 専用。試聴ではない）。
使い方：source tools/qa/setup.sh; python3 tools/par99f/sndsync.py <作業ツリー> <出力の JSON>
- 独立検証版で、構えから1段目（F0・F2）を 20/30/60Hz で押し、sfx が呼ばれた時刻（攻撃を押してからのゲームの時刻）と、右足の着地・命中のコマを記録する。
- 音そのものはゲームの sfx を OfflineAudioContext に描き出し（sound-render2.py と同じ方法）、記録した時刻に置いて重ねる：
  重ねた波形の最大（dBFS）・音割れのサンプル数・音ごとの山の時刻・「山から −20dB 以内」の区間の重なり。
- 数値は波形と記録から計算したもの。人が聴いた評価ではない（試聴未実施）。
"""
import asyncio, base64, json, os, sys
from pathlib import Path
from urllib.parse import urlsplit
import numpy as np
from playwright.async_api import async_playwright

ROOT = Path(sys.argv[1]).resolve(); OUTJ = Path(sys.argv[2]); SR = 48000
cap = (ROOT / 'tools/qa/pose-capture.py').read_text(encoding='utf-8')
SETUP = cap[cap.index('SETUP = r"""') + 12:]; SETUP = SETUP[:SETUP.index('"""')]
RENDER = r"""(async(k)=>{
  const sAC=AC, sM=master, sMuted=S.muted, lastHit=nataHitT;
  const off=new OfflineAudioContext(1,Math.ceil(.5*48000),48000);
  AC=off; master=off.createGain(); master.gain.value=0.6; master.connect(off.destination); S.muted=false; noiseBuf=null;
  try{ nataHitT=-9; ATK_PROTO.snd='C'; sfx(k); const buf=await off.startRendering(); const d=buf.getChannelData(0);
    const u8=new Uint8Array(d.buffer.slice(0)); let bin=''; for(let i=0;i<u8.length;i+=0x8000) bin+=String.fromCharCode.apply(null,u8.subarray(i,i+0x8000)); return btoa(bin);
  } finally { AC=sAC; master=sM; S.muted=sMuted; nataHitT=lastHit; noiseBuf=null; }
})"""
RUN = r"""((hz,cfg,foe)=>{ const st=n=>{ for(let i=0;i<n;i++) f11Sim(1/hz); };
  const base=window.__base||(window.__base=[P.x,P.z]);
  if(!window.__ssHook){ window.__ssHook=1; const _s=sfx; sfx=function(k,...a){ (window.__sslog||[]).push([k,+S.time.toFixed(4),P.atk?+P.atk.t.toFixed(4):null]); return _s(k,...a); }; }
  PAR_BODYE.on=true; PAR_BODYE.v=cfg==='F1'?2:1; PAR_BODYE.fx=false; PAR_BODYE.fx2=cfg==='F2'; PAR_HITE.on=false;
  joy.id=null; P.atk=null; P.buffer=null; P.dodge=null; P.st=STAM.max; P.lvx48=0; P.lvz48=0; P.lastMv=null; P.lastMvEnd=-9; S.hitstop=0;
  P.x=base[0]; P.z=base[1]; P.facing=Math.PI*.5; setCam(P.facing); const e=window.__foe; setState(e,'stun'); e.stunT=99; e.hp=e.maxHp;
  const d=foe?1.9:40; e.x=P.x+Math.sin(P.facing)*d; e.z=P.z+Math.cos(P.facing)*d; e.rot=P.facing+Math.PI; st(Math.round(hz*1.2));
  window.__sslog=[]; const t0=S.time; const hp=e.hp; tryAttack('light',P.facing); let land=null,hit=null,n=0;
  while(P.atk&&n<hz*1.2){ st(1); n++; const b=pm.par93&&pm.par93.b97; if(b&&b.land&&b.land[0]&&land==null) land=+(S.time-t0).toFixed(4); if(e.hp<hp&&hit==null) hit=+(S.time-t0).toFixed(4); }
  return {log:window.__sslog.map(([k,t,a])=>[k,+(t-t0).toFixed(4),a]),land,hit}; })"""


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
            html = file.read_text(encoding='utf-8'); anchor = 'function updateNPCs(dt){'
            return await request.fulfill(body=html.replace(anchor, 'window.__ev=s=>eval(s);\n' + anchor), content_type='text/html; charset=utf-8')
        return await request.fulfill(path=str(file))

    ev = lambda pg, s: pg.evaluate('(s)=>window.__ev(s)', s)
    R = {'events': {}, 'sounds': {}, 'mix': {}}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 960, 'height': 540}); await ctx.route('**/*', route)
        page = await ctx.new_page(); page.set_default_timeout(900000)
        await page.goto('http://game.local/previews/p3f-defense-check/index.html', timeout=600000)
        await page.wait_for_function("window.__ev&&window.__ev(\"S.mode==='title'\")")
        await ev(page, "$('shopCheckCase').value='duel1'; 0"); await page.locator('#btnNew').click()
        await page.wait_for_function("window.__ev(\"S.mode==='playing'&&REG.cur==='kamishihi'&&!REG.busy&&defensePreviewDuelN===1\")")
        await ev(page, "window.__proto=true; window.__move=false; window.__site=[18,-25]; 0"); await ev(page, SETUP)
        snd = {}
        for k in ['swingP', 'hitP', 'stompE', 'swing', 'hit']:
            x = np.frombuffer(base64.b64decode(await page.evaluate("(k)=>window.__ev(" + json.dumps(RENDER) + ")(k)", k)), dtype='<f4').astype(np.float64)
            snd[k] = x; a = np.abs(x); pk = float(a.max()) or 1e-9; nz = np.nonzero(a > pk * .1)[0]
            R['sounds'][k] = {'peak_dB': round(20 * np.log10(pk), 1), 'peak_ms': round(int(np.argmax(a)) / SR * 1000, 1), 'len20_ms': round((nz[-1] - nz[0]) / SR * 1000, 1) if len(nz) else 0}
        for hz in (60, 30, 20):
            for cfg in ('F0', 'F2'):
                for foe in (True, False):
                    r = await ev(page, f"({RUN})({hz},'{cfg}',{'true' if foe else 'false'})")
                    key = f'{cfg}-{hz}-{"hit" if foe else "miss"}'; R['events'][key] = r
                    y = np.zeros(int(.8 * SR)); spans = []
                    for k, t, a in r['log']:
                        if k not in snd: continue
                        x = snd[k]; i = int(t * SR); n = min(len(x), len(y) - i); y[i:i + n] += x[:n]
                        ax = np.abs(x); pk = ax.max(); nz = np.nonzero(ax > pk * .1)[0]
                        spans.append([k, round(t + nz[0] / SR, 4), round(t + nz[-1] / SR, 4), round(t + int(np.argmax(ax)) / SR, 4)])
                    pk = float(np.abs(y).max()) or 1e-9
                    ov = [[a[0], c[0], round(min(a[2], c[2]) - max(a[1], c[1]), 4)] for i, a in enumerate(spans) for c in spans[i + 1:] if min(a[2], c[2]) > max(a[1], c[1])]
                    R['mix'][key] = {'peak_dBFS': round(20 * np.log10(pk), 1), 'clip': int((np.abs(y) >= .999).sum()), 'spans': spans, 'overlap': ov}
                    print('[sndsync]', key, json.dumps({'log': r['log'], 'land': r['land'], 'hit': r['hit'], **R['mix'][key]}, ensure_ascii=False), flush=True)
        await b.close()
    OUTJ.write_text(json.dumps(R, ensure_ascii=False, indent=0), encoding='utf-8')

asyncio.run(main())
