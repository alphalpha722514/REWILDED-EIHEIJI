#!/usr/bin/env python3
"""CF-1-H-S：跳躍の強攻撃の緩急の比較試遊版（previews/par-cf1hs/index.html）を作る。使い方：python3 -B tools/par-cf1hs/preview.py 出力.html
総監督が実機で検収した CF-1-H の版（224ef27 の HTML そのまま）に、緩急の表（table.js）を足し、切り替え画面を「仕上げ／前の版（CF-1-H）」に直し、保存のキーと名前を変える。**動きの部品（heavy.js・step.js）と CF-1-H の表・本編の処理は1文字も変えない**（最後に確かめる）。
保存：専用のキー eiheiji_parCF1HS_。はじめて開いた時に CF-1-H の版のセーブがあれば、写しを作って使う（元のセーブは読むだけ）。"""
import hashlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; R = HERE.parents[1]; SRC = R/'previews/par-cf1h/index.html'; src = SRC.read_text(encoding='utf-8'); CHOICE = 'A'  # 匿名評価で選ばれた案（腕と鉈だけ）
assert hashlib.sha256(SRC.read_bytes()).hexdigest().startswith('43c0bf56922875f9cbca'), '元が、総監督が検収した CF-1-H の版ではない'
rd = lambda f: (R/f).read_text(encoding='utf-8').rstrip().rstrip(';'); TABLE, SHARP = rd('tools/par-cf1h/table.js'), rd('tools/par-cf1hs/table.js')
E = []  # [元, 新しい物, 出てくる回数]
def ed(a, b, n=1): assert src.count(a) == n, (src.count(a), a[:80]); E.append((a, b))
# 1 表：CF-1-H の表の代わりに、仕上げの表を初めに入れる。__HS.ver()＝いま描いている跳躍が、どちらの表の物か（表示は、実際に描いた物から出す）
ed('__cf1h.set(true,'+TABLE+');\n', '__cf1h.set(true,'+TABLE+');\n'+'window.__HS={fix:__cf1h.tables()}; __HS.new=('+SHARP+')(__HS.fix).'+CHOICE+'; __HS.ver=()=>{ const T=__cf1h.hold()?.T; for(const v of [\'new\',\'fix\']) for(const k of [\'NH0\',\'NH0z\',\'NH0s\']) if(__HS[v][k]===T) return v; return null; }; __cf1h.set(true,__HS.new);\n')
# 2 切り替え画面
ed("HVN={new:'作り直し（CF-1-H の新しい強攻撃）',fix:'前の版（CF-1-F の強攻撃）'}", "HVN={new:'仕上げ（緩急をつけた跳躍）',fix:'前の版（CF-1-H の跳躍）'}")
ed("__cf1h.set(C.hv==='new'); last.NH=null;", "__cf1h.set(true,__HS[C.hv]); last.NH=null;")
ed("const hvNow=()=>__cf1h.on()?'new':'fix'", "const hvNow=()=>__cf1h.tables()===__HS.new?'new':'fix'")
ed("last.NH=__cf1h.last()?.id===x.id&&__cf1h.state()?.id===x.id?'new':'fix'; return r;", "{ if(x.id==='NH0') last.NH=__HS.ver(); } return r;")
ed("✓ 比較できます。強攻撃は ${HVN[hvNow()]}", "✓ 比較できます。跳躍の強攻撃は ${HVN[hvNow()]}"); ed("直前に出た強攻撃は ${last.NH?", "直前に出た跳躍は ${last.NH?")
ed("直前の強攻撃は「${HVN[last.NH].split('（')[0]}」", "直前の跳躍は「${HVN[last.NH].split('（')[0]}」"); ed("on?`強攻撃：${HVN[hvNow()].split('（')[0]}・沈みの直し：${kiNow()?'入':'切'}`", "on?`跳躍の強攻撃：${HVN[hvNow()].split('（')[0]}`")
ed("切り替え待ち → ${HVN[C.hv].split('（')[0]}・沈みの直し ${C.ki?'入':'切'}", "切り替え待ち → ${HVN[C.hv].split('（')[0]}"); ed("下の「作り直し」か「前の版」を押すと", "下の「仕上げ」か「前の版」を押すと")
ed("[['new','作り直し（新しい強攻撃）'],['fix','前の版（CF-1-F）']]", "[['new','仕上げ（緩急をつけた跳躍）'],['fix','前の版（CF-1-H）']]")
ed("group($('ar7Run'),'走りながらの第一段で、腰が沈む不具合の直し（KI-20R）','ki',[[true,'入（直した版）'],[false,'切（直す前）']]); const X=$('ar7Extra');", "const X=$('ar7Extra'); group(X,'走りながらの第一段で、腰が沈む不具合の直し（KI-20R。検収済み。切は確かめる時だけ）','ki',[[true,'入（直した版）'],[false,'切（直す前）']]);")
a = src.index("box.innerHTML='<div class=\"lbl\">強攻撃の作り直しの比較（採用前の研究版）</div>"); b = src.index('<div class="r" id="ar7Main"></div>', a); ed(src[a:b], "box.innerHTML='<div class=\"lbl\">跳躍の強攻撃の仕上げの比較（採用前の研究版）</div><div id=\"ar7Stat\" role=\"status\"></div><div class=\"now\">比べるのは、<b>前へ跳んで振り下ろす強攻撃の、振り下ろしの緩急</b>だけ。出し方は2つ：<b>①止まって強攻撃</b>（PC は右クリックか K、スマホは「強攻撃」） <b>②通常攻撃を3回 → 強攻撃</b>。跳ぶ高さ・足・着地・技の長さ・威力・当たり・スタミナ・音は、どちらを選んでも同じ。</div>")
a = src.index('<li>作り直し：鉈を、始めから終わりまで体の右手に持つ。'); b = src.index('<li>腰の沈みの直し（KI-20R）：', a); ed(src[a:b], '<li>仕上げ：鉈を頭の後ろに担いだ所でゆっくり溜めてから、短い間に振り抜く。体と足の動きは前の版と同じ。</li><li>光について：斬撃の光の設定（色・幅・消え方・時刻）は同じ。ただし、光は刃の通り道に沿って出るので、形は変わって見える（縦の三日月 → 左がとがった形）。</li><li>回避・反撃の後や、突進・回転の後に続けて押した強攻撃も、同じ跳躍なので変わる。</li><li>前の版：2026-01-02 に実機で検収した CF-1-H の版。</li><li>突進（通常攻撃1回の後）・回転（2回の後）・通常攻撃・歩き・走りは、どちらを選んでも同じ（検収で合格した版のまま）。</li>'.replace('2026-01-02', '2027-01-02'))
ed('強攻撃の作り直しの比較（猿1体・スズキなし）', '跳躍の強攻撃の仕上げの比較（猿1体・スズキなし）'); ed("v.textContent='強攻撃の作り直しの比較研究版 CF-1-H（採用前）'", "v.textContent='跳躍の強攻撃の仕上げの比較研究版 CF-1-H-S（採用前）'")
s = src
for x, y in E: s = s.replace(x, y)
# 3 名前と保存のキー
OLD, NEW, T0, T1 = 'eiheiji_parCF1H_', 'eiheiji_parCF1HS_', '強攻撃の作り直しの比較研究版（CF-1-H）', '跳躍の強攻撃の仕上げの比較研究版（CF-1-H-S）'; n = s.count(OLD); assert n > 5 and s.count(T0) >= 1; s = s.replace(OLD, NEW).replace(T0, T1)
i = s.index('<script>/* CF-1-F の版のセーブがあれば'); j = s.index('</script>\n', i)+10; was = s[i:j]
COPY = f"<script>/* CF-1-H の版のセーブがあれば、はじめの1回だけ写す（元は読むだけ） */(()=>{{ try{{ const a='{OLD}', b='{NEW}', L=localStorage; if(L.getItem(b+'save')||L.getItem(b+'from')||!L.getItem(a+'save')) return; for(const k of Object.keys(L)) if(k.startsWith(a)) L.setItem(b+k.slice(a.length),L.getItem(k)); L.setItem(b+'from','cf1h'); }}catch(e){{}} }})();</script>\n"
s = s[:i]+COPY+s[j:]
back = s.replace(COPY, was, 1).replace(T1, T0).replace(NEW, OLD)
for x, y in reversed(E): assert back.count(y) == 1, (back.count(y), y[:80]); back = back.replace(y, x)
assert back == src, '足した表と切り替え画面のほかが変わっている'
out = Path(sys.argv[1]); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(s, encoding='utf-8'); print(out, len(s), 'キー', n, '所', hashlib.sha256(out.read_bytes()).hexdigest()[:20])
