// MU-2B の選曲の決まり。場面の事実（読み取りだけ）と実時間（秒）を受け取り、鳴らす曲・理由・切り替え方を返す。乱数・ゲームの dt・命中・敵の数は受け取らない。
// 数は暫定（docs/par/mu2b.md §5）。fightIn：戦いが続けて見えたら始める／fightHold：戦いの後に待つ／areaHold：場所が落ち着くまで／dwell：穏やかな曲どうしは、最短これだけ鳴らす／stay：危険の曲は、出た後も最短これだけ鳴らす（境目で行き来した時のため）
const MU2B_RULE={fightIn:0.15,fightHold:4,areaHold:2.5,dwell:30,stay:12,
  sw:{fight:{out:0.6,inn:0.35},calm:{out:1.4,inn:1.5},area:{out:2.0,inn:2.0},danger:{out:1.5,inn:1.2},title:{out:1.4,inn:1.2},dead:{out:2.0,inn:1.5},manual:{out:1.0,inn:0.8}}};
const MU2B_SONG={title:'A4R',fight:'E',defense:'E',danger:'D2',town:'F3',night:'N',river:'Rr',field:'B3',mountain:'C4r',normal:'A4R'};
const MU2B_NAME={title:'タイトル',fight:'戦いの最中',defense:'防衛戦・強敵',danger:'危険・占拠された場所',town:'復興した町',night:'夜',river:'九頭竜川のそば',field:'田園',mountain:'山林・寺社',normal:'ふつうの探索',dead:'倒れた',wait:'準備中'};
function mu2bDirector(rule=MU2B_RULE,song=MU2B_SONG,NAME=MU2B_NAME){
  const d={cat:null,area:null,cand:null,candAt:0,since:0,fightAt:null,fightEnd:null,was:false,kind:'fight',last:null}; const CALM=new Set(['town','night','river','field','mountain','normal']);
  // s：{title,dead,fight,defense,danger,town,night,place,hold,jump}。hold＝場所を今のままにする（物語の場面）。load＝場所がまだ決まらない（移動中・読み込み中）。jump＝場所が一度に飛んだ
  d.update=(s,t)=>{ let cat=null, wait=null; const go=(a)=>{ d.area=a; d.since=t; };
    const a=s.danger?'danger':s.town?'town':s.night?'night':s.place||'normal';
    if(s.jump) d.since=-1e9;
    if(!s.hold||(d.area===null&&!s.load)){ if(a!==d.cand){ d.cand=a; d.candAt=t; } } else if(d.area!==null&&d.cand!==d.area){ d.cand=d.area; d.candAt=t; }
    const stable=t-d.candAt>=rule.areaHold, fresh=d.last===null||d.last==='title'||d.last==='dead'||d.last==='wait';
    const see=!!(s.fight||s.defense); if(!see) d.fightAt=null; else if(d.fightAt===null) d.fightAt=t; const fight=see&&(d.was||s.defense||d.last===null||t-d.fightAt>=rule.fightIn);
    if(fight){ d.fightEnd=null; d.was=true; d.kind=s.defense?'defense':'fight'; } else if(!see&&d.was&&d.fightEnd===null) d.fightEnd=t;
    if(s.title||s.dead){ cat=s.title?'title':'dead'; d.was=false; d.fightEnd=d.fightAt=null; d.area=d.cand=null; }
    else if(fight) cat=d.kind;
    else { if(d.was){ if(d.fightEnd===null||t-d.fightEnd<rule.fightHold){ cat=d.kind; wait=`戦いが終わったか確かめている（あと${Math.max(0,rule.fightHold-(t-(d.fightEnd??t))).toFixed(1)}秒）`; } else { d.was=false; d.fightEnd=null; } }
      if(!cat&&s.load&&d.area===null){ cat=d.last==='title'||d.last==='dead'?d.last:'wait'; wait='場所が決まるのを待っている'; }
      if(!cat){ const after=d.last==='fight'||d.last==='defense'; if(d.area===null||fresh||after) go(d.cand??a);
        else if(d.cand!==d.area){ const left=CALM.has(d.cand)?(CALM.has(d.area)?rule.dwell:rule.stay)-(t-d.since):0; if(!stable) wait=`「${NAME[d.cand]}」に落ち着くのを待っている（あと${(rule.areaHold-(t-d.candAt)).toFixed(1)}秒）`; else if(left>0) wait=`曲が替わりすぎないように待っている（「${NAME[d.cand]}」まで あと${left.toFixed(0)}秒）`; else go(d.cand); }
        cat=d.area; } }
    const from=d.last, changed=cat!==from; if(changed) d.last=cat; d.cat=cat; const R=rule.sw;
    const sw=cat==='fight'||cat==='defense'?R.fight:cat==='dead'?R.dead:cat==='title'||from==='title'||from==='dead'||from==='wait'||from===null?R.title:from==='fight'||from==='defense'?R.calm:cat==='danger'||from==='danger'?R.danger:R.area;
    const id=cat==='dead'||cat==='wait'?null:song[cat], back=song[d.area??a], next=cat==='title'||cat==='wait'?song.normal:cat==='dead'?song[a]:cat==='fight'||cat==='defense'?back:song.fight; // 次に鳴りそうな1曲だけを先に読む
    return {cat,song:id,why:NAME[cat],wait,sw,changed,next:next===id?null:next,from:cat==='title'||from==='title'||from==='dead'||from==='wait'?'head':undefined}; };
  d.reset=()=>{ d.cat=d.area=d.cand=d.last=null; d.fightAt=d.fightEnd=null; d.was=false; d.since=0; };
  return d; }
if(typeof module!=='undefined') module.exports={mu2bDirector,MU2B_RULE,MU2B_SONG,MU2B_NAME};
