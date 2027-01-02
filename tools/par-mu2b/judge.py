#!/usr/bin/env python3
"""MU-2B：ゲームの中で録った音から、「鳴るはずの音」を引き算する。合成は engine.js とは別に書いた物（元は tools/par-mu2a/render.py）。音源は ffmpeg で解いた物を使う。
使い方：judge.py 録音.raw 記録.json   記録.json＝{"ev":[再生の記録], "vol":本編の曲の音量（0.4）, "until":ここまで見る（音の時計の秒。無ければ全部）, "from":ここから}
50ミリ秒ごとに、左右別・全部の高さで残りを見る。違う曲・二重の音・音飛び・大きさや入れ替えの長さの違いは、どこにあっても残りに出る。記録も一緒に間違えた時のために、曲の設定（tracks.py）とも照らし合わせる。"""
import json, subprocess, sys, tempfile, os
import numpy as np
from pathlib import Path
SR = 48000; H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.dont_write_bytecode = True; import tracks as TT; T = TT.tracks(); A = H.parents[1]/'previews/par-mu2b/audio'
def ref(i):
    c = Path(tempfile.gettempdir())/('mu2b-full-'+T[i]['sha'][:16]+'.f32')
    if not c.exists(): tmp = str(c)+f'.{os.getpid()}'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(A/T[i]['file']), '-f', 'f32le', '-ac', '2', '-ar', str(SR), tmp], check=True); os.replace(tmp, c)
    return np.memmap(c, np.float32, 'r').reshape(-1, 2)
# 要求書 §2 とマニフェストの数（tracks.py とは別に書いた物）。tracks.py が間違えた時、録音と合成の両方が同じに間違うのを防ぐ
NEED = {'A4R': (4, 84, -.5), 'B3': (3, 84, 0), 'Rr': (3, 84, 0), 'C4r': (3, 84, 0), 'F3': (3, 84, 0), 'N': (3, 82.2, 0)}; MIXES = {'E': -12, 'Rr': -10, 'F3': -11, 'B3': -11}
for k, (a, b, d) in NEED.items(): assert (T[k]['ls'], T[k]['le'], T[k]['db']) == (a, b, d), ('曲の設定が要求書と違う', k)
for k in T: assert T[k]['mix'] == MIXES.get(k, -12), ('大きさが決めた数と違う', k)
for k, d in {'D2': -2.9, 'E': -3.0, 'F2r': -2.9, 'C2c': -2.9}.items(): assert T[k]['db'] == d, k
gain = lambda i: 10**((T[i]['db']+T[i]['mix'])/20)
def ramp(t, f):
    a, d, u, v, c = f; x = np.clip((t-a)/max(d, 1e-9), 0, 1)
    if c != 'equal': return u+(v-u)*x
    q = np.arange(17)/16; y = u+(v-u)*np.sin(q*np.pi/2) if v >= u else v+(u-v)*np.sin((1-q)*np.pi/2); return np.interp(x, q, y)
def voices(ev):
    V = []; on = {}; book = None; odd = []
    for e in ev:
        if e['ev'] == '始める':
            g = gain(e['id']); t = T[e['id']]; v = dict(id=e['id'], at=e['at'], off=e['off'], end=None, f=[(e['at'], e['d'], 0, g, e['c'])], loop=(e['ls'], e['le']) if t['native'] else None); on[e['deck']] = v; V.append(v); book = None
            if t['native'] and not (0 <= t['le']-e['le'] <= .1001 and abs((t['ls']-e['ls'])-(t['le']-e['le'])) < 1e-6): odd.append([e['id'], 'くり返しの位置', e['ls'], e['le']])
        elif e['ev'] in ('消す', '短く消す') and e['deck'] in on: v = on[e['deck']]; v['f'].append((e['at'], e['d'], e['v'], 0, e.get('c', 'linear'))); v['end'] = e['at']+e['d']
        elif e['ev'] == '戻る' and e['deck'] in on: v = on[e['deck']]; v['f'].append((e['at'], e['d'], e['v'], gain(e['id']), e['c'])); v['end'] = None
        elif e['ev'] == 'くり返しの予約':
            book = e; p = T[e['id']]; q = on.get(1-e['deck']); room = max(.05, p['end']-p['le']-.01)
            if q and q['id'] == e['id']:
                want = dict(at=q['at']+p['le']-q['off'], f0=p['from'], fi=p['inn'], cut=min(p['out'], room), v0=gain(e['id'])); want['from'] = e['at']-p.get('pre', 0)
                odd += [[e['id'], k, e[k], '決めた値', round(w, 4)] for k, w in want.items() if abs(e[k]-w) > .004]
        elif e['ev'] == 'くり返し' and book and abs(book['at']-e['at']) < 1e-4:
            o = on[1-book['deck']]; o['f'].append((book['from'], book['cut'], book['v0'], 0, 'linear')); o['end'] = book['from']+book['cut']; v = dict(id=book['id'], at=book['at'], off=0, end=None, loop=None, f=[(book['at'], book['fi'], book['v0']*book['f0'], book['v0'], 'linear')]); on[book['deck']] = v; V.append(v); book = None
    return V, odd
