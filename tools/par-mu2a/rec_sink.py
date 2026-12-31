#!/usr/bin/env python3
"""ブラウザーが音の装置へ出した音を、実時間の速さで受け取ってファイルへ書く（検査用）。
ALSA の file プラグインから標準入力で受け取る。速さを実時間に合わせることで、ブラウザーの音の時計も実時間で進む。
使い方：rec_sink.py 出力.raw  （S16_LE・2ch・48kHz）"""
import fcntl, os, sys, time
RATE = 48000 * 4
CH = 1920  # 10ms
try:
    fcntl.fcntl(0, 1031, 8192)  # F_SETPIPE_SZ：先に進みすぎないよう、管を短くする
except OSError:
    pass
out = open(sys.argv[1], 'wb', buffering=0)
t0 = None
n = 0
while True:
    b = os.read(0, CH)
    if not b:
        break
    now = time.monotonic()
    if t0 is None:
        t0 = now
        open(sys.argv[1] + '.t0', 'w').write(repr(time.time()))
    out.write(b)
    n += len(b)
    d = t0 + n / RATE - now
    if d > 0:
        time.sleep(d)
    elif d < -0.2:      # 送り手が止まっていた時間は、無音として埋めずに、時計だけ合わせる（止まった事は記録する）
        open(sys.argv[1] + '.gaps', 'a').write('%.3f %.3f\n' % (n / RATE, -d))
        t0 = now - n / RATE
