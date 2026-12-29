#!/usr/bin/env python3
"""CF-1：同時に何体も当てた時の、音の重なり方を比べる。本編の効果音の関数を、進めたコマの実時間で波形にする（tools/par-ar7/sound.js）。測るのは、山の高さ・一番大きい50ミリ秒の大きさ・三連撃の間の大きさ・左右の広がり・低い音の割合。聞こえ方の良し悪しは決められない（実機で聞く）。
使い方：python3 -B tools/par-cf1/sound.py 比較版.html 出力フォルダ"""
import asyncio, base64, json, sys
from pathlib import Path
ARGV = sys.argv; HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); sys.argv = [ARGV[0], 'x', 'x', 'x']; import lab as L
import numpy as np
SND = (ROOT/'tools/par-ar7/sound.js').read_text(encoding='utf-8').replace('new OfflineAudioContext(1,', 'new OfflineAudioContext(2,').replace('const b=await off.startRendering(), d=b.getChannelData(0);', 'const b=await off.startRendering(), l0=b.getChannelData(0), r0=b.getChannelData(1), d=new Float32Array(l0.length*2); for(let i=0;i<l0.length;i++){ d[i*2]=l0[i]; d[i*2+1]=r0[i]; }')
JS = """(async()=>{ const j=%s, L=window.__lab; audioInit(); __cf1.set(j.mode); __ar7Fx.set({fx:!!j.fx,stop:!!j.fx,bal:'A'}); L.start(); L.skip(true); const Y=L.reset(j.n,'fan'); for(let i=0;i<30;i++){ L.put(Y); L.step(1000/60); } L.clear(); __ar7Sound.begin(2.2); const t0=L.now(); let sw=L.swings(), c=[['N1',.10],['N2',.32]]; __run.click(); for(let i=0;i<120;i++){ const a=P.atk; if(L.swings()!==sw){ sw=L.swings(); if(P.atk) L.put(Y); } if(c.length&&a&&a.id===c[0][0]&&a.t*(a.sp||1)>=c[0][1]-1e-9){ __run.click(); c.shift(); } __ar7Sound.at((L.now()-t0)/1000); L.step(1000/60); } const r=await __ar7Sound.end(), G=L.log(); L.skip(false); return {wav:r.wav,hits:G.H.map(h=>[h.atk,+((h.t-t0)/1000).toFixed(3)])}; })()"""


async def main():
    from playwright.async_api import async_playwright
    html = Path(ARGV[1]).read_text(encoding='utf-8'); out = Path(ARGV[2]); out.mkdir(parents=True, exist_ok=True); R = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=L.ARGS, chromium_sandbox=False); _, p = await L.page(b, html, 'par-cf1'); await L.ev(p, SND+'\n;0')
        for fx in (False, True):
            for n in (1, 3, 5):
                for m in 'ABC':
                    r = await p.evaluate('s=>window.__ev(s)', JS % json.dumps({'mode': m, 'n': n, 'fx': fx})); w = base64.b64decode(r['wav']); x = np.frombuffer(w[44:], dtype='<i2').astype(float).reshape(-1, 2)/32767; k = int(.05*44100); e = np.convolve((x**2).mean(1), np.ones(k)/k, 'same'); t = [h[1] for h in r['hits']]; a, z = int(max(0, t[0]-.02)*44100), int((t[-1]+.25)*44100)
                    (out/f"{m}-{n}-{'fx' if fx else 'base'}.wav").write_bytes(w); q = {'候補': m, '敵': n, '第三段の音': '改良' if fx else '基準', '命中': len(t), '命中の間の秒': round(t[-1]-t[0], 3), '山': round(float(np.abs(x).max()), 3), '一番大きい50ms(dB)': round(10*np.log10(e.max()+1e-12), 1), '命中の間の平均(dB)': round(10*np.log10((x[a:z]**2).mean()+1e-12), 1), '左右の差(dB)': round(10*np.log10(((x[:, 0]-x[:, 1])**2).mean()/((x**2).mean()+1e-12)+1e-9), 1), '30ms以内に重なる命中': sum(b-a < .03 for a, b in zip(t, t[1:]))}; R.append(q); print(json.dumps(q, ensure_ascii=False), flush=True)
        await b.close()
    (out/'sound.json').write_text(json.dumps(R, ensure_ascii=False, indent=1))

asyncio.run(main())