def render(V, n, vol):
    m = np.zeros((n, 2))
    for v in V:
        R = ref(v['id']); a = max(0, int(np.ceil(v['at']*SR-1e-6))); b = min(n, int((v['end'] if v['end'] else 1e9)*SR))
        if not v['loop']: b = min(b, a+len(R)-int(v['off']*SR)-2)
        if b <= a: continue
        p = v['off']*SR+np.arange(a, b)-v['at']*SR
        if v['loop']: ls, le = v['loop'][0]*SR, v['loop'][1]*SR; p = np.where(p >= le, ls+(p-ls) % (le-ls), p)
        p = np.maximum(p, 0); k = np.floor(p).astype(np.int64); fr = (p-k)[:, None]; k = np.minimum(k, len(R)-2); s = R[k]*(1-fr)+R[k+1]*fr; t = np.arange(a, b)/SR; g = np.full(len(s), float(v['f'][0][2]))
        for f in v['f']: z = t >= f[0]; g[z] = ramp(t[z], f)
        m[a:b] += s*g[:, None]*vol
    return m
def main():
    x = np.fromfile(sys.argv[1], '<i2'); x = x[:len(x)//2*2].reshape(-1, 2)/32768.0; q = json.load(open(sys.argv[2])); V, odd = voices(q['ev']); vol = q.get('vol', .4); m = render(V, len(x), vol)
    e = np.convolve((m**2).sum(1)[::480], np.ones(200), 'valid'); c = int(e[:max(1, min(len(e), 4000))].argmax())*480; w = m[c:c+96000].mean(1); y = np.concatenate([np.zeros(24000), x.mean(1), np.zeros(200000)])[c:c+192000]
    N = 1 << 18; r = np.fft.irfft(np.fft.rfft(y, N)*np.conj(np.fft.rfft(w, N)), N)[:96000]; d = int(np.abs(r).argmax())-24000; i = d+24000; fr = 0.0
    if 0 < i < len(r)-1: u = r[i-1]-2*r[i]+r[i+1]; fr = float(np.clip(.5*(r[i-1]-r[i+1])/u, -.5, .5)) if u < 0 else 0.0  # 標本より細かいずれ
    if abs(fr) > .02: M = np.fft.rfft(m, axis=0); m = np.fft.irfft(M*np.exp(-2j*np.pi*np.fft.rfftfreq(len(m))*fr)[:, None], len(m), axis=0)
    y = np.zeros_like(m); a, b = max(0, -d), min(len(m), len(x)-d); y[a:b] = x[a+d:b+d]; B = 2400
    a = max(a, int(q.get('from', 0)*SR)); b = min(b, int(q.get('until', 1e9)*SR)); n = (b-a)//B; R = ((y[a:a+n*B]-m[a:a+n*B])**2).reshape(n, B, 2).mean(1); P = (m[a:a+n*B]**2).reshape(n, B, 2).mean(1)
    near = np.maximum.reduce([P, np.roll(P, 1, 0), np.roll(P, -1, 0)]); bad = (R > .003*near+10**-8.4).any(1); bad[:1] = False; bad[-4:] = False; t = a/SR+np.arange(n)*.05; ok = P.max(1) > 1e-8; db = lambda v: round(float(10*np.log10(v+1e-14)), 1)
    hit = [dict(t=round(float(t[i]), 2), 残り=db(R[i].max()), はず=db(P[i].max())) for i in np.where(bad)[0]]; gap = P.max(1) < 1e-8
    print(json.dumps(dict(sec=round(n*.05, 1), 声=len(V), 遅れ=round(d/SR, 4), 悪い所=len(hit), 例=hit[:4], 時刻=[h['t'] for h in hit[:60]], 決まりと違う=odd[:4], 残り中央=round(float(np.median(10*np.log10(R.max(1)[ok]/P.max(1)[ok]+1e-12))), 1) if ok.any() else None, 無音のはず=round(float(gap.mean()), 3), 山=db((y[a:b]**2).max()/1), 曲の大きさ=db(P[ok].mean()) if ok.any() else None), ensure_ascii=False))
if __name__ == '__main__': main()
