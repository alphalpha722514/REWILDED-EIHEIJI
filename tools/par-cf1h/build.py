#!/usr/bin/env python3
"""CF-1-H：回帰テスト用に、CF-1-F の回帰用の index.html（tools/par-cf1f/build.py）へ、今回の部品（KI-20R の step.js・強攻撃の heavy.js と table.js）を足す。リポジトリの index.html・previews には書かない。
使い方：python3 tools/par-cf1h/build.py 出力.html [--default0]"""
import subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; out = Path(sys.argv[1]).resolve(); assert R not in out.parents, 'リポジトリの中には書かない'
subprocess.run([sys.executable, '-B', str(R/'tools/par-cf1f/build.py'), str(out), *sys.argv[2:]], check=True)
s = out.read_text(encoding='utf-8'); rd = lambda f: (R/f).read_text(encoding='utf-8'); b = 'requestAnimationFrame(frame);\n\n})();\n\n</script>'; assert s.count(b) == 1  # いちばん外側
s = s.replace(b, rd('tools/par-ki20r/step.js')+rd('tools/par-cf1h/heavy.js')+"__cf1f.set('fix',{run:true});__ki20.set('B');__cf1h.set(true,"+rd('tools/par-cf1h/table.js').rstrip().rstrip(';')+');\n'+b); out.write_text(s, encoding='utf-8'); print(out, len(s))
