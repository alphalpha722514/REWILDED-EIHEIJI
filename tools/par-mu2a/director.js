// MU-2A の選曲の決まり。場面の事実（読み取り専用）と実時間（秒）を受け取り、鳴らす曲・理由・切り替え方を返す。
// 乱数は使わない。敵の数・命中・ヒットストップは受け取らない（曲の切り替えに関係させないため）。
const MU2_RULE={fightHold:4,areaHold:2.5,
  sw:{fight:{out:0.6,inn:0.35},calm:{out:1.4,inn:1.5},area:{out:2.0,inn:2.0},danger:{out:1.5,inn:1.2},title:{out:1.4,inn:1.2},dead:{out:2.0,inn:1.5},manual:{out:1.0,inn:0.8}}};
function mu2Director(rule=MU2_RULE,songs={}){
  const S={title:'A4',normal:'C2c',field:'B2c',mountain:'C3',danger:'D2',fight:'E',defense:'E',town:'F2',story:null,...songs};
  const d={songs:S,cat:null,area:null,cand:null,candAt:0,fightEnd:null,wasFight:false,wasDead:false,last:null};
  const NAME={title:'タイトル',story:'物語の場面',fight:'戦いの最中',defense:'防衛戦・強敵',danger:'危険な地域',town:'復興した町',field:'田園・川沿い',mountain:'山・歴史のある場所',normal:'ふつうの探索',dead:'倒れた'};
  d.name=NAME;
  const areaOf=s=>s.danger?'danger':s.town?'town':s.region==='field'?'field':s.region==='mountain'?'mountain':'normal';
  d.update=(s,t)=>{ let cat,why='',wait=null;
    const a=areaOf(s); if(a!==d.cand){ d.cand=a; d.candAt=t; } const stable=t-d.candAt>=rule.areaHold;
    const fresh=d.last===null||d.last==='title'||d.last==='dead'; // 題名・やり直しの後は、待たずに場所の曲へ
    const fight=!!(s.fight||s.defense); if(fight){ d.fightEnd=null; d.wasFight=true; d.lastFight=s.defense?'defense':'fight'; } else if(d.wasFight&&d.fightEnd===null) d.fightEnd=t;
    if(s.title){ cat='title'; d.wasFight=false; d.fightEnd=null; d.area=null; }
    else if(s.dead){ cat='dead'; d.wasFight=false; d.fightEnd=null; d.area=null; }
    else if(fight){ cat=d.lastFight; }
    else if(s.story&&S.story){ cat='story'; d.wasFight=false; d.fightEnd=null; }                    // 物語の曲は、戦いが無い時だけ
    else { if(d.wasFight){ if(t-d.fightEnd<rule.fightHold){ cat=d.lastFight; wait='戦いが終わったか確かめています（あと'+Math.max(0,rule.fightHold-(t-d.fightEnd)).toFixed(1)+'秒）'; } else { d.wasFight=false; d.fightEnd=null; } }
      if(!cat){ if(d.area===null||fresh) d.area=a; else if(a!==d.area){ if(stable||d.last==='fight'||d.last==='defense') d.area=a; else wait='「'+NAME[a]+'」に落ち着くのを待っています（あと'+Math.max(0,rule.areaHold-(t-d.candAt)).toFixed(1)+'秒）'; } cat=d.area; } }
    const song=cat==='dead'?null:S[cat]; const from=d.last; let sw;
    if(cat==='fight'||cat==='defense') sw=rule.sw.fight; else if(cat==='dead') sw=rule.sw.dead; else if(cat==='title'||from==='title'||from==='dead'||from===null) sw=rule.sw.title; else if(from==='fight'||from==='defense') sw=rule.sw.calm; else if(cat==='danger') sw=rule.sw.danger; else sw=rule.sw.area;
    why=NAME[cat]; const changed=cat!==d.last; if(changed) d.last=cat;
    // 次に鳴りそうな1曲（先に読んでおく）：平穏・危険の間は戦いの曲、戦いの間は戻る先の曲、題名の間は探索の曲
    const next=cat==='title'||cat==='dead'?S[a]:(cat==='fight'||cat==='defense')?S[a]:S.fight;
    return {cat,song,why,wait,sw,changed,next:next===song?null:next,from:cat==='title'||from==='title'||from==='dead'?'head':undefined}; };
  d.reset=()=>{ d.cat=d.area=d.cand=null; d.fightEnd=null; d.wasFight=false; d.last=null; };
  return d; }
if(typeof module!=='undefined') module.exports={mu2Director,MU2_RULE};
