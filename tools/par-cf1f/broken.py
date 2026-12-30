#!/usr/bin/env python3
"""CF-1-F：わざと壊した写しを作る（judge.py・check.py が見つけられるかの確認用。公開しない）。使い方：python3 -B tools/par-cf1f/broken.py 比較版.html 出力フォルダ"""
import sys
from pathlib import Path
s = Path(sys.argv[1]).read_text(encoding='utf-8'); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
def sub(t, *L):
    for a, b in L: assert t.count(a) == 1, (t.count(a), a[:70]); t = t.replace(a, b)
    return t
ON = "const on=mode==='fix'&&HV(a), W=pm.motion47;"; RUN = "ATK_PROTO.on=on; try{ return f(); }finally{ ATK_PROTO.on=keep;"; HV = "/^NH[012]$/.test(a.id), able"
wrap = lambda js: (RUN, "ATK_PROTO.on=on; try{ "+js+" }finally{ ATK_PROTO.on=keep;")
NH = lambda i, a, b: (f" {i}:MV({{name:", None)
K = {
 'old-heavy': [(ON, ON.replace("mode==='fix'&&HV(a)", 'false'))],  # 部品はあるが、強攻撃は旧い動きのまま（表示は「修正版」）
 'all-on': [(ON, ON.replace('&&HV(a)', ''))],  # 試作を全部の動きで入れる（反撃などに旧い比較試作が混ざる）
 'reverse': [(ON, ON.replace('HV(a)', '!HV(a)'))],  # 入れる所が逆
 'only-nh0': [(HV, "/^NH[0]$/.test(a.id), able")],  # 振り下ろしだけ直り、踏み込み・回転は旧い動き
 'only-chain': [(HV, "/^NH[12]$/.test(a.id), able")],
 'no-link': [("W.nataMove=was;", ";")],  # 前の技からのつなぎを渡さない
 'half-mix': [(ON, ON.replace('HV(a)', 'HV(a)&&(P.atk.t*60|0)%2===0'))],  # 新旧が1コマおきに混ざる
 'late': [(ON, ON.replace('HV(a)', 'HV(a)&&a.t>a.a0'))],  # 溜めの間は旧い動き
 'early-end': [(ON, ON.replace('HV(a)', 'HV(a)&&a.t<a.a1'))],  # 振り終わりの戻りだけ旧い動き
 'backwards': [wrap("if(on){ const t0=a.t; a.t=Math.max(0,a.mv.dur/(a.sp||1)-t0); try{ return f(); }finally{ a.t=t0; } } return f();")],  # 動きが逆順
 'shift': [wrap("if(on){ const t0=a.t; a.t=t0+.05; try{ return f(); }finally{ a.t=t0; } } return f();")],  # 見た目だけ 0.05秒早い
 'travel': [wrap("const m=ATK_PROTO.move; if(on) ATK_PROTO.move=true; try{ return f(); }finally{ ATK_PROTO.move=m; }")],  # 採用していない案B（移動を伴う作り）
 'no-lock': [wrap("const m=ATK_PROTO.lock; if(on) ATK_PROTO.lock=false; try{ return f(); }finally{ ATK_PROTO.lock=m; }")],  # 足を地面に留めない
 'one-hand': [wrap("const G=nataGripArm; if(on) nataGripArm=(arm,...r)=>{ if(arm!==pm.armL) G(arm,...r); }; try{ return f(); }finally{ nataGripArm=G; }")],  # 左手が柄を握らない
 'hip': [wrap("const r=f(); if(on) pm.body.position.y-=.06; return r;")],  # 腰が 6cm 低い
 'blink': [wrap("const r=f(); if(on&&a.t>.3&&a.t<.34) pm.g.visible=false; return r;")],  # 体が一瞬消える
 'clock': [("  NH0:MV({name:'振り下ろし',kind:'heavy',dur:.78,a0:.36,a1:.48,", "  NH0:MV({name:'振り下ろし',kind:'heavy',dur:.78,a0:.33,a1:.45,")],  # 攻撃の時計が違う
 'power': [("NH1:MV({name:'踏み込み斬り',kind:'heavy',dur:.5,a0:.16,a1:.26,chain:.4,cancel:.26,mul:.8,", "NH1:MV({name:'踏み込み斬り',kind:'heavy',dur:.5,a0:.16,a1:.26,chain:.4,cancel:.26,mul:.9,")],  # 威力が違う
 'stamina': [("anim:'spin'}),\n  // 斧", "anim:'spin',stam:15}),\n  // 斧")],
 'label-lie': [("last:()=>drawn", "last:()=>drawn&&'fix'"), ("mode:()=>mode,run", "mode:()=>'fix',run"), (ON, ON.replace("mode==='fix'&&HV(a)", 'false'))],  # 旧い動きなのに「修正版」と出る
 'c-lost': [("__cf1.set(C.cf,{", "__cf1.set('A',{")],  # 命中の感じ C が外れ、集団の停止が重なる
 'z-lost': [("__ar7Live.set(window.__ar7Z,{...window.__ar7Opt,ki18:'fix',ki15:'ar6',fx:{fx:C.fx", "__ar7Live.set(null,{...window.__ar7Opt,ki18:'fix',ki15:'ar6',fx:{fx:C.fx")],  # 第三段が旧い動き
 'n1-old': [("if(P.weapon!==weapon){ was=null; return f(); }", "if(P.weapon!==weapon){ was=null; return f(); } PAR.n1=false;")],  # 第一段が旧い動き
}
# 独立審査が作り、前の検査が見逃した壊し方（3つ同時の e123 と、1つずつに分けた物）
LEAK = (ON, "if(HV(a)) window.__hvT=S.time; const hv=mode==='fix'&&HV(a), on=hv||mode==='fix'&&window.__hvT!=null&&S.time-window.__hvT>=0&&S.time-window.__hvT<1.2, W=pm.motion47;"); BR = '{NH0:.245,NH1:.152,NH2:.17}[a.id]'
LEG = f"if(mode==='fix'&&HV(a)&&a.t*(a.sp||1)<{BR}-.001) pm.legs[0].rotateX(-.25);"; RIB = "if(mode==='fix'&&HV(a)) SLASH.mesh.visible=false;"
K.update({'leak-after': [LEAK], 'leg-shift': [wrap('const r=f(); '+LEG+' return r;')], 'no-ribbon': [wrap('const r=f(); '+RIB+' return r;')], 'e123': [LEAK, wrap('const r=f(); '+LEG+RIB+' return r;')],
 'old-button': [(ON, ON.replace("mode==='fix'&&HV(a)", 'HV(a)'))]})  # 「前の版」を選んでも、改良版が出る
