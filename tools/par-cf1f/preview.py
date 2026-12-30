#!/usr/bin/env python3
"""CF-1-F：強攻撃の復元の比較研究版（previews/par-cf1f/index.html）を作る。
使い方：python3 -B tools/par-cf1f/preview.py previews/par-cf1/index.html 出力.html
総監督が実機で検収した CF-1 の版（cc685d6 の HTML そのまま）から、切り替え画面の部分だけを、heavy.js（強攻撃を戻す部品）と panel.js（切り替え画面）に差し替え、保存のキーと名前を変える。**動きの表・部品・本編の処理は1文字も変えない**（最後に確かめる）。
保存：専用のキー eiheiji_parCF1F_。はじめて開いた時に CF-1 の版のセーブがあれば、写しを作って使う（元のセーブは読むだけ）。"""
import hashlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; src = Path(sys.argv[1]).read_text(encoding='utf-8'); out = Path(sys.argv[2])
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest().startswith('98de6c5b7415f7dcd1bd'), '元が、総監督が検収した CF-1 の版ではない'
a = src.index('\n// 命中の感じの比較研究版（CF-1）の切り替え。'); b = src.index('// タイトル\nconst hasSave=', a); old = src[a:b]; assert old.count('(function cf1p(){') == 1 and old.rstrip().endswith('})();')
new = '\n'+(HERE/'heavy.js').read_text(encoding='utf-8')+(HERE/'panel.js').read_text(encoding='utf-8'); s = src[:a]+new+src[b:]
OLD, NEW = 'eiheiji_parCF1_', 'eiheiji_parCF1F_'; n = s.count(OLD); assert n > 5; s = s.replace(OLD, NEW)
T0, T1 = '命中の感じの比較研究版（CF-1）', '強攻撃の復元の比較研究版（CF-1-F）'; assert s.count(T0) >= 1; s = s.replace(T0, T1)
i = s.index("<script>/* AR-7-F の版のセーブがあれば"); j = s.index('</script>\n', i)+10; was = s[i:j]  # CF-1 の版にある、AR-7-F からの写しの1行を、CF-1 からの写しに替える
COPY = f"<script>/* CF-1 の版のセーブがあれば、はじめの1回だけ写す（元は読むだけ） */(()=>{{ try{{ const a='{OLD}', b='{NEW}', L=localStorage; if(L.getItem(b+'save')||L.getItem(b+'from')||!L.getItem(a+'save')) return; for(const k of Object.keys(L)) if(k.startsWith(a)) L.setItem(b+k.slice(a.length),L.getItem(k)); L.setItem(b+'from','cf1'); }}catch(e){{}} }})();</script>\n"
s = s[:i]+COPY+s[j:]
back = s.replace(COPY, was, 1).replace(T1, T0).replace(NEW, OLD).replace(new.replace(NEW, OLD).replace(T1, T0), old, 1); assert back == src, '切り替え画面のほかが変わっている'
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(s, encoding='utf-8'); print(out, len(s), 'キー', n, '所', hashlib.sha256(out.read_bytes()).hexdigest()[:20])
