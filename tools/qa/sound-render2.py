#!/usr/bin/env python3
"""鉈の振る音・命中音・強攻撃の音を、ゲームの音の関数（sfx）そのままで OfflineAudioContext に描き出して比べる（2026-12-04）。
使い方：source tools/qa/setup.sh; python3 tools/qa/sound-render2.py <出力フォルダ>
- 描き出す音：現行（cur）の swing・hit・heavySwing・heavyHit、案C の 12-03 の振る音（C0 の swing）、案C の swing・hit・heavySwing・heavyHit。
- 1回ごとに `nataHitT` を戻し、前の描き出しの命中時刻を持ち越さない（前回の約6dB の不具合の再発防止）。大きさは係数をかけない（ゲームの中のまま）。
- 並び：ゲームの時刻で置く（通常攻撃：現行の振る音は押した瞬間、試作は a0＝0.11秒、命中は 0.167秒。強攻撃：振る音は a0＝0.36秒、命中は NH0_HIT 秒）。
- 数値は波形から計算したもの。人が聴いた評価ではない。"""
import asyncio, base64, json, os, sys, wave
from pathlib import Path
from urllib.parse import urlsplit
import numpy as np
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
SR = 48000
NH0_HIT = float(os.environ.get('NH0_HIT', '0.483'))  # ゲームの記録：強攻撃 NH0 の命中は 0.483秒
PLAN = [('cur', 'swing'), ('cur', 'hit'), ('cur', 'heavySwing'), ('cur', 'heavyHit'),
        ('C0', 'swing'), ('C', 'swing'), ('C', 'hit'), ('C', 'heavySwing'), ('C', 'heavyHit')]
KEY = {'swing': 'swingP', 'hit': 'hitP', 'heavySwing': 'heavySwingP', 'heavyHit': 'heavyHitP'}
RENDER = r"""(async(spec)=>{
  const sAC=AC, sM=master, sMuted=S.muted, sSnd=ATK_PROTO.snd, lastHit=nataHitT;
  const off=new OfflineAudioContext(1,Math.ceil(spec.dur*48000),48000);
  AC=off; master=off.createGain(); master.gain.value=0.6; master.connect(off.destination); S.muted=false; noiseBuf=null;
  try{ nataHitT=-9;
    if(spec.variant==='cur') sfx(spec.kind); else { ATK_PROTO.snd=spec.variant; sfx(spec.key); }
    const buf=await off.startRendering(); const d=buf.getChannelData(0); let bad=0; for(const x of d) if(!Number.isFinite(x)) bad++;
    const u8=new Uint8Array(d.buffer.slice(0)); let bin=''; for(let i=0;i<u8.length;i+=0x8000) bin+=String.fromCharCode.apply(null,u8.subarray(i,i+0x8000));
    return {b64:btoa(bin),bad};
  } finally { AC=sAC; master=sM; S.muted=sMuted; ATK_PROTO.snd=sSnd; nataHitT=lastHit; noiseBuf=null; }
})"""
BANDS = [(20, 200), (200, 1000), (1000, 3000), (3000, 6000), (6000, 16000)]


def wav(path, x):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def metrics(x):
    a = np.abs(x); pk = float(a.max())
    if pk <= 1e-6:
        return {'silent': True}
    env = np.convolve(a, np.ones(48) / 48, mode='same'); ip = int(np.argmax(env))
    nz = np.nonzero(a > pk * 0.01)[0]; seg = x[nz[0]:nz[-1] + 1]
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=1 << 15)) ** 2; fr = np.fft.rfftfreq(1 << 15, 1 / SR); tot = sp.sum()
    after = np.nonzero(env[ip:] < env[ip] * 0.1)[0]
    m = (fr > 300) & (fr < 12000); tonal = float(sp[m].max() / max(1e-12, np.median(sp[m])))
    return {'peak_dB': round(20 * np.log10(pk), 1), 'peak_ms': round((ip - nz[0]) / SR * 1000, 1), 'len_ms': round(len(seg) / SR * 1000, 1),
            'decay20_ms': round((after[0] if len(after) else 0) / SR * 1000, 1), 'centroid_Hz': int((sp * fr).sum() / tot),
            'bands': {f'{lo}-{hi}': round(float(sp[(fr >= lo) & (fr < hi)].sum() / tot), 3) for lo, hi in BANDS},
            'tonal_peak': round(tonal, 1), 'clip': int((a >= 0.999).sum())}


