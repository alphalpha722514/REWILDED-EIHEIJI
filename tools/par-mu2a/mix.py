#!/usr/bin/env python3
"""曲の入れ替えを、実際の波形で混ぜて比べる（等電力・線形・順に入れ替える）。
使い方：mix.py 音源フォルダ
場面の切り替えで起きる組み合わせごとに、前の曲の位置を12か所変えて、混ぜた時の最大値・短い区間の大きさの山と谷・調のぶつかりを測る。"""
import json, os, subprocess, sys
import numpy as np
sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from tracks import tracks
T = tracks(os.path.join(HERE, 'manifest.json')); SR = 48000; X = {}
def x(i):
    if i not in X:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(sys.argv[1], T[i]['file']), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], stdout=subprocess.PIPE, check=True).stdout; X[i] = np.frombuffer(r, np.float32).reshape(-1, 2) * 10 ** (T[i]['db'] / 20)
    return X[i]
def ramp(n, d, c, up):
    t = np.clip(np.arange(n) / SR / d, 0, 1); t = t if up else 1 - t; return (np.sin(t * np.pi / 2) if c == 'equal' else t)[:, None]
def rms(s, w=0.4, h=0.1):
    p = np.concatenate([[0], np.cumsum((s ** 2).mean(1))]); a = np.arange(0, len(s) - int(w * SR), int(h * SR)); return 10 * np.log10((p[a + int(w * SR)] - p[a]) / (w * SR) + 1e-12)
def chroma(s):
    m = s.mean(1); f = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2; q = np.fft.rfftfreq(len(m), 1 / SR); k = (q > 80) & (q < 1500); pc = np.round(12 * np.log2(q[k] / 440) + 69).astype(int) % 12; c = np.zeros(12); np.add.at(c, pc, f[k]); return c / (c.sum() + 1e-12)
def clash(a, b):   # 半音でぶつかる力の割合（0〜1）
    return float(sum(a[i] * (b[(i + 1) % 12] + b[(i - 1) % 12]) for i in range(12)))
PAIR = [('A4', 'C2c', 1.4, 1.2), ('C2c', 'D2', 1.5, 1.2), ('D2', 'E', .6, .35), ('C2c', 'E', .6, .35), ('F2', 'E', .6, .35), ('E', 'D2', 1.4, 1.5), ('E', 'C2c', 1.4, 1.5), ('E', 'F2', 1.4, 1.5), ('C2c', 'B2c', 2, 2), ('C2c', 'C3', 2, 2), ('C2c', 'F2', 2, 2), ('C2c', 'A4', 1, .8), ('D2', 'F2', 2, 2)]
out = []
print('組み合わせ     方法   最大(dBFS)  山(大きい方の曲より何dB上)  谷(小さい方の曲より何dB下)  半音のぶつかり')
for a, b, o, i in PAIR:
    for c in ('equal', 'linear', 'seq'):
        P, U, V, K = [], [], [], []
        for k in range(12):
            s = int((3 + (T[a]['le'] - 10) * k / 12) * SR); n = int((max(o, i) + 3) * SR); A = x(a)[s:s + n]; B = np.zeros((n, 2)); lead = 0.5; L = int(lead * SR); off = 0 if c != 'seq' else int(min(o, .8) * .85 * SR); O = min(o, .8) if c == 'seq' else o; cc = 'linear' if c == 'seq' else c
            ga = np.ones((n, 1)); ga[L:] = ramp(n - L, O, cc, False); st = L + off; B[st:] = x(b)[:n - st]; gb = np.zeros((n, 1)); gb[st:] = ramp(n - st, i, cc, True); m = A * ga + B * gb
            P.append(np.abs(m).max()); ra, rb, r = rms(A), rms(B[st:]), rms(m); e = int((lead + max(O, off / SR + i)) / .1); top = max(ra[:e].max(), rb[:e].max()); U.append(r[:e].max() - top); V.append(r[:e].min() - min(ra[:e].min(), rb[int(.3 / .1):max(int(.3 / .1) + 1, e)].min())); K.append(clash(chroma(A[L:L + int(O * SR)]), chroma(x(b)[:int(i * SR)])))
        q = dict(pair=a + '→' + b, how=c, peak=round(20 * np.log10(max(P)), 1), up=round(float(max(U)), 1), upMid=round(float(np.median(U)), 1), down=round(float(min(V)), 1), clash=round(float(np.mean(K)), 2)); out.append(q); print(f"{q['pair']:10s} {c:7s} {q['peak']:6.1f}   {q['up']:5.1f}（中央 {q['upMid']:4.1f}）   {q['down']:6.1f}   {q['clash'] if c == 'equal' else ''}")
if len(sys.argv) > 2: json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