# W を押しながら出した第一段に続く強攻撃だけが壊れた物（前の「持ち越し」の扱いでは見逃した。独立審査2回目。初めの写しは「1コマに 2cm より動いた時」だけ働く作りで、門柱に当たっている検査では働かなかった。独立審査3回目）
RUNS = "const r=f(); if(P.atk&&P.atk!==window.__pa&&(P.atk.id==='N1'||P.atk.id==='NH0'&&!window.__pa)) window.__fast=P.atk.id==='N1'&&keys.has('w'); window.__pa=P.atk; if(on&&window.__fast){ %s } return r;"
K.update({'run-flip': [wrap(RUNS % f"if(a.t*(a.sp||1)<{BR}){{ pm.body.position.y+=1; pm.body.rotation.y+=Math.PI; }}")], 'run-legs': [wrap(RUNS % 'pm.legs[0].rotateX(-.9);')], 'run-elbow': [wrap(RUNS % 'pm.armR.userData.fore.rotateX(-1.2);')]})
K = {k: [(a, b) for a, b in v] for k, v in K.items()}; only = sys.argv[3].split(',') if len(sys.argv) > 3 else K
for k in only: (out/f'{k}.html').write_text(sub(s, *K[k]), encoding='utf-8')
print(len(list(only)), ' '.join(only))