async def main():
    three = Path(os.environ['THREE_JS']).read_bytes()

    async def route(req):
        u = urlsplit(req.request.url)
        if u.path.endswith('/three.min.js'):
            return await req.fulfill(body=three, content_type='application/javascript')
        if u.netloc != 'game.local':
            return await req.abort()
        if u.path in ('/', '/index.html'):
            h = (ROOT / 'index.html').read_text(encoding='utf-8').replace('function updateNPCs(dt){', 'window.__ev=s=>eval(s);\nfunction updateNPCs(dt){')
            return await req.fulfill(body=h, content_type='text/html; charset=utf-8')
        f = (ROOT / u.path.lstrip('/')).resolve()
        return await (req.fulfill(path=str(f)) if f.is_file() else req.fulfill(status=404, body=''))

    res = {}; table = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 640, 'height': 360}); await ctx.route('**/*', route)
        pg = await ctx.new_page(); pg.set_default_timeout(300000)
        await pg.goto('http://game.local/', timeout=300000)
        await pg.wait_for_function("window.__ev&&window.__ev(\"typeof sfx==='function'&&typeof NATA_SND==='object'&&!!NATA_SND.C0\")")
        for v, k in PLAN:
            r = await pg.evaluate("(spec)=>window.__ev(" + json.dumps(RENDER) + ")(spec)", {'variant': v, 'kind': k, 'key': KEY[k], 'dur': 0.4})
            x = np.frombuffer(base64.b64decode(r['b64']), dtype='<f4').astype(np.float64)
            res[(v, k)] = x; wav(OUT / f'{v}-{k}.wav', x)
            m = metrics(x); m['nonfinite'] = r['bad']; table[f'{v}-{k}'] = m
            print(f'[sound-render2] {v} {k} {json.dumps(m, ensure_ascii=False)}', flush=True)
        await b.close()

    def place(events, total):
        y = np.zeros(int(total * SR))
        for t, v, k in events:
            x = res[(v, k)]; i = int(t * SR); n = min(len(x), len(y) - i); y[i:i + n] += x[:n]
        return y
    gap = np.zeros(int(0.7 * SR))

    def light(v, sw):  # 空振り3回→単発→連打10回
        st = 0.0 if v == 'cur' else 0.11
        whiff = place([(i * 0.6 + st, sw, 'swing') for i in range(3)], 1.8)
        single = place([(st, sw, 'swing'), (0.167, 'cur' if v == 'cur' else 'C', 'hit')], 0.8)
        mash = place([(i * 0.36 + st, sw, 'swing') for i in range(10)] + [(i * 0.36 + 0.167, 'cur' if v == 'cur' else 'C', 'hit') for i in range(10)], 3.8)
        return np.concatenate([whiff, np.zeros(int(0.4 * SR)), single, np.zeros(int(0.4 * SR)), mash])

    def heavy(v):  # 空振り2回→命中2回
        return np.concatenate([place([(0.36, v, 'heavySwing')], 1.0), place([(0.36, v, 'heavySwing')], 1.0),
                               place([(0.36, v, 'heavySwing'), (NH0_HIT, v, 'heavyHit')], 1.0), place([(0.36, v, 'heavySwing'), (NH0_HIT, v, 'heavyHit')], 1.0)])
    seq = {'light-cur': light('cur', 'cur'), 'light-C0': light('C', 'C0'), 'light-C': light('C', 'C'), 'heavy-cur': heavy('cur'), 'heavy-C': heavy('C')}
    for k, y in seq.items():
        wav(OUT / f'seq-{k}.wav', y * 0.9)
    wav(OUT / 'compare-light-cur-C0-C.wav', np.concatenate([seq['light-cur'], gap, seq['light-C0'], gap, seq['light-C']]) * 0.9)
    wav(OUT / 'compare-heavy-cur-C.wav', np.concatenate([seq['heavy-cur'], gap, seq['heavy-C']]) * 0.9)
    (OUT / 'sound2-metrics.json').write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding='utf-8')
    print('[sound-render2] 終了', flush=True)

asyncio.run(main())
