#!/usr/bin/env python3
"""CF-1-H-S：比較の動画。左＝前の版（CF-1-H）、右＝仕上げ。同じ敵・同じ入力・同じ時計。技ごとに、ふつうの速さ2回 → 4分の1の速さ。作り方は tools/par-cf1h/film.py と同じ（版の選び方と名前だけを替えて使う）。
使い方：python3 -B tools/par-cf1hs/film.py 比較版.html 出力.mp4 [--view=game|side] [--plain] [--foes=0|1|5]"""
from pathlib import Path
P = Path(__file__).resolve().parents[1]/'par-cf1h'/'film.py'; s = P.read_text(encoding='utf-8')
def r(a, b):
    global s; assert s.count(a) >= 1, a; s = s.replace(a, b)
r("who = [('old', '前の版（CF-1-F）'), ('new', '作り直し（CF-1-H）')]", "who = [('old', '前の版（CF-1-H）'), ('new', '仕上げ（CF-1-H-S）')]")
r("__cf1h.set({str(m != 'old').lower()})", "__cf1h.set(true,__HS.{'fix' if m == 'old' else 'new'})")
r("for rep in (1, 4):", "for rep in (1, 1, 4):")
i = s.index("NAME = {"); j = s.index("\n", i); s = s[:i]+"NAME = {'NH0': '強攻撃だけ（前へ跳んで振り下ろす）', 'Z→NH0': '通常3回 → 強攻撃（担ぎ上げて跳ぶ）'}"+s[j:]
exec(compile(s, str(P), 'exec'), {'__name__': '__main__', '__file__': str(P)})
