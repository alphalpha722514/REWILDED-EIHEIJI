#!/usr/bin/env python3
"""AR-7：第三段の比較研究版（previews/par-n3-ar7/index.html）を作る。本編・既存の試遊版は書き換えない。
使い方：python3 -B tools/par-ar7/preview.py 元.html 出力.html
元.html は、研究版の index.html（par-ar7/build.py --y Yの表 の出力）を置いた作業用の木で作り直した previews/par-n2/index.html（作り方は docs/par/ar7.md）。
保存のキーは専用（eiheiji_parN3ar7_）。本編・ほかの試遊版の保存には触れない。切り替えは保存しない（読み直すと始めの状態に戻る）。"""
import sys
from pathlib import Path
src, out = Path(sys.argv[1]).read_text(encoding='utf-8'), Path(sys.argv[2]); NAME = '第三段攻撃の比較研究版（AR-7）'; KEY = 'eiheiji_parN3ar7_'
def one(a, b):
    global src
    assert src.count(a) == 1, (a[:60], src.count(a)); src = src.replace(a, b)
assert src.count('eiheiji_parN2_') > 0 and 'par-n3-ar7' not in src and '__ar7Z=' in src and '__ar7Y=' in src
src = src.replace('eiheiji_parN2_', KEY); one('<title>REWILDED　EIHEIJI 第二段攻撃（返し）の研究版</title>', f'<title>REWILDED　EIHEIJI {NAME}</title>'); src = src.replace('第二段攻撃（返し）の研究版', NAME)
PANEL = r"""
// 第三段の比較研究版（AR-7）の切り替え。保存しない。一時停止の画面のいちばん上に出す。切り替えは、攻撃・回避などが全部終わった次のコマで行う（__ar7Switch）
(function n3(){ const host=document.getElementById('parResearch'), card=document.querySelector('#pause .card'), dev=document.getElementById('devCmp'); if(!host||!card||!window.__ar7Z||typeof __ar7Switch==='undefined'){ setTimeout(n3,150); return; }
  const C={n3:'Z',fx:false,stop:false,bal:'A',ki18:'fix'}, WHO={old:'旧第三段（今の本編）',Y:'Y（前回の候補）',Z:'Z（今回の候補）'}, box=document.createElement('div'); box.id='ar7Panel';
  const css=document.createElement('style'); css.textContent='#ar7Panel{margin:4px 0 12px;text-align:left} #ar7Panel .r{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 9px} #ar7Panel button{flex:1 1 30%;min-height:44px;font-size:14px;padding:6px 8px} #ar7Panel button[aria-pressed=true]{outline:3px solid #ffd27a;outline-offset:-3px;font-weight:700} #ar7Panel .now{font-size:13px;line-height:1.5;margin:2px 0 8px} #ar7Panel summary{cursor:pointer;min-height:32px}'; document.head.appendChild(css);
  box.innerHTML='<div class="lbl">第三段の比較（採用前の研究版。鍛えた鉈で3回続けて攻撃する。第一段・第二段は採用済みの動き）</div><div class="r" id="ar7Main"></div><div class="now" id="ar7Now" role="status"></div><div class="r"><button type="button" id="ar7Foe">同じ敵を出し直す</button><button type="button" id="ar7Reset">始めの設定に戻す</button></div><div class="r" id="ar7Set"></div><details id="ar7More"><summary class="lbl">追加の比較（命中の演出・集団戦・ほかの武器の帯）</summary><div id="ar7Extra"></div></details>'; card.insertBefore(box,card.querySelector('h2').nextSibling);
  const apply=()=>__ar7Switch.ask(()=>{ const o={...window.__ar7Opt,ki18:C.ki18,fx:{fx:C.fx,stop:C.stop,bal:C.bal}}; __ar7Live.set(C.n3==='old'?null:C.n3==='Y'?window.__ar7Y:window.__ar7Z,o); if(C.n3==='old'){ __ki15.set('off'); __ki18.set(o.ki18); __ar7Next.set('off'); __ar7Fx.set({}); } },'ar7');
  const all=[], group=(parent,label,key,items)=>{ if(label){ const l=document.createElement('div'); l.className='lbl'; l.textContent=label; parent.appendChild(l); } const r=label?document.createElement('div'):parent; if(label){ r.className='r'; parent.appendChild(r); } for(const [v,t] of items){ const b=document.createElement('button'); b.type='button'; b.id='ar7_'+key+'_'+v; b.textContent=t; b.onclick=()=>{ C[key]=v; apply(); show(); }; r.appendChild(b); all.push([b,key,v]); } };
  const show=()=>{ for(const [b,k,v] of all) b.setAttribute('aria-pressed',String(C[k]===v)); const old=C.n3==='old'; $('ar7Now').textContent='いまの設定：'+WHO[C.n3]+(old?'':'・命中の演出 '+(C.fx?'改良':'基準')+'・命中の停止 '+(C.stop?'強調':'基準')+'・集団戦 '+C.bal)+'・ほかの武器の帯 '+{off:'修正前',fix:'描く数を修正',art:'見た目も調整'}[C.ki18]+(old?'（旧第三段では、命中の演出・停止・集団戦の切り替えと、歩き出しの直し KI-15 は働かない）':'')+(__ar7Switch.pending()?'〔今の動きが終わると切り替わる〕':''); };
  group($('ar7Main'),'','n3',[['old','旧第三段'],['Y','Y 前回の候補'],['Z','Z 今回の候補']]); const X=$('ar7Extra'); group(X,'命中の演出（印・音・敵の揺れ）','fx',[[false,'基準'],[true,'改良']]); group(X,'命中で止まる長さ','stop',[[false,'基準'],[true,'強調（1コマ長い）']]); group(X,'集団戦（4体目からの威力）','bal',[['A','A 今のまま'],['B','B 0.7倍（暫定）']]); group(X,'斬撃の帯（ほかの武器・強攻撃）','ki18',[['off','修正前'],['fix','描く数を修正'],['art','見た目も調整']]);
  // 同じ敵を、同じ種類・数・位置で出し直す
  const FOES={m1:['猿1体',[['monkey',0,4]]],w1:['イタチ1体',[['weasel',0,4]]],mix:['イタチ2・猿2',[['weasel',-60,4],['monkey',-20,4.5],['monkey',20,4.5],['weasel',60,4]]],near:['動かない猿5体（囲む）',[-72,-36,0,36,72].map(a=>['monkey',a,1.5,true])]}; let set='m1', home=null; const inside=()=>typeof P3A!=='undefined'&&!!P3A.inside, place=()=>(typeof REG!=='undefined'?REG.cur:'')+'|'+inside(); let at=null;
  const spawn=()=>{ if(inside()){ toast('建物の中では使えない。外へ出てから押す',true); return; } __ar7Switch.ask(()=>{ if(inside()) return; for(const e of enemies.slice()) if(e.mode==='duel'&&!e.removed) removeEnemy(e); if(at!==place()){ at=place(); home=[P.x,P.z,P.facing]; } [P.x,P.z,P.facing]=home; P.hp=P.maxHp; P.st=100; P.lastMv=P.buffer=null; P.swT=0; if(typeof setCam==='function') setCam(P.facing); const f=P.facing; for(const [t,deg,d,still] of FOES[set][1]){ const a=f+deg*Math.PI/180, e=spawnEnemy(t,P.x+Math.sin(a)*d,P.z+Math.cos(a)*d,'duel',{aggro:true}); if(still){ e.hp=e.maxHp=9999; setState(e,'stun'); e.stunT=1e6; } } toast('敵を出し直した：'+FOES[set][0]+'（体力は満タン）'); },'ar7foe'); };
  const foe=()=>{ for(const k in FOES) $('ar7f_'+k).setAttribute('aria-pressed',String(k===set)); }; for(const k in FOES){ const b=document.createElement('button'); b.type='button'; b.id='ar7f_'+k; b.textContent=FOES[k][0]; b.onclick=()=>{ set=k; foe(); spawn(); }; $('ar7Set').appendChild(b); } foe();
  $('ar7Foe').onclick=spawn; $('ar7Reset').onclick=()=>{ Object.assign(C,{n3:'Z',fx:false,stop:false,bal:'A',ki18:'fix'}); apply(); show(); };
  // ほかの武器の帯を見るための持ち替え（鉈3は出さない：攻撃の途中の持ち替えの不具合 KI-19 を避ける。保護も入れてある）
  { const l=document.createElement('div'); l.className='lbl'; l.textContent='武器（帯の比較用。第三段の候補は「鍛えた鉈」だけ）'; const r=document.createElement('div'); r.className='r'; X.append(l,r); for(const [w,t] of [['nata2','鍛えた鉈'],['axeIron','鉄の斧'],['spear','牙槍'],['club','棍棒'],['scNata','蒼鱗の鉈']]){ const b=document.createElement('button'); b.type='button'; b.id='ar7w_'+w; b.textContent=t; b.onclick=()=>__ar7Switch.ask(()=>{ prog.arms[w]=WEAPONS[w].maxDur; if(P.weapon!==w) equipArm(w); else P.dur=WEAPONS[w].maxDur; P.swT=0; P.lastMv=null; },'ar7w'); r.appendChild(b); } }
  // 開発者用の欄はまとめて閉じておく
  const fold=document.createElement('details'); fold.id='ar7Dev'; fold.innerHTML='<summary class="lbl" style="cursor:pointer">開発者用（ふだんは閉じたまま）</summary>'; host.parentNode.insertBefore(fold,host); fold.appendChild(host); if(dev) fold.appendChild(dev);
  window.__ar7Preview={C,foes:()=>set}; apply(); show(); setInterval(()=>{ if(!document.getElementById('pause').hidden) show(); },400); })();
"""
one('// タイトル\nconst hasSave=', PANEL+'// タイトル\nconst hasSave='); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(src, encoding='utf-8'); print(out, len(src), KEY)
