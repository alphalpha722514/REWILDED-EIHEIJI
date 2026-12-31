#!/usr/bin/env python3
"""再生の記録（いつ・どの曲を・どこから・どう入れて・どう消すか）から「鳴るはずの音」を合成し、録音全体から引き算する。
使い方：render.py 録音.raw 記録.json 音源フォルダ   記録.json＝{"ev":[…], "vol":1}
録音の全部の50ミリ秒ごとに、左右別・全部の高さで残りを見る。音飛び・余計な音・大きさや入れ替えの長さの違いは、どこにあっても残りに出る。
合成は engine.js とは別に書いた物。音源は ffmpeg で解いた物を使う。"""
import json, os, subprocess, sys, tempfile
import numpy as np
SR = 48000; H = os.path.dirname(os.path.abspath(__file__)); T = {t['id']: t for t in json.load(open(os.path.join(H, 'manifest.json'), encoding='utf-8'))['tracks']}
def ref(i, folder):
    c = os.path.join(tempfile.gettempdir(), 'mu2a-full-' + T[i]['sha256'][:16] + '.f32')
    if not os.path.exists(c):
        tmp = c + '.%d' % os.getpid(); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(folder, T[i]['path'].split('/')[-1]), '-f', 'f32le', '-ac', '2', '-ar', str(SR), tmp], check=True); os.replace(tmp, c)
    return np.memmap(c, np.float32, 'r').reshape(-1, 2)
def ramp(t, f):                       # f＝(始まり, 長さ, 前の大きさ, 後の大きさ, 形)
    a, d, u, v, c = f; x = np.clip((t - a) / max(d, 1e-9), 0, 1)
    if c != 'equal': return u + (v - u) * x
    q = np.arange(17) / 16; y = u + (v - u) * np.sin(q * np.pi / 2) if v >= u else v + (u - v) * np.sin((1 - q) * np.pi / 2); return np.interp(x, q, y)
def voices(ev):
    """記録から、声（鳴る1本1本）を作る。声＝曲・始まりの時刻・曲の中の位置・大きさの移り変わりの並び"""
    V = []; on = {}; book = None
    for e in ev:
        g = 10 ** (T[e['id']]['initial_relative_gain_db'] / 20) if e.get('id') in T else 0
        if e['ev'] == '始める':
            on[e['deck']] = v = dict(id=e['id'], at=e['at'], off=e['off'], end=None, f=[(e['at'], e['d'], 0, g, e['c'])]); V.append(v); book = None
        elif e['ev'] == '消す' and e['deck'] in on:
            v = on[e['deck']]; v['f'].append((e['at'], e['d'], e['v'], 0, e['c'])); v['end'] = e['at'] + e['d']
        elif e['ev'] == '短く消す' and e['deck'] in on:
            v = on[e['deck']]; v['f'].append((e['at'], e['d'], e['v'], 0, 'linear')); v['end'] = e['at'] + e['d']
        elif e['ev'] == '戻る' and e['deck'] in on:
            v = on[e['deck']]; v['f'].append((e['at'], e['d'], e['v'], g, e['c'])); v['end'] = None
        elif e['ev'] == 'くり返しの予約': book = e
        elif e['ev'] == 'くり返し' and book and abs(book['at'] - e['at']) < 1e-4:
            o = on[1 - book['deck']]; o['f'].append((book['from'], book['cut'], book['v0'], 0, 'linear')); o['end'] = book['from'] + book['cut']
            on[book['deck']] = v = dict(id=book['id'], at=book['at'], off=0, end=None, f=[(book['at'], book['fi'], book['v0'] * book['f0'], book['v0'], 'linear')]); V.append(v); book = None
    return V
def spec(ev):
    """記録の数字が、決めた数字（tracks.py・マニフェスト）どおりか。引き算は「記録と音が同じか」しか見ないので、記録も一緒に間違えた時のために別に確かめる"""
    sys.dont_write_bytecode = True; sys.path.insert(0, H); from tracks import tracks
    P = tracks(os.path.join(H, 'manifest.json')); out = []; cur = {}
    for e in ev:
        if e['ev'] == '始める': cur[e['deck']] = (e['id'], e['at'], e['off'])
        if e['ev'] == 'くり返し' and e['id'] in P: pass
        if e['ev'] != 'くり返しの予約': continue
        p = P[e['id']]; g = 10 ** (T[e['id']]['initial_relative_gain_db'] / 20); q = cur.get(1 - e['deck']); room = max(0.05, p['end'] - p['le'] - 0.01)
        if not q or q[0] != e['id']: out.append([e['id'], '前の回が分からない']); continue
        gap = e['at'] - (q[1] + p['le'] - q[2]); br = abs(gap - 2.5) < 0.002
        if not br and abs(gap) > 0.002: out.append([e['id'], 'つなぎ目の時刻', round(gap, 4)])
        want = dict(f0=0, fi=1.2, cut=min(2.2, room)) if br else dict(f0=p['from'], fi=p['inn'], cut=min(p['out'], room)); want['v0'] = g; want['from'] = e['at'] - (2.5 if br else p.get('pre', 0))
        for k, v in want.items():
            if abs(e[k] - v) > 0.004: out.append([e['id'], k, round(e[k], 4), '決めた値', round(v, 4)])
        cur[e['deck']] = (e['id'], e['at'], 0)
    return out
