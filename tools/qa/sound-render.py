#!/usr/bin/env python3
"""鉈の一撃の音を、ゲーム本体の音の関数そのままでオフライン描き出し（OfflineAudioContext）し、WAV と数値を出す。
使い方：source tools/qa/setup.sh; python3 tools/qa/sound-render.py <出力フォルダ>
出すもの：各案（cur・A・B・C）の振る音・命中音の単体、空振り・単発・連打の並び（ゲームの記録した時刻で並べる＝イベント記録から合成）、数値の表。
数値は波形から計算したもの。人が聴いた評価ではない。"""
import asyncio, base64, json, os, struct, sys, wave
from pathlib import Path
from urllib.parse import urlsplit
import numpy as np
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
SR = 48000
VARS = ['cur', 'A', 'B', 'C']
# 2026-12-03：並びと比べる1本は、ゲームの中の大きさのまま（係数で合わせない）。50ms の RMS は大きさの近似で、質の基準ではないため。
MATCH = os.environ.get('SND_MATCH') == '1'
print('[sound-render] 開始', flush=True)

RENDER = r"""(async(spec)=>{
  // spec: {variant:'cur'|'A'|'B', kind:'swing'|'hit', dur}
  const sAC=AC, sM=master, sMuted=S.muted, sSnd=ATK_PROTO.snd, lastHit=nataHitT;
  const off=new OfflineAudioContext(1,Math.ceil(spec.dur*48000),48000);
  AC=off; master=off.createGain(); master.gain.value=0.6; master.connect(off.destination); S.muted=false; noiseBuf=null;
  try{
    nataHitT=-9; // 描き出しごとに時計は0秒。案をまたいで同時命中と判定しない。
    if(spec.variant==='cur') sfx(spec.kind==='swing'?'swing':'hit');
    else { ATK_PROTO.snd=spec.variant; sfx(spec.kind==='swing'?'swingP':'hitP'); }
    const buf=await off.startRendering(); const d=buf.getChannelData(0);
    let bad=0; for(const x of d) if(!Number.isFinite(x)) bad++;
    const u8=new Uint8Array(d.buffer.slice(0)); let bin=''; for(let i=0;i<u8.length;i+=0x8000) bin+=String.fromCharCode.apply(null,u8.subarray(i,i+0x8000));
    return {b64:btoa(bin), bad};
  } finally { AC=sAC; master=sM; S.muted=sMuted; ATK_PROTO.snd=sSnd; nataHitT=lastHit; noiseBuf=null; }
})"""


def wav(path, x):
    y = np.clip(x, -1, 1)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((y * 32767).astype('<i2').tobytes())


def metrics(x):
    a = np.abs(x); peak = float(a.max()) if len(a) else 0
    if peak <= 0:
        return {'peak_dB': -120}
    thr = peak * 10 ** (-40 / 20)
    nz = np.nonzero(a > thr)[0]
    start, end = int(nz[0]), int(nz[-1])
    env = np.convolve(a, np.ones(48) / 48, mode='same')   # 1ms の包絡
    ipk = int(np.argmax(env))
    win = int(0.05 * SR)  # 50ms の最大 RMS（短時間の大きさの近似）
    rms = max(float(np.sqrt(np.mean(x[i:i + win] ** 2))) for i in range(0, max(1, len(x) - win), int(0.005 * SR)))
    spec = np.abs(np.fft.rfft(x[start:end + 1] * np.hanning(end - start + 1)))
    fr = np.fft.rfftfreq(end - start + 1, 1 / SR)
    cent = float((spec * fr).sum() / max(1e-12, spec.sum()))
    low = float((spec[fr < 200] ** 2).sum() / max(1e-12, (spec ** 2).sum()))
    return {'lead_ms': round(start / SR * 1000, 2), 'peak_ms': round(ipk / SR * 1000, 2), 'len_ms': round((end - start) / SR * 1000, 1),
            'peak_dB': round(20 * np.log10(peak), 1), 'rms50_dB': round(20 * np.log10(max(rms, 1e-9)), 1),
            'centroid_Hz': int(cent), 'low_share': round(low, 2), 'clip': int((a >= 0.999).sum())}


