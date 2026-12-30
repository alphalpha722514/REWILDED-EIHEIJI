#!/usr/bin/env python3
"""CF-1-F：回帰テスト用に、今回の部品（強攻撃の復元 heavy.js・命中の感じ C の cf1.js）を、AR-7 の研究版（第二段 D・第三段 Z）に足した index.html を作る。リポジトリの index.html・previews には書かない。
使い方：python3 tools/par-cf1f/build.py 出力.html [--default0]　（tools/par-ar7/build.py と同じ作り方。--default0＝第二段の既定は本編のまま）"""
import subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; out = Path(sys.argv[1]).resolve(); assert R not in out.parents, 'リポジトリの中には書かない'
subprocess.run([sys.executable, '-B', str(R/'tools/par-ar7/build.py'), str(out), str(R/'docs/par/ar7/Z.table.json.gz'), *sys.argv[2:]], check=True)
s = out.read_text(encoding='utf-8'); rd = lambda f: (R/f).read_text(encoding='utf-8')
a = '/* AR-7 の隔離した研究版。本編ではない */\n'; assert s.count(a) == 1  # 強攻撃の部品は、比較研究版と同じく、AR-7 の部品より内側
s = s.replace(a, a+rd('tools/par-cf1f/heavy.js')+"{ const A0=animatePlayer; animatePlayer=(...x)=>__cf1f.draw('nata2',()=>A0(...x)); }\n")
b = 'requestAnimationFrame(frame);\n\n})();\n\n</script>'; assert s.count(b) == 1  # 命中の感じの部品は、いちばん外側
s = s.replace(b, rd('tools/par-cf1/cf1.js')+"__cf1.set('C');\n"+b); out.write_text(s, encoding='utf-8'); print(out, len(s))
