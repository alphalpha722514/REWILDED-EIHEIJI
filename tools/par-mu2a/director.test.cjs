// 選曲の決まりの検査（決まった時計で。音は鳴らさない）
const {mu2Director,MU2_RULE}=require(process.env.MU2A_DIRECTOR||'./director.js'); let n=0,bad=0; const ok=(name,c,d='')=>{ n++; if(!c){ bad++; } console.log((c?'PASS':'FAIL')+' 選曲 '+name+(c?'':'  '+JSON.stringify(d))); };
const F=o=>({title:false,dead:false,fight:false,defense:false,danger:false,town:false,region:'normal',near:false,...o});
// 0.1秒ごとに進める。steps=[[秒数, 事実], …] → 曲が変わった時刻の並び
function run(steps,dir=mu2Director()){ let t=0,last,out=[]; for(const [sec,f] of steps){ const e=t+sec; for(;t<e-1e-6;t+=0.1){ const p=dir.update(F(f),t); if(p.song!==last){ out.push([+t.toFixed(1),p.song]); last=p.song; } } t=e; } return out; }
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b); let r;
r=run([[5,{title:true}],[5,{}]]); ok('題名→探索は待たない',eq(r,[[0,'A4'],[5,'C2c']]),r);
r=run([[5,{}],[1,{danger:true}],[5,{}]]); ok('危険な地域を1秒かすめても変わらない',eq(r,[[0,'C2c']]),r);
r=run([[5,{}],[6,{danger:true}]]); ok('危険な地域に落ち着くと変わる（2.5秒）',r.length===2&&r[1][1]==='D2'&&Math.abs(r[1][0]-7.5)<0.15,r);
r=run([[5,{danger:true}],[5,{danger:true,fight:true}],[10,{danger:true}]]); ok('戦いはすぐ変わり、終わりは4秒待つ',eq(r.map(x=>x[1]),['D2','E','D2'])&&r[1][0]===5&&Math.abs(r[2][0]-14)<0.15,r);
r=run([[5,{danger:true}],[5,{danger:true,fight:true}],[3,{danger:true}],[5,{danger:true,fight:true}],[3.5,{danger:true}],[2,{danger:true,fight:true}],[6,{danger:true}]]); ok('4秒以内にまた戦えば、曲はそのまま',eq(r.map(x=>x[1]),['D2','E','D2']),r);
r=run([[5,{}],[1,{danger:true}],[4,{danger:true,fight:true}],[8,{danger:true}]]); ok('場所を待つ間に戦いが始まれば、待たずに戦いの曲',eq(r.map(x=>x[1]),['C2c','E','D2'])&&r[1][0]===6,r);
r=run([[5,{danger:true}],[5,{danger:true,fight:true}],[8,{}]]); ok('戦いながら場所を移れば、戻る先は今の場所',eq(r.map(x=>x[1]),['D2','E','C2c']),r);
r=run([[5,{near:true}],[5,{danger:true,near:true}]]); ok('敵が近いだけでは戦いの曲にしない',!r.some(x=>x[1]==='E'),r);
r=run([[5,{town:true}],[5,{town:true,defense:true}],[8,{town:true}]]); ok('町の防衛戦→町へ戻る',eq(r.map(x=>x[1]),['F2','E','F2']),r);
r=run([[5,{danger:true}],[5,{danger:true,fight:true}],[4,{dead:true}],[5,{}]]); ok('倒れたら止め、やり直したら場所の曲（待たない）',eq(r,[[0,'D2'],[5,'E'],[10,null],[14,'C2c']]),r);
r=run([[5,{region:'field'}],[5,{region:'mountain'}],[5,{danger:true,town:true}]]); ok('田園・山・危険（町より危険が先）',eq(r.map(x=>x[1]),['B2c','C3','D2']),r);
r=run([[5,{danger:true}],[5,{danger:true,fight:true}],[3,{title:true}],[5,{}]]); ok('戦いの途中で題名へ戻っても、待たない',eq(r,[[0,'D2'],[5,'E'],[10,'A4'],[13,'C2c']]),r);
{ const d=mu2Director(MU2_RULE,{story:'G'}); r=run([[4,{}],[4,{story:true}],[4,{story:true,fight:true}],[8,{}]],d); ok('物語の曲は戦いを隠さない',eq(r.map(x=>x[1]),['C2c','G','E','C2c']),r); }
{ const d=mu2Director(MU2_RULE,{normal:'A4'}); r=run([[5,{title:true}],[5,{}]],d); ok('探索も A4 なら、題名から続けて鳴らす（曲の要求が変わらない）',eq(r,[[0,'A4']]),r); }
// でたらめに動かしても守ること（決まった種の乱数）
let z=20261231; const rnd=()=>{ z=(Math.imul(z,1103515245)+12345)>>>0; return ((z>>>8)&0xffff)/65536; }; let v={start:0,noFight:0,late:0,flip:0,undef:0,rand:0}; const mr=Math.random; Math.random=()=>{ v.rand++; return mr(); };
for(let k=0;k<300;k++){ const d=mu2Director(); let f=F({title:true}), t=0, last=null, lastChange=-9, endFight=-99, prev=null; for(let i=0;i<900;i++){ t+=0.1; if(rnd()<0.05){ const q=rnd(); if(q<0.08) f=F({title:true}); else if(q<0.14) f=F({dead:true}); else f=F({fight:rnd()<0.4,defense:rnd()<0.1,danger:rnd()<0.4,town:rnd()<0.3,region:['normal','field','mountain'][Math.floor(rnd()*3)],near:rnd()<0.5}); }
    const p=d.update(f,t); const fight=(f.fight||f.defense)&&!f.title&&!f.dead; if(fight){ endFight=t; if(p.song!=='E') v.late++; } else if(p.song==='E'&&t-endFight>MU2_RULE.fightHold+0.11) v.noFight++; if(p.song===undefined) v.undef++; if(p.song!==last){ const calm=!fight&&last!=='E'&&last!==null&&last!=='A4'&&!f.title&&!f.dead; if(calm&&t-lastChange<MU2_RULE.areaHold-0.11&&prev&&prev!=='E') v.flip++; prev=last; last=p.song; lastChange=t; } } }
Math.random=mr; ok('300通り・計2万7千秒：戦い中は必ず戦いの曲',v.late===0,v); ok('同：戦いが無いのに戦いの曲が続かない',v.noFight===0,v); ok('同：場所の曲が2.5秒より短く入れ替わらない',v.flip===0,v); ok('同：曲が決まらない時が無い',v.undef===0,v); ok('同：乱数を使わない',v.rand===0,v);
console.log(`${n-bad}/${n}`); process.exit(bad?1:0);
