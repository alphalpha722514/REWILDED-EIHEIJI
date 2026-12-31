#!/usr/bin/env python3
"""くり返した時に、頭の一打が小節の並びに乗るか。使い方：beat.py 音源フォルダ
頭の打音（0.25秒）の波形を、曲の中の小節の頭と突き合わせ、「頭は、ほかの小節より何ミリ秒遅れて入るか」を測る（D2 のように同じ音が並ぶ曲）。
打音が毎回少し違う曲（E・F2・G）は、音の立ち上がりの位置どうしを比べる。どちらも、今の設定（tracks.py の le）で残るずれを出す。"""
import os, subprocess, sys
import numpy as np
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from tracks import tracks
T = tracks(os.path.join(H, 'manifest.json')); SR = 48000
def flux(m):
    N, h = 512, 48; k = (len(m) - N) // h; S = np.abs(np.fft.rfft(m[np.arange(N)[None] + h * np.arange(k)[:, None]] * np.hanning(N), axis=1)); L = np.log1p(300 * S); return np.maximum(0, L[4:] - L[:-4]).sum(1), (np.arange(k - 4) + 4) * h / SR + N / 2 / SR
for i, bpm, n in (('D2', 76, 22), ('E', 112, 24), ('F2', 86, 25), ('G', 74, 25), ('C3', 78, 27)):
    b = 240 / bpm; r = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(sys.argv[1], T[i]['file']), '-f', 'f32le', '-ac', '1', '-ar', '48000', '-'], stdout=subprocess.PIPE, check=True).stdout; x = np.frombuffer(r, np.float32).astype(np.float64); t = x[:12000]; w = []
    for k in range(1, n):
        c = int(k * b * SR); s = x[c - 4800:c + 4800 + len(t)]; q = np.correlate(s, t, 'valid'); cs = np.concatenate([[0], np.cumsum(s ** 2)]); q = q / (np.sqrt((cs[len(t):] - cs[:-len(t)]) * (t ** 2).sum()) + 1e-12); j = int(q.argmax())
        if q[j] > 0.8: w.append((j - 4800) / 48)
    f, tt = flux(x); on = [];
    for k in range(n):
        s = (tt > k * b - .09) & (tt < k * b + .09); on.append((tt[s][np.argmax(f[s])] - k * b) * 1000)
    late = on[0] - np.median(on[1:]); cut = (n * b - T[i]['le']) * 1000
    print(f"{i:3s} 小節 {b:.4f}秒×{n}　波形：頭の遅れ {-np.median(w):.1f}ms（一致度0.8以上の{len(w)}小節）" if w else f"{i:3s} 小節 {b:.4f}秒×{n}　波形：同じ打音なし", f"　立ち上がり：{late:.1f}ms（ほかの小節のばらつき {np.percentile(on[1:],75)-np.percentile(on[1:],25):.0f}ms）　今の設定で引いた長さ {cut:.1f}ms → 残り 波形 {(-np.median(w) - cut) if w else float('nan'):+.1f}ms・立ち上がり {late - cut:+.1f}ms")
