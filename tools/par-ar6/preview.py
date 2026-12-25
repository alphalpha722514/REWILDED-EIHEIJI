#!/usr/bin/env python3
"""AR-6：第三段の比較研究版（previews/par-n3-ar6/ の2つ）を作る。本編・既存の試遊版は書き換えない。
使い方：python3 -B tools/par-ar6/preview.py 元.html Y|X 出力.html
元.html は、研究版の index.html（par-ar6/build.py または par-ar5/build.py の出力）を置いた作業用の木で作り直した previews/par-n2/index.html（作り方は docs/par/ar6.md §18）。
保存のキーは版ごとに別（eiheiji_parN3Y_・eiheiji_parN3X_）。本編・ほかの試遊版の保存には触れない。切り替えは保存しない。"""
import sys
from pathlib import Path
src, kind, out = Path(sys.argv[1]).read_text(encoding='utf-8'), sys.argv[2], Path(sys.argv[3])
NAME = {'Y': '第三段攻撃の比較研究版　Y＝新しい候補（AR-6）', 'X': '第三段攻撃の比較研究版　X＝前の候補（AR-5）'}[kind]; KEY = f'eiheiji_parN3{kind}_'; live = '__ar6Live' if kind == 'Y' else '__ar5Live'
def one(a, b):
    global src
    assert src.count(a) == 1, (a[:60], src.count(a)); src = src.replace(a, b)
assert src.count('eiheiji_parN2_') > 0 and 'par-n3-ar6' not in src
src = src.replace('eiheiji_parN2_', KEY); one('<title>REWILDED　EIHEIJI 第二段攻撃（返し）の研究版</title>', f'<title>REWILDED　EIHEIJI {NAME}</title>'); src = src.replace('第二段攻撃（返し）の研究版', NAME)
one(f'\n{live}.set({{', f'\n((t,o)=>{{ window.__n3T=t; window.__n3O=o; {live}.set(t,o); }})({{')  # 切り替えのために、表を1つだけ外へ出しておく
PANEL = r"""
// 第三段の比較研究版の切り替え（保存しない。読み直すと始めの状態に戻る）
(function n3(){ const host=document.getElementById('parResearch'); if(!host||!window.__n3T||typeof %LIVE%==='undefined'){ setTimeout(n3,150); return; } const S1={n3:true,ki15:%KI15%,ki18:%KI18%};
  const box=document.createElement('div'); box.id='parN3'; box.style.cssText='margin:6px 0 10px'; box.innerHTML='<div class="lbl">第三段の比較（隔離した研究版。採用していない）</div><div class="btns" style="flex-wrap:wrap"></div><div class="lbl">鍛えた鉈（Lv2）を持って、続けて3回攻撃する。第二段は採用済みの D。<br>'+'%NOTE%'+'</div>'; host.parentNode.insertBefore(box,host); const row=box.querySelector('.btns');
  const apply=()=>{ const o={...window.__n3O}; if(%Y%){ o.ki15=S1.ki15?'ar6':'off'; o.ki18=S1.ki18?'fix':'off'; } %LIVE%.set(S1.n3?window.__n3T:null,o); if(!S1.n3&&%Y%){ __ki15.set(o.ki15); __ki18.set(o.ki18); } };
  const btn=(id,k,lab)=>{ const b=document.createElement('button'); b.type='button'; b.id=id; const t=()=>{ b.textContent=lab(S1[k]); b.setAttribute('aria-pressed',String(S1[k])); }; b.onclick=()=>{ if(P.atk) return; S1[k]=!S1[k]; apply(); t(); }; t(); row.appendChild(b); };
  btn('n3Sel','n3',v=>'第三段：'+(v?'%WHO%':'今の本編（旧）')); if(%Y%){ btn('n3Ki15','ki15',v=>'攻撃の後の歩き出しの直し（KI-15）：'+(v?'入':'切')); btn('n3Ki18','ki18',v=>'ほかの武器の流線の直し（KI-18）：'+(v?'入':'切')); }
  const a=document.createElement('a'); a.href='%LINK%'; a.textContent='%LINKNAME%'; a.style.cssText='display:inline-block;margin:6px 0;color:#ffe08a'; box.appendChild(a); const old=document.createElement('details'); old.id='parN3N2'; old.innerHTML='<summary class="lbl" style="cursor:pointer">第二段などの開発者用の比較（ふだんは閉じたまま。第二段は D のまま試す）</summary>'; host.parentNode.insertBefore(old,host); old.appendChild(host); })();
"""
for a, b in {'%LIVE%': live, '%Y%': 'true' if kind == 'Y' else 'false', '%KI15%': 'true', '%KI18%': 'true', '%WHO%': 'Y（新しい候補）' if kind == 'Y' else 'X（前の候補）', '%NOTE%': '早い連打・ゆっくり・空振り・歩き出し・回避を試して、X と比べる。', '%LINK%': 'x/index.html' if kind == 'Y' else '../index.html', '%LINKNAME%': 'X（前の候補 AR-5）を開く' if kind == 'Y' else 'Y（新しい候補 AR-6）を開く'}.items(): PANEL = PANEL.replace(a, b)
one('// タイトル\nconst hasSave=', PANEL+'// タイトル\nconst hasSave='); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(src, encoding='utf-8'); print(out, len(src), KEY)