def render(V, n, folder, vol):
    m = np.zeros((n, 2))
    for v in V:
        R = ref(v['id'], folder); a = max(0, int(np.ceil(v['at'] * SR - 1e-6))); b = min(n, int((v['end'] if v['end'] else 1e9) * SR), a + len(R) - int(v['off'] * SR) - 2)
        if b <= a: continue
        p = max(0.0, v['off'] * SR + a - v['at'] * SR); k = int(np.floor(p)); fr = p - k; s = np.asarray(R[k:k + b - a + 1], np.float64)
        s = s[:-1] * (1 - fr) + s[1:] * fr if fr > 1e-6 else s[:-1]   # 標本の間から始まる時は、直線でつなぐ（ブラウザーと同じ）
        t = np.arange(a, a + len(s)) / SR; g = np.zeros(len(s)); g[:] = v['f'][0][2]
        for f in v['f']:
            z = t >= f[0]; g[z] = ramp(t[z], f)
        m[a:a + len(s)] += s * g[:, None] * vol
    return m
def main():
    x = np.fromfile(sys.argv[1], '<i2'); x = x[:len(x) // 2 * 2].reshape(-1, 2) / 32768.0; q = json.load(open(sys.argv[2])); V = voices(q['ev']); m = render(V, len(x), sys.argv[3], q.get('vol', 1))
    # 録音の先頭と、音の時計のずれ（標本の数）を、はっきり鳴っている所で合わせる
    e = np.convolve((m ** 2).sum(1)[::480], np.ones(200), 'valid'); c = int(e[:max(1, min(len(e), 2000))].argmax()) * 480; w = m[c:c + 96000].mean(1); best = (-1, 0); y = np.concatenate([np.zeros(24000), x.mean(1), np.zeros(200000)])[c:c + 96000 + 96000]
    N = 1 << 18; r = np.fft.irfft(np.fft.rfft(y, N) * np.conj(np.fft.rfft(w, N)), N)[:96000]; d = int(np.abs(r).argmax()) - 24000
    y = np.zeros_like(m); a, b = max(0, -d), min(len(m), len(x) - d); y[a:b] = x[a + d:b + d]; B = 2400; n = (b - a) // B; r = ((y[a:a + n * B] - m[a:a + n * B]) ** 2).reshape(n, B, 2).mean(1); p = (m[a:a + n * B] ** 2).reshape(n, B, 2).mean(1)
    near = np.maximum.reduce([p, np.roll(p, 1, 0), np.roll(p, -1, 0)]); bad = (r > 0.002 * near + 10 ** (-7.2)).any(1); bad[:1] = False; bad[-4:] = False   # 残りが、鳴るはずの力の 0.2%（-27dB）と -72dBFS の両方を超えた所
    late = d / SR; far = [] if 0 <= late <= 0.2 else [round(late, 3)]   # 出口までの遅れ。いつもは約0.085秒
    t = a / SR + np.arange(n) * 0.05; hit = [dict(t=round(float(t[i]), 2), 残り=round(float(10 * np.log10(r[i].max() + 1e-12)), 1), はず=round(float(10 * np.log10(p[i].max() + 1e-12)), 1)) for i in np.where(bad)[0]]
    ok = p.max(1) > 1e-5; print(json.dumps(dict(sec=round(n * 0.05, 1), voices=len(V), shift=round(d / SR, 4), bad=len(hit), worst=hit[:4], 決まりと違う=spec(q['ev'])[:4], 遅れ=far, 残り中央=round(float(np.median(10 * np.log10(r.max(1)[ok] / p.max(1)[ok] + 1e-12))), 1) if ok.any() else None, 残り最大=round(float((10 * np.log10(r.max(1)[ok] / near.max(1)[ok] + 1e-12)).max()), 1) if ok.any() else None), ensure_ascii=False))
if __name__ == '__main__':
    main()
