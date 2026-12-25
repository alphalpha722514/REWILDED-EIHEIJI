#!/usr/bin/env python3
"""AR-7：隔離した研究版の HTML を作る（本編の写し＋第二段 D＋第三段の候補＋入口・出口・KI-15 の処理）。リポジトリの index.html・previews には書かない。使い方：python3 tools/par-ar7/build.py 出力.html 表.json.gz [--default0]（--default0＝第二段の既定は本編のまま。D を選んだ時だけ新しい第三段が動く。回帰用）。もとの使い方：python3 tools/par-ar7/build.py 出力.html 表.json.gz [--off]（--off＝研究の処理を何も入れない写し）"""
import gzip, json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; out = Path(sys.argv[1]).resolve(); assert R not in out.parents, 'リポジトリの中には書かない'
s = (R/'index.html').read_text(encoding='utf-8'); end = 'requestAnimationFrame(frame);\n\n})();\n\n</script>'; assert s.count(end) == 1  # 本体は閉じた範囲（即時関数）の中なので、その末尾へ差し込む
if '--off' not in sys.argv:
    t = json.dumps(json.loads(gzip.decompress(Path(sys.argv[2]).read_bytes())), separators=(',', ':')); base = json.dumps(json.loads((R/'tools/par-n3/poses.json').read_text())['baseline'])
    js = '\n'.join((R/f'tools/par-ar7/{f}.js').read_text(encoding='utf-8') for f in ('api', 'ki15', 'ki18', 'ki19', 'live', 'next', 'fx', 'switch'))
    if '--y' in sys.argv: ty = json.dumps(json.loads(gzip.decompress(Path(sys.argv[sys.argv.index('--y')+1]).read_bytes())), separators=(',', ':')); js += f'\nwindow.__ar7Y={ty};'  # 比較研究版だけ：Y の表も入れる
    s = s.replace(end, '/* AR-7 の隔離した研究版。本編ではない */\n'+js+f"\n{'' if "--default0" in sys.argv else f"Object.assign(PAR_N2,{base});"}\nwindow.__ar7Z={t}; window.__ar7Opt={{hand:{{torso:.12,arm:.1,head:.08,free:.12}},ki15:'ar6',ki18:'fix',next:'all'}}; __ar7Live.set(window.__ar7Z,window.__ar7Opt);\n"+end)
out.write_text(s, encoding='utf-8'); print(out, len(s))
