#!/usr/bin/env python3
"""CF-1：命中の感じの比較研究版（previews/par-cf1/index.html）を作る。
使い方：python3 -B tools/par-cf1/preview.py previews/par-n3-ar7f/index.html 出力.html
総監督が実機で検収した AR-7-F の版（6dff193 の HTML そのまま）から、切り替え画面の部分だけを、cf1.js（比べる部品）と panel.js（切り替え画面）に差し替え、保存のキーと名前を変える。**動きの表・部品・本編の処理は1文字も変えない**（最後に確かめる）。
保存：専用のキー eiheiji_parCF1_。はじめて開いた時に AR-7-F の版のセーブがあれば、写しを作って使う（元のセーブは読むだけ）。"""
import hashlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; src = Path(sys.argv[1]).read_text(encoding='utf-8'); out = Path(sys.argv[2])
assert hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest().startswith('08e892a19483346a0960'), '元が、総監督が検収した AR-7-F の版ではない'
a = src.index('\n// 第三段の比較研究版（AR-7-F）の切り替え。'); b = src.index('// タイトル\nconst hasSave=', a); old = src[a:b]; assert old.count('(function n3f(){') == 1 and old.rstrip().endswith('})();')
new = '\n'+(HERE/'panel.js').read_text(encoding='utf-8'); s = src[:a]+new+src[b:]
PART = (HERE/'cf1.js').read_text(encoding='utf-8'); LOOP = '\nrequestAnimationFrame(frame);\n'; assert s.count(LOOP) == 1; s = s.replace(LOOP, '\n'+PART+LOOP.lstrip('\n'))  # 部品は、AR-7 の部品（fx.js など）より後に置く。先に置くと、第三段の演出が「改良」の時に、fx.js が外側を包んで、音の調整が届かなかった（独立審査の指摘）
OLD, NEW = 'eiheiji_parN3ar7f_', 'eiheiji_parCF1_'; n = s.count(OLD); assert n > 5; s = s.replace(OLD, NEW)
T0, T1 = '第三段攻撃の比較研究版（AR-7-F）', '命中の感じの比較研究版（CF-1）'; assert s.count(T0) >= 1; s = s.replace(T0, T1)
i = s.index("<script>/* AR-7 の版のセーブがあれば"); j = s.index('</script>\n', i)+10; was = s[i:j]  # AR-7-F の版にある、AR-7 からの写しの1行を、AR-7-F からの写しに替える
COPY = f"<script>/* AR-7-F の版のセーブがあれば、はじめの1回だけ写す（元は読むだけ） */(()=>{{ try{{ const a='{OLD}', b='{NEW}', L=localStorage; if(L.getItem(b+'save')||L.getItem(b+'from')||!L.getItem(a+'save')) return; for(const k of Object.keys(L)) if(k.startsWith(a)) L.setItem(b+k.slice(a.length),L.getItem(k)); L.setItem(b+'from','ar7f'); }}catch(e){{}} }})();</script>\n"
s = s[:i]+COPY+s[j:]
back = s.replace('\n'+PART+LOOP.lstrip('\n'), LOOP, 1).replace(COPY, was, 1).replace(T1, T0).replace(NEW, OLD).replace(new.replace(NEW, OLD).replace(T1, T0), old, 1); assert back == src, '切り替え画面のほかが変わっている'
out.parent.mkdir(parents=True, exist_ok=True); out.write_text(s, encoding='utf-8'); print(out, len(s), 'キー', n, '所', hashlib.sha256(out.read_bytes()).hexdigest()[:20])
