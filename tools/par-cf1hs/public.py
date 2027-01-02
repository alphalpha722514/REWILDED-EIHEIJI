#!/usr/bin/env python3
"""CF-1-H-S：**実際の公開 URL** を、本物の通信で開いて確かめる。中身は tools/par-cf1h/public.py と同じ（場面と表示の言葉だけを替えて使う）。使い方：python3 -B tools/par-cf1hs/public.py URL 出力フォルダ [plain,judge]"""
from pathlib import Path
H = Path(__file__).resolve(); P = H.parents[1]/'par-cf1h'/'public.py'; s = P.read_text(encoding='utf-8')
def r(a, b):
    global s; assert s.count(a) >= 1, a; s = s.replace(a, b)
r("(('hv_fix', '前の版'), ('hv_new', '作り直し'), ('ki_false', '沈みの直し 切'), ('ki_true', '沈みの直し 入'))", "(('hv_fix', '前の版'), ('hv_new', '仕上げ'))")
r("split('直前に出た強攻撃は ')", "split('直前に出た跳躍は ')"); r("('run', G.run, K.PC), ", "")
exec(compile(s, str(P), 'exec'), {'__name__': '__main__', '__file__': str(H)})
