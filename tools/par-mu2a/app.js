// MU-2A の画面。場面のボタン → 選曲の決まり → 再生の本体。始めるボタンを押すまで、音の仕組みは作らない。
(()=>{ const $=id=>document.getElementById(id), TR=MU2_DATA.tracks, LV=MU2_DATA.level, KEY='eiheiji_parMU2A_set';
const MODES=[['auto','新しい曲（場面に合わせる）'],['hand','新しい曲（自分で選ぶ）'],['old','今のゲームの曲'],['off','音楽なし']];
const PLACES=[['title','タイトル'],['normal','ふつうの探索'],['field','田園・川沿い'],['mountain','山・歴史のある場所'],['danger','危険な地域'],['town','復興した町']];
const set={mode:'auto',explore:'C2c',hand:'A4',vol:70,mute:false,loop:'overlap',back:'cue',curve:'equal',kind:MU2_DATA.level.kind||'buffer'};
const OK={mode:['auto','hand','old','off'],explore:['C2c','A4'],hand:Object.keys(TR),loop:['overlap','breath'],back:['cue','pos','head'],curve:['equal','linear','seq'],kind:['buffer','media']};
try{ const q=JSON.parse(localStorage.getItem(KEY)||'null'); if(q&&typeof q==='object'){ for(const k in OK) if(OK[k].includes(q[k])) set[k]=q[k]; if(Number.isFinite(q.vol)) set.vol=Math.max(0,Math.min(100,q.vol)); set.mute=q.mute===true; } }catch(e){}
const save=()=>{ try{ localStorage.setItem(KEY,JSON.stringify(set)); }catch(e){} };
const sim={place:'title',night:false,dead:false,fight:false,defense:false,near:false};
const facts=()=>({title:sim.place==='title',dead:sim.dead,fight:sim.fight,defense:sim.defense,danger:sim.place==='danger',town:sim.place==='town',region:sim.place==='field'||sim.place==='mountain'?sim.place:'normal',near:sim.near});
let ctx=null,out=null,ana=null,E=null,OLD=null,timer=null,started=false,userPause=false,held=false,dead=false,quietAt=0,lastMsg='',tour=null,oldQ=null;
let dir=mu2Director(MU2_RULE,{normal:set.explore}), plan=null;
const real=()=>performance.now()/1000, BASE=new URL('audio/',location.href).href;

// ---- 音の仕組み（押した時に作る。閉じられていたら作り直す） ----
function build(){ ctx=new (window.AudioContext||window.webkitAudioContext)(); out=ctx.createGain(); out.gain.value=0; ana=ctx.createAnalyser(); ana.fftSize=2048; out.connect(ana); ana.connect(ctx.destination);
  E=mu2Engine({ctx,out,tracks:TR,base:BASE}); E.kind=set.kind; E.curve=set.curve; E.loop=set.loop; E.back=set.back; E.volume(LV.new,0); OLD=mu2Old({ctx,out:(()=>{ const g=ctx.createGain(); g.gain.value=LV.old; g.connect(out); return g; })()});
  ctx.onstatechange=()=>{ E.log('音の仕組み',{state:ctx.state}); if(ctx.state==='closed') dead=true; paint(); }; dead=false; }
function level(d=0.12){ if(!ctx) return; const v=set.mute?0:Math.pow(set.vol/100,1.6), p=out.gain,t=ctx.currentTime; const c=p.value; p.cancelScheduledValues(t); p.setValueAtTime(c,t); p.linearRampToValueAtTime(v,t+d); }
function start(){ if(!ctx||dead||ctx.state==='closed'){ if(timer) clearInterval(timer); build(); dir.reset(); timer=setInterval(tick,100); } started=true; userPause=false; const p=ctx.resume(); if(p&&p.catch) p.catch(()=>{}); E.unlock(); level(); $('start').hidden=true; $('silent').hidden=true; $('card').hidden=false; $('ctl').inert=false; apply(); hold(); paint(); }

// ---- 選んだものを鳴らす ----
const OLDSONG={title:'題名の曲',day:'昼の曲',night:'夜の曲',battle:'戦いの曲',invasion:'襲撃の曲',boss:'強敵の曲',clear:'終章の曲'};
const oldScene=()=>sim.place==='title'?'title':sim.defense?'invasion':sim.fight?'battle':sim.night?'night':'day';
function apply(){ if(!started||held) return; const m=set.mode; if(m==='old'){ if(!OLD.on){ OLD.start(); } OLD.scene(oldScene()); } else if(OLD.on) OLD.stop();
  if(m==='auto') direct(true); else if(m==='hand'){ E.request(set.hand,{...MU2_RULE.sw.manual,why:'自分で選んだ',from:'head'}); } else E.request(null,{out:0.8,why:m==='old'?'今のゲームの曲を聞いている':'音楽なし'}); }
function direct(){ plan=dir.update(facts(),real()); const song=plan.song; E.request(song,{...plan.sw,why:plan.why,from:plan.from,fallback:song==='C2c'?['A4']:['C2c','A4']}); E.preload(plan.next); }
function hold(){ const h=document.hidden||userPause; if(!started) return; if(h&&!held){ held=true; E.pause(); if(OLD.on) OLD.stop(0.06); setTimeout(()=>{ if(held&&ctx.state==='running') ctx.suspend().catch(()=>{}); },260); }
  else if(!h&&held){ held=false; const p=ctx.resume(); if(p&&p.catch) p.catch(()=>{}); if(ctx.state==='running') back(); } }
function back(){ if(held) return; apply(); if(E.paused) E.resume(); } // 止めている間に選び直した曲を先に決めてから戻す（前の曲が漏れないように）
function tick(){ if(dead||!started) return; if(!held&&ctx.state==='running'){ if(E.paused) back(); if(set.mode==='auto') direct(); else plan=dir.update(facts(),real()); /* 聞きくらべの間も、場面の経過は数え続ける */ if(set.mode==='hand') E.preload(null); else if(set.mode==='old'){ if(!OLD.on) OLD.start(); OLD.scene(oldScene()); } E.tick(); } tourTick(); paint(); }

// ---- 本当に音が出ているか（出口の波形を見る） ----
const wave=new Float32Array(2048); function rms(){ if(!ana||ctx.state!=='running') return -120; if(ana.getFloatTimeDomainData) ana.getFloatTimeDomainData(wave); let s=0; for(const v of wave) s+=v*v; return 10*Math.log10(s/wave.length+1e-12); }
function status(){ if(!started) return {t:'',bad:false}; if(dead||ctx.state==='closed') return {t:'音の仕組みが閉じられました。',bad:true,wake:true}; if(userPause) return {t:'一時停止中です。',bad:false}; if(ctx.state!=='running') return {t:'端末が音を止めています。下のボタンで戻せます。',bad:true,wake:true};
  if(set.mute||set.vol===0) return {t:'音を消しています。',bad:false}; if(set.mode==='off') return {t:'音楽なしで比べています。',bad:false}; const vol=Math.pow(set.vol/100,1.6), raw=rms(), r=raw<-115?-120:raw-20*Math.log10(Math.max(1e-4,vol)), silent=()=>{ if(!quietAt) quietAt=real(); return real()-quietAt>2.5?{t:'音が出ていません。「つなぎ方を変えて比べる」の「鳴らし方」を変えてみてください。',bad:true}:{t:'音が出ているか、確かめています。',bad:false}; }; // 聞く音量を下げても、出ていないと間違えない
  if(set.mode==='old'){ if(r>-62){ quietAt=0; return {t:'今のゲームの曲を鳴らしています。',bad:false}; } return {...silent(),...(real()-quietAt>2.5?{t:'音が出ていません。'}:{})}; }
  if(E.want===null) return {t:'倒れている間は、曲を止めています。',bad:false}; const l=E.lead(), er=E.err[E.want]; if(E.blocked) return {t:'端末が再生を断りました（'+E.blocked+'）。',bad:true,wake:true};
  if(er&&!(l&&l.id===E.want)) return {t:'「'+TR[E.want].title+'」'+er.msg+'。'+(l?'「'+TR[l.id].title+'」を続けています。':'')+'もう一度読みに行きます。',bad:true}; if(!l) return {t:'「'+TR[E.want].title+'」を読み込んでいます。',bad:false};
  if(l.id!==E.want) return {t:'「'+TR[E.want].title+'」を読み込んでいます（それまで今の曲を続けます）。',bad:false}; if(l.st==='wait') return {t:'くり返しの間の、わざと置いた静けさです。',bad:false};
  const p=E.pos(l); if(r>-62){ quietAt=0; return {t:'音が出ています。',bad:false}; } if(TR[l.id].quiet.some(q=>p>=q[0]-0.3&&p<=q[1]+0.3)) return {t:'曲の中の、静かな所です。',bad:false}; return silent(); }

// ---- 通しで聴く ----
const TOUR=[['title',{},18,'タイトル'],['normal',{},26,'探索に出る'],['danger',{},20,'危険な地域に入る'],['danger',{fight:true},20,'獣に見つかり、戦いになる'],['danger',{},2.2,'いったん離れる（すぐ見つかる）'],['danger',{fight:true},14,'また戦いになる'],['danger',{},14,'獣を退け、静けさが戻る'],['normal',{},18,'探索へ戻る'],['town',{},28,'復興した町に着く']];
function tourTick(){ if(!tour) return; const t=real(); if(held||ctx.state!=='running'){ tour.seen=t; return; } tour.at!==null&&(tour.spent+=t-(tour.seen||t)); tour.seen=t; if(tour.at===null||tour.spent>=TOUR[tour.i][2]){ tour.i=tour.at===null?0:tour.i+1; if(tour.i>=TOUR.length){ tour=null; labels(); return; } tour.at=t; tour.spent=0; const s=TOUR[tour.i]; Object.assign(sim,{dead:false,fight:false,defense:false,near:false},s[1],{place:s[0]}); labels(); } }

// ---- 画面 ----
const mk=(box,list,cur,fn)=>{ const b=$(box); b.replaceChildren(...list.map(([v,t])=>{ const e=document.createElement('button'); e.type='button'; e.textContent=t; e.dataset.v=v; e.setAttribute('aria-pressed',String(v===cur())); e.addEventListener('click',()=>{ fn(v); labels(); }); return e; })); b._cur=cur; };
const pick=(k,f)=>v=>{ set[k]=v; save(); if(f) f(v); apply(); };
const stopTour=()=>{ tour=null; };
mk('mode',MODES,()=>set.mode,v=>{ stopTour(); pick('mode')(v); });
mk('place',PLACES,()=>sim.place,v=>{ stopTour(); sim.place=v; sim.dead=false; if(v==='title'){ sim.fight=sim.defense=sim.near=false; } });
mk('explore',[['C2c','C2c 里山の灯り'],['A4','A4 山の記憶']],()=>set.explore,pick('explore',v=>{ dir.songs.normal=v; }));
mk('loop',[['overlap','すぐ続ける'],['breath','ひと呼吸おく']],()=>set.loop,pick('loop',v=>{ if(E) E.setLoop(v); }));
mk('back',[['cue','区切りから'],['pos','続きから'],['head','頭から']],()=>set.back,pick('back',v=>{ if(E) E.back=v; }));
mk('curve',[['equal','重ねる（音量を保つ）'],['linear','重ねる（控えめ）'],['seq','順に入れ替える']],()=>set.curve,pick('curve',v=>{ if(E) E.curve=v; }));
mk('kind',[['buffer','先に読み切る（標準）'],['media','流しながら読む（予備）']],()=>set.kind,pick('kind',v=>{ if(E){ E.setKind(v); E.unlock(); } }));
const ACT=[['fight','戦い',['敵に見つかり、戦いが始まる','戦いが終わる']],['defense','防衛',['防衛戦・強敵が始まる','防衛戦・強敵が終わる']],['near','気配',['敵が近くにいる（気づかれていない）','敵が離れる']],['dead','倒れた',['倒れる','やり直す']],['night','夜',['夜にする','昼にする']]];
$('act').replaceChildren(...ACT.map(([k,,w])=>{ const e=document.createElement('button'); e.type='button'; e.dataset.v=k; e.addEventListener('click',()=>{ stopTour(); sim[k]=!sim[k]; if(k==='dead'&&sim.dead) sim.fight=sim.defense=sim.near=false; labels(); }); e._w=w; return e; }));
$('songs').replaceChildren(...Object.values(TR).map(t=>{ const r=document.createElement('div'); r.className='track'; const a=document.createElement('button'), b=document.createElement('button'); a.type=b.type='button'; a.dataset.v=t.id; const n=document.createElement('span'); n.textContent=t.id+' '+t.title; const s=document.createElement('small'); s.textContent=t.role; a.append(n,s); b.textContent='つなぎ目'; b.setAttribute('aria-label',t.title+'のつなぎ目を聴く');
  a.addEventListener('click',()=>{ set.hand=t.id; save(); apply(); labels(); }); b.addEventListener('click',()=>{ const same=E.lead()&&E.lead().id===t.id&&E.want===t.id; set.hand=t.id; save(); if(same) E.jump(t.le-7); else E.request(t.id,{...MU2_RULE.sw.manual,why:'つなぎ目を聴く',from:t.le-7,force:true}); labels(); }); r.append(a,b); return r; }));
function labels(){ for(const id of ['mode','place','explore','loop','back','curve','kind']) for(const e of $(id).children) e.setAttribute('aria-pressed',String(e.dataset.v===$(id)._cur()));
  for(const e of $('act').children){ const k=e.dataset.v; e.textContent=e._w[sim[k]?1:0]; e.setAttribute('aria-pressed',String(!!sim[k])); e.disabled=sim.place==='title'&&k!=='night'||sim.dead&&k!=='dead'&&k!=='night'; e.hidden=k==='night'&&set.mode!=='old'; }
  for(const r of $('songs').children) r.firstChild.setAttribute('aria-pressed',String(r.firstChild.dataset.v===set.hand));
  $('autoBox').hidden=set.mode==='hand'||set.mode==='off'; $('handBox').hidden=set.mode!=='hand'; $('fine').hidden=set.mode==='old'||set.mode==='off'; $('exploreRow').hidden=set.mode!=='auto'; $('mute').textContent=set.mute?'音を出す':'音を消す'; $('mute').setAttribute('aria-pressed',String(set.mute)); $('pause').textContent=userPause?'続ける':'一時停止'; $('vol').value=set.vol;
  $('modeNote').textContent={auto:'場面のボタンを押すと、決まりに従って曲が変わります。',hand:'9曲を直接選べます。「つなぎ目」は、くり返す所の7秒前から鳴らします。',old:'本編から抜き出した今の曲です。新しい曲と、聞こえる大きさをそろえてあります。今のゲームには、危険な地域・復興した町・田園・山の区別はありません。',off:'音を止めています。'}[set.mode]; $('tour').textContent=tour?'通しで聴くのをやめる':'通しで聴く（約2分40秒）'; paint(); }
const fmt=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
const put=(id,t)=>{ const e=$(id); if(e.textContent!==t) e.textContent=t; }; // 変わった時だけ書く（読み上げが何度も読まないように）
let paintAt=0; function paint(){ if(!started) return; const s=status(), l=E.lead(); const old=set.mode==='old'; put('song',old?'今のゲームの曲：'+(OLDSONG[OLD.cur]||''):l?l.id+' '+TR[l.id].title:'（曲は鳴っていません）');
  put('why',set.mode==='auto'&&plan?plan.why+(plan.wait?'：'+plan.wait:''):set.mode==='hand'?'自分で選んだ曲':''); const p=l&&!old?Math.max(0,E.pos(l)):0, le=l?TR[l.id].le:1; $('barIn').style.width=l&&!old?Math.min(100,p/le*100)+'%':'0'; put('time',l&&!old?fmt(p)+' / '+fmt(le):''); put('loopN',l&&!old?(E.loops+1)+'回目':''); const r=rms(); $('meterIn').style.width=Math.max(0,Math.min(100,(r+60)/50*100))+'%';
  put('state',s.t); $('state').className=s.bad?'bad':''; $('wake').hidden=!s.wake; $('silent').hidden=!s.bad; put('nextNote',set.mode==='auto'&&plan?(sim.near&&!sim.fight?'敵が近くにいるだけでは、曲は変わりません。':plan.next?'次に鳴りそうな曲：'+plan.next+' '+TR[plan.next].title+(E.ready(plan.next)?'（準備ができています）':''):''):''); put('tourNote',tour?(tour.i+1)+'/'+TOUR.length+'　'+TOUR[tour.i][3]:'題名→探索→危険→戦い→静けさ→町を、自動で進めます。');
  if($('tech').open&&real()-paintAt>0.5){ paintAt=real(); $('dump').textContent=JSON.stringify(state(),null,1)+'\n\n'+E.events.slice(-40).reverse().map(e=>JSON.stringify(e)).join('\n'); } }
const state=()=>({mode:set.mode,scene:plan&&plan.cat,want:E&&E.want,playing:E?E.live():[],next:plan&&plan.next,why:plan&&plan.why,wait:plan&&plan.wait,ctx:ctx&&ctx.state,rate:ctx&&ctx.sampleRate,kind:E&&E.kind,held,old:OLD&&OLD.on?OLD.cur:null,err:E&&E.err,cache:E&&E.cache(),maxLive:E&&E.maxLive,db:+rms().toFixed(1),msg:started?status().t:'',set:{...set},sim:{...sim}});
$('start').addEventListener('click',start); $('wake').addEventListener('click',()=>{ start(); if(E.paused&&ctx.state==='running') back(); });
$('pause').addEventListener('click',()=>{ userPause=!userPause; if(!userPause){ E.unlock(); } hold(); labels(); }); $('mute').addEventListener('click',()=>{ set.mute=!set.mute; save(); level(); labels(); });
$('vol').addEventListener('input',e=>{ set.vol=+e.target.value; save(); level(); }); $('tour').addEventListener('click',()=>{ if(tour) tour=null; else { if(set.mode!=='old') { set.mode='auto'; save(); } tour={i:0,at:null,spent:0,seen:0}; } apply(); labels(); });
$('copy').addEventListener('click',()=>{ const t=JSON.stringify({state:state(),ua:navigator.userAgent,events:E.events}); (navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>{ $('copy').textContent='コピーしました'; },()=>{ $('dump').textContent=t; }); });
document.addEventListener('visibilitychange',hold); addEventListener('pagehide',()=>{ if(started&&!held){ held=true; E.pause(); if(OLD.on) OLD.stop(0.02); } }); addEventListener('pageshow',e=>{ if(e.persisted) hold(); });
window.MU2={state,set,sim,rule:MU2_RULE,get E(){ return E; },get ctx(){ return ctx; },get out(){ return out; },labels,get plan(){ return plan; }}; labels(); })();
