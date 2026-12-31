#!/usr/bin/env python3
"""つなぎ目の前後1秒の大きさ、短い区間の大きさ（ラウドネス）を、曲ごとに測る。使い方：seam.py 音源フォルダ"""
import os, re, subprocess, sys
import numpy as np
sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from tracks import tracks
T = tracks(os.path.join(H, 'manifest.json')); SR = 48000
db = lambda x: 10 * np.log10((x ** 2).mean() + 1e-12)
print('曲    つなぎ目(秒)  前の1秒   後の1秒   差      短い区間(3秒)のラウドネスの最大・最小  素材の差を掛けた後の統合')
for i, t in T.items():
    f = os.path.join(sys.argv[1], t['file']); r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', '2', '-ar', '48000', '-'], stdout=subprocess.PIPE, check=True).stdout; x = np.frombuffer(r, np.float32).reshape(-1, 2) * 10 ** (t['db'] / 20)
    k = int(t['le'] * SR); n = int(t['inn'] * SR); a = x[k - SR:k]; m = x[:SR].copy(); g = t['from'] + (1 - t['from']) * np.clip(np.arange(SR) / max(1, n), 0, 1); m *= g[:, None]; c = min(int(t['out'] * SR), len(x) - k, SR); m[:c] += x[k:k + c] * np.linspace(1, 0, c)[:, None]
    e = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', f"volume={t['db']}dB,ebur128=framelog=info", '-f', 'null', '-'], stderr=subprocess.PIPE, text=True).stderr; S = [float(v) for v in re.findall(r'S:\s*(-?[\d.]+)', e)][30:]; I = re.findall(r'I:\s*(-?[\d.]+) LUFS', e)[-1]
    print(f"{i:4s} {t['le']:8.3f}   {db(a):7.1f}  {db(m):7.1f}  {db(m) - db(a):+6.1f}dB   {max(S):6.1f} ・ {min(S):6.1f}   {I}")
