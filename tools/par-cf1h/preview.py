#!/usr/bin/env python3
"""CF-1-H：強攻撃の作り直しと、腰の沈みの直し（KI-20R）の比較研究版（previews/par-cf1h/index.html）を作る。
使い方：python3 -B tools/par-cf1h/preview.py 出力.html
総監督が実機で検収した CF-1-F の版（7d6abd2 の HTML そのまま）に、step.js（KI-20R）・heavy.js・table.js（CF-1-H）を足し、切り替え画面を panel.js に差し替え、保存のキーと名前を変える。**動きの表・部品・本編の処理は1文字も変えない**（最後に確かめる）。
保存：専用のキー eiheiji_parCF1H_。はじめて開いた時に CF-1-F の版のセーブがあれば、写しを作って使う（元のセーブは読むだけ）。"""
import hashlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; R = HERE.parents[1]; SRC = R/'previews/par-cf1f/index.html'; src = SRC.read_text(encoding='utf-8'); out = Path(sys.argv[1]); rd = lambda f: (R/f).read_text(encoding='utf-8')
assert hashlib.sha256(SRC.read_bytes()).hexdigest().startswith('c143c787d08fbfd490a7852d'), '元が、総監督が検収した CF-1-F の版ではない'
OLD_KEY, T_OLD = 'eiheiji_parCF1F_', '強攻撃の復元の比較研究版（CF-1-F）'
a = src.index('// 強攻撃の復元の比較研究版（CF-1-F）の切り替え。'); b = src.index('// タイトル\nconst hasSave=', a); old = src[a:b]; assert old.count('(function cf1fp(){') == 1 and old.rstrip().endswith('})();')
new = rd('tools/par-cf1h/panel.js'); new = new.rstrip('\n')+'\n'+old[len(old.rstrip('\n')):]; s = src[:a]+new+src[b:]
# 動きの部品は、AR-7・CF-1 の部品より後（いちばん外側）に足す。前に置くと、AR-7 の「旧い技へのつなぎ」が新しい強攻撃の姿を上書きする（試作の時に、絵を見て気付いた）
END = 'requestAnimationFrame(frame);\n\n})();\n\n</script>'; assert s.count(END) == 1; PARTS = rd('tools/par-ki20r/step.js')+rd('tools/par-cf1h/heavy.js')+'__cf1h.set(true,'+rd('tools/par-cf1h/table.js').rstrip().rstrip(';')+');\n'; assert OLD_KEY not in PARTS and T_OLD not in PARTS; s = s.replace(END, PARTS+END)
OLD, NEW = OLD_KEY, 'eiheiji_parCF1H_'; n = s.count(OLD); assert n > 5; s = s.replace(OLD, NEW)
T0, T1 = T_OLD, '強攻撃の作り直しの比較研究版（CF-1-H）'; assert s.count(T0) >= 1; s = s.replace(T0, T1)
i = s.index("<script>/* CF-1 の版のセーブがあれば"); j = s.index('</script>\n', i)+10; was = s[i:j]
COPY = f"<script>/* CF-1-F の版のセーブがあれば、はじめの1回だけ写す（元は読むだけ） */(()=>{{ try{{ const a='{OLD}', b='{NEW}', L=localStorage; if(L.getItem(b+'save')||L.getItem(b+'from')||!L.getItem(a+'save')) return; for(const k of Object.keys(L)) if(k.startsWith(a)) L.setItem(b+k.slice(a.length),L.getItem(k)); L.setItem(b+'from','cf1f'); }}catch(e){{}} }})();</script>\n"
s = s[:i]+COPY+s[j:]
back = s.replace(PARTS+END, END, 1).replace(COPY, was, 1).replace(new.replace(OLD, NEW).replace(T0, T1), old.replace(OLD, NEW).replace(T0, T1), 1).replace(T1, T0).replace(NEW, OLD); assert back == src, '切り替え画面と足した部品のほかが変わっている'
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(s, encoding='utf-8'); print(out, len(s), 'キー', n, '所', hashlib.sha256(out.read_bytes()).hexdigest()[:20])
