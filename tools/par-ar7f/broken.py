#!/usr/bin/env python3
"""AR-7-F：わざと壊した写しを作る（check.py が不具合を見つけられるかの確認用。公開しない）。使い方：python3 -B tools/par-ar7f/broken.py 修正版.html 出力フォルダ"""
import sys
from pathlib import Path
s = Path(sys.argv[1]).read_text(encoding='utf-8'); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
def sub(t, *L):
    for a, b in L: assert t.count(a) == 1, (t.count(a), a[:60]); t = t.replace(a, b)
    return t
SET = "C.n3==='old'?null:C.n3==='Y'?window.__ar7Y:window.__ar7Z,o)"; END = "apply(); show(); })();\n// タイトル\nconst hasSave="
late = lambda js: (END, "apply(); show(); })();\n"+js+"\n// タイトル\nconst hasSave=")
K = {
 'swap-YZ': [(SET, "C.n3==='old'?null:C.n3==='Y'?window.__ar7Z:window.__ar7Y,o)")],  # Y と Z を取り違える
 'no-switch': [(SET, 'window.__ar7Z,o)')],  # 切り替えが効かない（いつも Z）
 'slf-invisible': [late("setInterval(()=>{ if(typeof SLF!=='undefined'&&SLF.mesh) SLF.mesh.material.visible=false; },15);")],  # 第一段・第二段の帯が見えない（描く数は正しいまま）
 'sla-invisible': [late("setInterval(()=>{ if(typeof SLASH!=='undefined'&&SLASH.mesh) SLASH.mesh.material.visible=false; },15);")],  # 第三段の帯が見えない
 'sla-partial': [("ki18:C.ki18,ki15:C.ki15?'ar6':'off'", "ki18:'off',ribbonFix:false,ki15:C.ki15?'ar6':'off'")],  # 第三段の帯の描く数の直しが切れている
 'n1-old': [late("PAR.n1=false; setInterval(()=>{ PAR.n1=false; },15);")],  # 第一段だけ旧い動き
 'trial-on': [('if(P.weapon===NEED) ATK_PROTO.on=false;', '')],  # 旧第三段に、比較試作（2026-12-03）の体の動きが混ざる（前の AR-7 の試遊版と同じ状態）
 'label-lie': [("applied={...C}; last=", "applied={...C,n3:'Z'}; last=")],  # 描かれる物は選んだとおりで、表示だけがいつも Z
 'run-old': [late("setInterval(()=>{ PAR_RUNCFG.on=false; },15);")],  # 走りだけ旧い動き
}
for k, L in K.items(): (out/f'{k}.html').write_text(sub(s, *L), encoding='utf-8')
print(*K)
