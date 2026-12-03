#!/usr/bin/env python3
"""鉈の命中音を、音の層を1つずつ消して描き出し（OfflineAudioContext）、数値で比べる。2026-12-03。
使い方：source tools/qa/setup.sh; python3 tools/qa/sound-layers.py <出力フォルダ>
層（NATA_MUTE の名前）：cut（切断・接触の芯）・core（芯のある抵抗。案C だけ）・body（厚み）・tail（余韻）。
出すもの：各案・各層を消した WAV、帯域ごとの割合・音程らしさ・収まる速さの表（layers.json）。
数値は波形から計算したもの。人が聴いた評価ではない。"""
import asyncio, base64, json, os, sys, wave
from pathlib import Path
from urllib.parse import urlsplit
import numpy as np
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
SR = 48000
RENDER = r"""(async(spec)=>{
  const sAC=AC, sM=master, sMuted=S.muted, sSnd=ATK_PROTO.snd;
  const off=new OfflineAudioContext(1,Math.ceil(spec.dur*48000),48000);
  AC=off; master=off.createGain(); master.gain.value=0.6; master.connect(off.destination); S.muted=false; noiseBuf=null;
  for(const k of Object.keys(NATA_MUTE)) delete NATA_MUTE[k]; for(const k of spec.mute) NATA_MUTE[k]=true;
  try{
    if(spec.variant==='cur') sfx(spec.kind==='swing'?'swing':'hit');
    else { ATK_PROTO.snd=spec.variant; sfx(spec.kind==='swing'?'swingP':'hitP'); nataHitT=-9; }
    const buf=await off.startRendering(); const d=buf.getChannelData(0);
    const u8=new Uint8Array(d.buffer.slice(0)); let bin=''; for(let i=0;i<u8.length;i+=0x8000) bin+=String.fromCharCode.apply(null,u8.subarray(i,i+0x8000));
    return bin.length?btoa(bin):'';
  } finally { AC=sAC; master=sM; S.muted=sMuted; ATK_PROTO.snd=sSnd; noiseBuf=null; for(const k of Object.keys(NATA_MUTE)) delete NATA_MUTE[k]; }
})"""
BANDS = [(20, 200), (200, 1000), (1000, 4000), (4000, 16000)]


def wav(path, x):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def metrics(x):
    a = np.abs(x); peak = float(a.max())
    if peak <= 1e-6:
        return {'silent': True}
    env = np.convolve(a, np.ones(48) / 48, mode='same'); ip = int(np.argmax(env)); pe = env[ip]
    after = np.nonzero(env[ip:] < pe * 0.1)[0]
    nz = np.nonzero(a > peak * 0.01)[0]; seg = x[nz[0]:nz[-1] + 1]
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n=1 << 15)) ** 2; fr = np.fft.rfftfreq(1 << 15, 1 / SR)
    tot = sp.sum()
    bands = {f'{lo}-{hi}': round(float(sp[(fr >= lo) & (fr < hi)].sum() / tot), 3) for lo, hi in BANDS}
    lo = (fr >= 40) & (fr < 400); pk = fr[lo][np.argmax(sp[lo])]
    tonal = float(sp[lo].max() / max(1e-12, np.median(sp[lo])))  # 低い帯で1本の周波数がどれだけ突き出るか（大きいほど音程がある）
    flat = float(np.exp(np.mean(np.log(sp[(fr > 40) & (fr < 8000)] + 1e-20))) / np.mean(sp[(fr > 40) & (fr < 8000)]))
    cent = float((sp * fr).sum() / tot)
    # 立ち上がり：最初の音から包絡の山まで。減衰：山から -20dB まで
    return {'peak_dB': round(20 * np.log10(peak), 1), 'attack_ms': round((ip - nz[0]) / SR * 1000, 1),
            'decay20_ms': round((after[0] if len(after) else len(env) - ip) / SR * 1000, 1), 'len_ms': round(len(seg) / SR * 1000, 1),
            'centroid_Hz': int(cent), 'bands': bands, 'low_peak_Hz': int(pk), 'low_tonality': round(tonal, 1), 'flatness': round(flat, 3),
            'rms100_dB': round(20 * np.log10(max(1e-9, float(np.sqrt(np.mean(x[nz[0]:nz[0] + int(0.1 * SR)] ** 2))))), 1)}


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

    plan = [('cur', 'hit', []), ('cur', 'swing', []), ('B', 'swing', []), ('C', 'swing', [])]
    for v, layers in [('B', ['cut', 'body', 'tail']), ('C', ['cut', 'core', 'body', 'tail'])]:
        plan.append((v, 'hit', []))
        for l in layers:
            plan.append((v, 'hit', [l]))                          # その層を消す
            plan.append((v, 'hit', [m for m in layers if m != l]))  # その層だけ
    res = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 640, 'height': 360}); await ctx.route('**/*', route)
        pg = await ctx.new_page(); pg.set_default_timeout(300000)
        await pg.goto('http://game.local/', timeout=300000)
        await pg.wait_for_function("window.__ev&&window.__ev(\"typeof sfx==='function'&&typeof NATA_MUTE==='object'\")")
        for v, k, mute in plan:
            name = f'{v}-{k}' + (('-no-' + '-'.join(mute)) if mute else '')
            if len(mute) > 1:
                only = [l for l in (['cut', 'core', 'body', 'tail'] if v == 'C' else ['cut', 'body', 'tail']) if l not in mute]
                name = f'{v}-{k}-only-{only[0]}'
            r = await pg.evaluate("(spec)=>window.__ev(" + json.dumps(RENDER) + ")(spec)", {'variant': v, 'kind': k, 'mute': mute, 'dur': 0.35})
            x = np.frombuffer(base64.b64decode(r), dtype='<f4').astype(np.float64)
            wav(OUT / f'{name}.wav', x); res[name] = metrics(x)
            print(f'[sound-layers] {name} {json.dumps(res[name], ensure_ascii=False)}', flush=True)
        await b.close()
    (OUT / 'layers.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')

asyncio.run(main())
