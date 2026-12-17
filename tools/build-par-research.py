#!/usr/bin/env python3
"""第一段攻撃の完成候補版と研究版（2026-12-14、PA-R 最終改善・追加研究の指示書 §8）を、独立検証版から作る。
使い方：python3 tools/build-par-research.py   （先に previews/p3f-defense-check/index.html を作っておく）
- A previews/par-n1-final/      完成候補：E1 の体＋F2 の演出＋改善した斬撃（PAR_SLASH）＋微強化した照準の補助（AIM_AST）・現行の骨格・現行のカメラ
- B previews/par-clavicle/      鎖骨の研究：A＋骨格の切り替え（現行／鎖骨・手首を保つ／鎖骨・腕ごと）
- C previews/par-camera/        カメラの研究：A＋カメラの切り替え（A 現行／B 左後方25°／C 右後方25°）
- D previews/par-combo/         組み合わせ：A＋骨格とカメラの両方の切り替え
- previews/par-n2/              第二段攻撃の研究：A 現行 C-W1-P と N2-F の B 手首・C 全身・D 全身＋手首（既定は A）。ほかと同じく独立検証版から作る。
- 独立検証版の保存のキー（eiheiji_p3fdefensecheck_…）を版ごとの別の頭に置き換える（本編・ほかの試遊版のセーブと混ざらない）。
- 切り替えは一時停止の画面の「研究版の切り替え」に出す。保存しない（読み直すと各版の既定に戻る）。本編（index.html）の既定は変えない。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'previews/p3f-defense-check/index.html'
SLASH_V = 4   # 完成候補の斬撃の案（比較の結果で決める）
VERS = {
    'par-n1-final': ('eiheiji_parA_', 'A 第一段攻撃・最終統合試遊版（2026-12-15 採用の完成仕様）', []),  # 2026-12-15：完成仕様が本編の既定になったので、A は本編と同じ既定（斬撃と照準の補助を前の仕様と比べられる）
    'par-clavicle': ('eiheiji_parB_', 'B 鎖骨の比較研究版', ['clav']),
    'par-camera': ('eiheiji_parC_', 'C カメラの比較研究版', ['cam']),
    'par-combo': ('eiheiji_parD_', 'D 組み合わせ研究版', ['clav', 'cam']),
    'par-n2': ('eiheiji_parN2_', '第二段攻撃（返し）の研究版', ['n2']),
}

INIT = r"""
// 2026-12-14：%NAME%（tools/build-par-research.py が独立検証版から作る。保存しない切り替え）
(function init(){
  // 本体の作り（PAR_SLASH などと比較の欄）ができるまで待つ（three.js を読み込んでから本体が動く）
  if(typeof PAR_SLASH==='undefined'||typeof AIM_AST==='undefined'||!document.getElementById('n1Cmp')){ setTimeout(init,100); return; }
  const OPT=%OPTS%;
  function base(){ PAR_BODYE.on=true; PAR_BODYE.v=1; PAR_BODYE.fx=false; PAR_BODYE.fx2=true; PAR_HITE.on=false; PAR_SLASH.v=%SV%; AIM_AST.v=1; }
  base();
  const box=document.createElement('div'); box.id='parResearch'; box.style.cssText='margin:6px 0 10px';
  box.innerHTML='<div class="lbl">%NAME%（研究版の切り替え・保存しない）</div><div class="btns" style="flex-wrap:wrap"></div>';
  const row=box.querySelector('.btns');
  const btn=(id,lab,fn,parent=row)=>{ const b=document.createElement('button'); b.type='button'; b.id=id; b.onclick=()=>{ fn(); b.textContent=lab(); }; b.textContent=lab(); parent.appendChild(b); return b; };
  const slash=btn('parSlashV',()=>'斬撃エフェクト：'+['0 前の F2','1 弧を長く','2 体越し・強い縁','3 ＋はっきりした命中の印','4 三日月の弧'][PAR_SLASH.v]+(PAR_SLASH.v===%SV%?'（採用）':''),()=>{ PAR_SLASH.v=(PAR_SLASH.v+1)%5; });
  const aim=btn('parAimV',()=>'照準の補助：'+(AIM_AST.v?'微強化（届く範囲の獣は 50°）':'前の補助（40°）'),()=>{ AIM_AST.v=AIM_AST.v?0:1; });
  if(OPT.includes('clav')) btn('parClavV',()=>'骨格：'+(!PAR_CLAV.on?'現行':PAR_CLAV.keepWrist?'鎖骨あり（手首を保つ）':'鎖骨あり（腕ごと動く）'),()=>{ if(!PAR_CLAV.on){ PAR_CLAV.on=true; PAR_CLAV.keepWrist=true; } else if(PAR_CLAV.keepWrist) PAR_CLAV.keepWrist=false; else { PAR_CLAV.on=false; PAR_CLAV.keepWrist=true; } });
  if(OPT.includes('n2')){ // PA-R Phase N2-F：現行 C-W1-P と改良試作を同じ条件で比較する。保存しない。
    const C={v:3,link:'B',connect:.18,fx:2,gh:2,snd:2,hol:0};
    const CW1={...C,v:6,hol:1,fx:4};
    const CW1P={...CW1,v:7};
    const N2B={...CW1P,v:10}, N2C={...CW1P,v:11}, N2F={...CW1P,v:12}; // 2026-12-17：独立審査で D が A より大胆に見えなかったため、既定は A のまま（採用の判断は総監督）
    const cName='C重量原版（総監督の選択）', cw1Name='現行 C-W1', cw1pName='A 現行 C-W1-P', n2bName='B 手首の肘解き', n2cName='C 全身の踏み込み', n2fName='D 全身＋手首';
    const MV={0:'基準（今の2段目。体の左手へ持ち替わる）',1:'前回の候補 D の動き（A 連続）',4:"改良候補 A' 切り上げ",5:"A'' 切り上げ＋腰と胸を大きく回す",2:'B 鋭さ（前回の比較案）',3:'C 重量（原版）',6:'C-W1 重量改良',
      7:'C-W1-P 手首の制動',8:'C-W1-F 左足の踏み込み',9:'C-W1-PF 手首＋左足',
      10:'B 手首の肘解き',11:'C 全身の踏み込み',12:'D 全身＋手首'};
    const ORD=[4,5,1,0,2,3,6,7,8,9,10,11,12];
    const L={A:'A 今の時刻（0.16秒）で移る',B:'B 1段目の振りを見せてから移る',C:'C 今の時刻のまま1段目の振り出しを挟む（前回の比較案）'};
    const fx4=typeof P2_FX4==='undefined'?null:P2_FX4;
    const fx4Parts=fx4?[fx4.tail,fx4.mark,fx4.night]:[];
    const fxLabels=['0 今の流線','1 1段目と同じ三日月の弧','2 返しの弧（改良：濃く・顔の上で消す）','3 前回の返しの弧'];
    if(fx4) fxLabels.push('4 重量の弧（C 向け：残りを短く・印を小さく・夜を抑える）');
    const status=document.createElement('div'); status.id='parN2Status'; status.className='lbl'; status.setAttribute('role','status');
    const details=document.createElement('details'); details.id='parN2DevCmp';
    details.innerHTML='<summary class="lbl" style="cursor:pointer">開発者用の比較</summary><div class="btns" style="flex-wrap:wrap"></div>';
    box.append(status,details);
    const devRow=details.querySelector('.btns');
    devRow.append(slash,aim);
    const cBtn=btn('parN2C',()=>cName,()=>apply(C),devRow);
    const cw1Btn=btn('parN2CW1',()=>cw1Name,()=>apply(CW1),devRow);
    const cw1pBtn=btn('parN2CW1P',()=>cw1pName,()=>apply(CW1P));
    const n2bBtn=btn('parN2B',()=>n2bName,()=>apply(N2B));
    const n2cBtn=btn('parN2Cf',()=>n2cName,()=>apply(N2C));
    const n2fBtn=btn('parN2F',()=>n2fName,()=>apply(N2F));
    const labs=[];
    const lb=(id,lab,fn)=>{ const b=btn(id,lab,()=>{ fn(); relabel(); },devRow); labs.push([b,lab]); };
    const matches=preset=>Object.entries(preset).every(([key,value])=>PAR_N2[key]===value)&&
      (preset.fx!==4||!!fx4&&fx4Parts.every(part=>part.on===1));
    function relabel(){
      for(const [b,lab] of labs) b.textContent=lab();
      const isC=matches(C), isCW1=matches(CW1), isCW1P=matches(CW1P), isN2B=matches(N2B), isN2C=matches(N2C), isN2F=matches(N2F);
      cBtn.setAttribute('aria-pressed',String(isC));
      cw1Btn.setAttribute('aria-pressed',String(isCW1));
      cw1pBtn.setAttribute('aria-pressed',String(isCW1P));
      n2bBtn.setAttribute('aria-pressed',String(isN2B));
      n2cBtn.setAttribute('aria-pressed',String(isN2C));
      n2fBtn.setAttribute('aria-pressed',String(isN2F));
      status.textContent='現在：'+(isC?cName:isCW1?cw1Name:isCW1P?cw1pName:isN2B?n2bName:isN2C?n2cName:isN2F?n2fName:'開発者用の設定（'+MV[PAR_N2.v]+'）');
    }
    function apply(preset){
      Object.assign(PAR_N2,preset);
      if(preset===C||preset.fx===4) for(const part of fx4Parts) part.on=1;
      relabel();
    }
    lb('parN2V',()=>'2段目の動き：'+MV[PAR_N2.v],()=>{ PAR_N2.v=ORD[(ORD.indexOf(PAR_N2.v)+1)%ORD.length]; });
    lb('parN2Link',()=>'1段目→2段目のつなぎ：'+L[PAR_N2.link],()=>{ PAR_N2.link={A:'B',B:'C',C:'A'}[PAR_N2.link]; });
    lb('parN2Con',()=>'つなぎ B の待つ時刻：'+(PAR_N2.connect<.19?'0.18秒（改良。連続が 0.017秒長い）':'0.20秒（前回。連続が 0.05秒長い）'),()=>{ PAR_N2.connect=PAR_N2.connect<.19?.20:.18; });
    lb('parN2Fx',()=>'2段目の斬撃：'+fxLabels[PAR_N2.fx],()=>{ PAR_N2.fx=(PAR_N2.fx+1)%fxLabels.length; });
    if(fx4){
      const toggle=(id,label,item)=>lb(id,()=>`重量の弧・${label}：${item.on?'あり':'なし'}`,()=>{ item.on=item.on?0:1; });
      toggle('parN2Fx4Tail','振り抜きの残りを短く',fx4.tail);
      toggle('parN2Fx4Mark','命中の印を小さく',fx4.mark);
      toggle('parN2Fx4Night','夜の白さを抑える',fx4.night);
    }
    lb('parN2Gh',()=>'2段目の始まりの1段目の弧：'+['すぐ消す（前回）','止めたまま薄く消す','流しながら消す（改良）'][PAR_N2.gh],()=>{ PAR_N2.gh=(PAR_N2.gh+1)%3; });
    lb('parN2Snd',()=>'2段目の打撃音：'+['案C（1段目と同じ）','短く鋭い（比べる案）','少し重い（比べる案）'][PAR_N2.snd],()=>{ PAR_N2.snd=(PAR_N2.snd+1)%3; });
    lb('parN2Hol',()=>'鞘の逃がし（C-W1 系のみ）：'+(PAR_N2.hol?'あり':'なし'),()=>{ PAR_N2.hol=PAR_N2.hol?0:1; });
    btn('parN2A',()=>'基準版にする（今の2段目・今のつなぎ）',()=>apply({v:0,link:'A'}),devRow);
    btn('parN2Prev',()=>'前回の候補 D にする（A 連続・つなぎ B 0.20秒・前回の弧）',()=>apply({v:1,link:'B',connect:.20,fx:3,snd:0,gh:0,hol:0}),devRow);
    btn('parN2D',()=>"前回の改良候補にする（A' 切り上げ・つなぎ B 0.18秒・返しの弧）",()=>apply({v:4,link:'B',connect:.18,fx:2,snd:0,gh:2,hol:0}),devRow);
    apply(CW1P);
  }
  if(OPT.includes('cam')) btn('parCamV',()=>'カメラ：'+({0:'A 前の真後ろ','-25':'B 左後方25°','25':'C 右後方25°（採用）'}[CAM_CMP.yawOff]),()=>{ CAM_CMP.yawOff={0:-25,'-25':25,25:0}[CAM_CMP.yawOff]; });
  const anchor=document.getElementById('n1Cmp'); const resp=document.getElementById('combatRespawn'); const area=resp&&resp.closest('.btns'); // 2026-12-15：1段目の比較は開発者用の欄へ移ったので、出し直しのボタンの欄の前に置く
  if(area&&area.parentNode) area.parentNode.insertBefore(box,area); else document.body.appendChild(box);
  // 1段目の比較の表示を F2 にそろえる（独立検証版の切り替えの表示）
  if(anchor){ for(let i=0;i<3&&!/F2/.test(anchor.textContent);i++) anchor.click(); base(); }
})();
"""


def main():
    src = SRC.read_text(encoding='utf-8')
    for d, (prefix, name, opts) in VERS.items():
        html = src.replace('eiheiji_p3fdefensecheck_', prefix)
        html = html.replace('<title>REWILDED　EIHEIJI</title>', f'<title>REWILDED　EIHEIJI {name}</title>', 1)
        init = INIT.replace('%NAME%', name).replace('%OPTS%', repr(opts).replace("'", '"')).replace('%SV%', str(SLASH_V))
        anchor = '// タイトル\nconst hasSave='  # 本体の作りの中（独立検証版の切り替えと同じ所）に入れる。本体の変数は大域でないので、ページの最後の別の script からは見えない
        assert html.count(anchor) == 1
        html = html.replace(anchor, init + anchor)
        out = ROOT / 'previews' / d / 'index.html'; out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding='utf-8'); print(out, name)


if __name__ == '__main__':
    main()