async def main():
    html_path = ROOT / 'index.html'
    three = Path(os.environ['THREE_JS']).read_bytes()

    async def route(req):
        u = urlsplit(req.request.url)
        if u.path.endswith('/three.min.js'):
            return await req.fulfill(body=three, content_type='application/javascript')
        if u.netloc != 'game.local':
            return await req.abort()
        f = (ROOT / u.path.lstrip('/')).resolve()
        if u.path in ('/', '/index.html'):
            h = html_path.read_text(encoding='utf-8').replace('function updateNPCs(dt){', 'window.__ev=s=>eval(s);\nfunction updateNPCs(dt){')
            return await req.fulfill(body=h, content_type='text/html; charset=utf-8')
        if not f.is_file():
            return await req.fulfill(status=404, body='')
        return await req.fulfill(path=str(f))

    res = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(chromium_sandbox=False, args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        ctx = await b.new_context(viewport={'width': 640, 'height': 360}); await ctx.route('**/*', route)
        pg = await ctx.new_page(); pg.set_default_timeout(300000)
        await pg.goto('http://game.local/', timeout=300000)
        await pg.wait_for_function("window.__ev&&window.__ev(\"typeof sfx==='function'&&typeof NATA_SND==='object'\")")
        print('[sound-render] ページを読み込んだ', flush=True)
        for v in VARS:
            for k in ['swing', 'hit']:
                r = await pg.evaluate("(spec)=>window.__ev(" + json.dumps(RENDER) + ")(spec)", {'variant': v, 'kind': k, 'dur': 0.4})
                x = np.frombuffer(base64.b64decode(r['b64']), dtype='<f4').astype(np.float64)
                res[(v, k)] = x
                wav(OUT / f'{v}-{k}.wav', x)
                m = metrics(x); m['nonfinite'] = r['bad']
                print(f'[sound-render] {v} {k} {m}', flush=True)
                res[(v, k, 'm')] = m
        await b.close()
    # 大きさをそろえる：命中音の 50ms 最大 RMS を現行に合わせる係数（近似。聴感で同じとは限らない）
    ref = res[('cur', 'hit', 'm')]['rms50_dB']
    gains = {v: 10 ** ((ref - res[(v, 'hit', 'm')]['rms50_dB']) / 20) for v in VARS}
    use = gains if MATCH else {v: 1.0 for v in VARS}
    # 並び：ゲームで記録した時刻（押してから 振る音 cur=0s／案=0.075s、命中 0.167s）。連打は 1段目→2段目→3段目の間隔に近い 0.36秒ごと
    def place(v, events, total, g):
        y = np.zeros(int(total * SR))
        for t, k in events:
            x = res[(v, k)] * g; i = int(t * SR); n = min(len(x), len(y) - i); y[i:i + n] += x[:n]
        return y
    seqs = {}
    for v in VARS:
        sw = 0.0 if v == 'cur' else 0.075
        whiff = [(i * 0.6 + sw, 'swing') for i in range(3)]
        single = [(sw, 'swing'), (0.167, 'hit')]
        mash = [(i * 0.36 + sw, 'swing') for i in range(10)] + [(i * 0.36 + 0.167, 'hit') for i in range(10)]
        g = use[v]
        seqs[v] = np.concatenate([place(v, whiff, 1.8, g), np.zeros(int(0.4 * SR)), place(v, single, 0.8, g), np.zeros(int(0.4 * SR)), place(v, mash, 3.8, g)])
        wav(OUT / f'seq-{v}.wav', seqs[v] * 0.9)
    # 比べやすい1本：現行→案B→案C（間に0.8秒の無音）
    gap = np.zeros(int(0.8 * SR))
    wav(OUT / 'compare-cur-B-C.wav', np.concatenate([seqs['cur'], gap, seqs['B'], gap, seqs['C']]) * 0.9)
    table = {'gain_to_match_cur_dB': {v: round(20 * np.log10(g), 1) for v, g in gains.items()}, 'sequence_gain_applied': MATCH,
             'metrics': {f'{v}-{k}': res[(v, k, 'm')] for v in VARS for k in ['swing', 'hit']}}
    (OUT / 'sound-metrics.json').write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding='utf-8')
    print('[sound-render] 終了', json.dumps(table['gain_to_match_cur_dB']), flush=True)

asyncio.run(main())
