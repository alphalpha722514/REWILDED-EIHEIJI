#!/usr/bin/env python3
"""CF-1：わざと壊した写しを作る（check.py が見つけられるかの確認用。公開しない）。使い方：python3 -B tools/par-cf1/broken.py 比較版.html 出力フォルダ"""
import sys
from pathlib import Path
s = Path(sys.argv[1]).read_text(encoding='utf-8'); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
def sub(t, *L):
    for a, b in L: assert t.count(a) == 1, (t.count(a), a[:60]); t = t.replace(a, b)
    return t
END = "apply(); show(); })();\n// タイトル\nconst hasSave="; late = lambda js: (END, "apply(); show(); })();\n"+js+"\n// タイトル\nconst hasSave=")
STOP = "if(mode!=='A'&&s.n>1) S.hitstop=s0;"; REACT = "g.position.x+=ox*s; g.position.z+=oz*s;"
K = {
 'b-is-a': [(STOP, '')],  # B・C と表示しても、停止は A のまま（張り直す）
 'no-stop': [(STOP, "if(mode!=='A') S.hitstop=s0;")],  # 停止を全部なくす（単体の重さが消える）
 'long-stop': [(STOP, "if(mode!=='A'){ if(s.n>1) S.hitstop=s0; else S.hitstop=.12; }")],  # 1回の停止を長くする
 'never-ends': [(STOP, "if(mode==='B'&&s.n>4) S.hitstop=1e9;")],  # 停止から戻らない
 'label-lie': [("mode=m; part={", "mode='A'; part={")],  # 部品は A のまま
 'screen-lie': [("const m=__cf1.mode();", "const m=C.cf==='B'?'C':C.cf;"),],  # 画面の表示だけが違う
 'no-react': [("g.rotateOnWorldAxis(new V3(c.d.z,0,-c.d.x),L);", '')],  # C の敵の傾きが描かれない
 'drift': [(REACT, "e.x+=ox*s*.5; e.z+=oz*s*.5; g.position.x+=1.6;")],  # 敵の本当の位置まで動かし、見た目もずれる
 'double-hit': [("try{ cb(e,x,y,z); }finally{ hit=null; }", "try{ cb(e,x,y,z); if(mode==='B'&&s.n===2) damageEnemy(e,1,'light',P.facing,{mv:a.mv,weapon:P.weapon}); }finally{ hit=null; }")],  # 同じ振りで2回ダメージ
 'old-n3': [("run(()=>{ __ar7Live.set(window.__ar7Z,{...window.__ar7Opt,ki18", "run(()=>{ __ar7Live.set(null,{...window.__ar7Opt,ki18")],  # 第三段が Z でない
 'nata1': [late("setInterval(()=>{ if(S.mode==='playing'&&P.weapon==='nata2'&&!P.atk){ P.weapon='nata1'; if(typeof updateWeaponMesh==='function') updateWeaponMesh(); } },60);")],  # 武器が最初の鉈に替わる
}
for k, L in K.items(): (out/f'{k}.html').write_text(sub(s, *L), encoding='utf-8')
print(*K)
