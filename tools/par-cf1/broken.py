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
 # 独立審査が作り、前の検査が見逃した壊し方（mut1・mut2）を、1つずつに分けた物
 'short-stop': [(STOP, "if(mode!=='A') S.hitstop=s.n>1?s0:Math.max(s0,.012);")],  # 停止が1コマだけ
 'half-damage': [(STOP, STOP+" if(mode!=='A'&&s.n>1&&e.hp<hp) e.hp+=(hp-e.hp)*.5;")],  # 2体目からの威力が半分
 'lean-back': [("undo(e); e.cf1={t:0", "d.negate(); undo(e); e.cf1={t:0")],  # 敵が主人公の方へ傾く
 'no-sound-tune': [("if(!on('sound')||heavy||!hit||!AC)", "if(true)")],  # 音の調整が効かない
 'no-spark-tune': [("on('spark')&&hit&&hit.n>1?", "false?")],  # 火花の調整が効かない
 'eat-input': [(STOP, STOP+" if(mode!=='A') P.buffer=null;")],  # 当てた時に、予約した入力が消える
 'whiff-stop': [late("{ const T0=updatePlayer; let done=null; updatePlayer=dt=>{ T0(dt); const a=P.atk; if(__cf1.mode()!=='A'&&a&&!a.landed&&a.t>a.a1&&done!==a){ done=a; S.hitstop=.13; } }; }")],  # 空振りで止まる
 'big-push': [(STOP, STOP+" if(mode!=='A'){ e.x+=Math.sin(P.facing)*.48; e.z+=Math.cos(P.facing)*.48; }")],  # 押し返しが 1.8倍
 'one-reacts': [("if(on('react')&&e.hp!==hp) strike(", "if(on('react')&&e.hp!==hp&&s.n===1) strike(")],  # 反応するのが最初の1体だけ
 'old-n3': [("run(()=>{ __ar7Live.set(window.__ar7Z,{...window.__ar7Opt,ki18", "run(()=>{ __ar7Live.set(null,{...window.__ar7Opt,ki18")],  # 第三段が Z でない
 'nata1': [late("setInterval(()=>{ if(S.mode==='playing'&&P.weapon==='nata2'&&!P.atk){ P.weapon='nata1'; if(typeof updateWeaponMesh==='function') updateWeaponMesh(); } },60);")],  # 武器が最初の鉈に替わる
}
for k, L in K.items(): (out/f'{k}.html').write_text(sub(s, *L), encoding='utf-8')
print(*K)
