#!/usr/bin/env python3
"""AR-7-F：第三段の比較研究版の修正版（previews/par-n3-ar7f/index.html）を作る。
使い方：python3 -B tools/par-ar7f/preview.py previews/par-n3-ar7/index.html 出力.html
AR-7 の版（公開した物そのまま）から、切り替え画面の部分（AR-7 の PANEL）だけを panel.js に差し替え、保存のキーと名前を変える。**動きの表・部品・本編の処理は1文字も変えない**（最後に確かめる）。
保存：専用のキー eiheiji_parN3ar7f_。はじめて開いた時に AR-7 の版のセーブがあれば、写しを作って使う（元のセーブは読むだけ。消さない・書かない）。"""
import hashlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; src = Path(sys.argv[1]).read_text(encoding='utf-8'); out = Path(sys.argv[2])
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest().startswith('ceff13734704e2c648a8'), '元が、公開した AR-7 の版ではない'
a = src.index('\n// 第三段の比較研究版（AR-7）の切り替え。'); b = src.index('// タイトル\nconst hasSave=', a); old = src[a:b]; assert old.count('(function n3(){') == 1 and old.rstrip().endswith('})();')
s = src[:a]+'\n'+(HERE/'panel.js').read_text(encoding='utf-8')+src[b:]
OLD, NEW = 'eiheiji_parN3ar7_', 'eiheiji_parN3ar7f_'; n = s.count(OLD); assert n > 5; s = s.replace(OLD, NEW)
assert s.count('第三段攻撃の比較研究版（AR-7）') >= 1; s = s.replace('第三段攻撃の比較研究版（AR-7）', '第三段攻撃の比較研究版（AR-7-F）')
COPY = f"<script>/* AR-7 の版のセーブがあれば、はじめの1回だけ写す（元は読むだけ） */(()=>{{ try{{ const a='{OLD}', b='{NEW}', L=localStorage; if(L.getItem(b+'save')||L.getItem(b+'from')||!L.getItem(a+'save')) return; for(const k of Object.keys(L)) if(k.startsWith(a)) L.setItem(b+k.slice(a.length),L.getItem(k)); L.setItem(b+'from','ar7'); }}catch(e){{}} }})();</script>\n"
HEAD = '<meta name="robots" content="noindex"><script>\n(() => {\n  const allowed = new Set('; assert s.count(HEAD) == 1; i = s.index(HEAD)  # 専用のキー以外を読み書きさせない保護（試遊版の先頭にある）より前に、1回だけ写す
s = s[:i]+COPY+s[i:]
# 差し替えた所のほかは、元と同じか
back = s.replace(COPY, '', 1).replace('第三段攻撃の比較研究版（AR-7-F）', '第三段攻撃の比較研究版（AR-7）').replace(NEW, OLD).replace('\n'+(HERE/'panel.js').read_text(encoding='utf-8'), old, 1); assert back == src, '切り替え画面のほかが変わっている'
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(s, encoding='utf-8'); print(out, len(s), 'キー', n, '所', hashlib.sha256(out.read_bytes()).hexdigest()[:20])
