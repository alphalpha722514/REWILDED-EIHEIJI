#!/usr/bin/env python3
"""CF-1-H-S：回帰テスト用に、CF-1-H の回帰用の index.html（tools/par-cf1h/build.py）へ、跳躍の緩急の表（案A）を足す。リポジトリの index.html・previews には書かない。使い方：python3 tools/par-cf1hs/build.py 出力.html [--default0]"""
import subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; out = Path(sys.argv[1]).resolve(); assert R not in out.parents, 'リポジトリの中には書かない'
subprocess.run([sys.executable, '-B', str(R/'tools/par-cf1h/build.py'), str(out), *sys.argv[2:]], check=True)
s = out.read_text(encoding='utf-8'); rd = lambda f: (R/f).read_text(encoding='utf-8').rstrip().rstrip(';'); a = '__cf1h.set(true,'+rd('tools/par-cf1h/table.js')+');\n'; assert s.count(a) == 1
s = s.replace(a, a+'window.__HS={fix:__cf1h.tables()};__HS.new=('+rd('tools/par-cf1hs/table.js')+')(__HS.fix).A;__cf1h.set(true,__HS.new);\n'); out.write_text(s, encoding='utf-8'); print(out, len(s))
