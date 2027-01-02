#!/usr/bin/env python3
"""MU-2B：場面の音楽の比較研究版（previews/par-mu2b/index.html）を作る。使い方：python3 -B tools/par-mu2b/preview.py 出力.html [音源のフォルダ]
基準は、総監督が実機で検収して採用した CF-1-H-S の版（3e1e033 の HTML そのまま）。足すのは、曲の部品（engine.js・director.js・facts.js・panel.js）と曲の設定だけ。**動き・戦い・効果音・環境音・今のゲームの曲の処理は1文字も変えない**（最後に、足した所を外すと基準版に戻る事を確かめる）。
保存：専用のキー eiheiji_parMU2B_。はじめて開いた時に CF-1-H-S の版のセーブがあれば、写しを作って使う（元のセーブは読むだけ）。"""
import hashlib, json, re, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; R = HERE.parents[1]; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
import tracks as T
SRC = R/'previews/par-cf1hs/index.html'; raw = SRC.read_bytes(); src = raw.decode('utf-8'); sha = lambda b: hashlib.sha256(b).hexdigest()
assert sha(raw).startswith('b876f606a7009e4d2879'), '元が、総監督が採用した CF-1-H-S の版ではない'
tr = T.tracks(); A = R/'previews/par-mu2b/audio'; A.mkdir(parents=True, exist_ok=True); give = Path(sys.argv[2]) if len(sys.argv) > 2 else None
for t in tr.values():
    f = A/t['file']
    if give and not f.exists(): assert sha((give/t['file']).read_bytes()) == t['sha'], t['id']; shutil.copyfile(give/t['file'], f)
    b = f.read_bytes(); assert sha(b) == t['sha'] and len(b) == t['bytes'], ('曲の中身が違う', t['id'])
assert sorted(p.name for p in A.iterdir()) == sorted(t['file'] for t in tr.values())
js = lambda f: re.sub(r"\nif\(typeof module!=='undefined'\).*\n?$", '\n', (HERE/f).read_text(encoding='utf-8'))
ADD = '\n// ===== MU-2B（ここから。tools/par-mu2b/preview.py が足した） =====\nconst MU2B_DATA='+json.dumps(dict(base='audio/', tracks=tr), ensure_ascii=False, separators=(',', ':'))+';\n'+''.join(js(f) for f in ('engine.js', 'director.js', 'facts.js', 'panel.js'))+'// ===== MU-2B（ここまで） =====\n'
assert '</script' not in ADD
k = '\n(function cf1hp(){'; assert src.count(k) == 1; i = src.index(k)+1; end = src.index('\n})();\n', i) if '\n})();\n' in src[i:i+60000] else src.index('apply(); show(); })();\n', i)+len('apply(); show(); })();')
s = src[:end]+ADD+src[end:]
OLD, NEW, T0, T1 = 'eiheiji_parCF1HS_', 'eiheiji_parMU2B_', '跳躍の強攻撃の仕上げの比較研究版（CF-1-H-S）', '場面の音楽の比較研究版（MU-2B）'; n = src.count(OLD); assert n > 5 and src.count(T0) >= 1; s = s.replace(OLD, NEW).replace(T0, T1)
i = s.index('<script>/* CF-1-H の版のセーブがあれば'); j = s.index('</script>\n', i)+10; was = s[i:j]
COPY = f"<script>/* CF-1-H-S の版のセーブがあれば、はじめの1回だけ写す（元は読むだけ） */(()=>{{ try{{ const a='{OLD}', b='{NEW}', L=localStorage; if(L.getItem(b+'save')||L.getItem(b+'from')||!L.getItem(a+'save')) return; for(const k of Object.keys(L)) if(k.startsWith(a)) L.setItem(b+k.slice(a.length),L.getItem(k)); L.setItem(b+'from','cf1hs'); }}catch(e){{}} }})();</script>\n"
s = s[:i]+COPY+s[j:]
LET = (f'"{NEW}equipQuality"]);', f'"{NEW}equipQuality","{NEW}music"]);'); assert s.count(LET[0]) == 1; s = s.replace(*LET)  # この版に書ける保存の名前の一覧に、曲の選択だけを足す
back = s.replace(LET[1], LET[0], 1).replace(COPY, was, 1).replace(ADD, '', 1).replace(T1, T0).replace(NEW, OLD); assert back == src, '足した所のほかが変わっている'
out = Path(sys.argv[1]); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(s, encoding='utf-8'); print(out, len(s), 'キー', n, '所', sha(out.read_bytes())[:20], '足した字', len(ADD))
