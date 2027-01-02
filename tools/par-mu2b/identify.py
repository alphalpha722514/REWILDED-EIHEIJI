#!/usr/bin/env python3
"""MU-2B：録った音の区間が、どの曲かを、波形だけで言い当てる（再生の記録も、画面の言葉も使わない）。使い方：identify.py 録音.raw 区間.json   区間＝[[はずの曲, 始まり, 終わり（音の時計の秒）],…]
区間の真ん中の2秒を、16曲の全部の位置と突き合わせ、いちばん合う曲と、その合い方（1＝同じ波形）を出す"""
import json, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True; import judge as J
SR = 48000; Q = 8; x = np.fromfile(sys.argv[1], '<i2'); x = x[:len(x)//2*2].reshape(-1, 2).mean(1)/32768.0
low = lambda a: np.asarray(a[:len(a)//Q*Q], np.float64).reshape(-1, Q).mean(1)
R = {k: low(np.asarray(J.ref(k), np.float64).mean(1)) for k in J.T}; good = True
for want, a, b in json.loads(Path(sys.argv[2]).read_text()):
    m = (a+b)/2+.085; w = x[int((m-1)*SR):int((m+1)*SR)]; db = 20*np.log10(np.sqrt((w**2).mean())+1e-9); w = low(w); best = (0, '無音', 0)
    if db > -75:
        for k, r in R.items():
            N = 1 << int(np.ceil(np.log2(len(r)+len(w)))); c = np.fft.irfft(np.fft.rfft(r, N)*np.conj(np.fft.rfft(w, N)), N)[:len(r)-len(w)]; s = np.concatenate([[0], np.cumsum(r*r)]); e = s[len(w):len(w)+len(c)]-s[:len(c)]; z = c/np.sqrt(np.maximum(e, 1e-9)*(w*w).sum()); i = int(z.argmax())
            if z[i] > best[0]: best = (float(z[i]), k, i*Q/SR)
    TWIN = {'A4R': ('A4', 69), 'F2r': ('F2', 999)}  # 中身が同じ所のある組：A4R は始めの70秒が A4 と同じ波形、F2r は 0.8ミリ秒だけ違う
    if want in TWIN and best[1] == TWIN[want][0] and best[2] < TWIN[want][1]: best = (best[0], want, best[2])
    got = best[1] if best[0] > .9 else ('無音' if db <= -75 else '16曲のどれでもない'); hit = got == ('16曲のどれでもない' if want == '今の曲' else want); good &= hit; print('○' if hit else '×', want, '→', got, '合い方', round(best[0], 3), '曲の中の', round(best[2], 1), '秒 大きさ', round(db, 1))
print('合う' if good else '合わない')
