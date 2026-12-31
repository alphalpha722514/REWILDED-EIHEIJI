// 故意に壊した版を、検査が見つけられるか。使い方：node broken.cjs [番号の始め 終わり]（何も付けないと全部）  並べて回す数は JOBS（始めは3）
const fs=require('fs'), os=require('os'), path=require('path'), {spawn}=require('child_process'); const L=require('./lib.cjs'); const HTML=fs.readFileSync(path.join(L.PAGE,'index.html'),'utf8');
const D2='REWILDED_EIHEIJI_MU1D_D2_Mori_no_Kyoukai.mp3', C3='REWILDED_EIHEIJI_MU1E_C3_Satoyama_no_Kokoro.mp3';
const B=[ // [名前, 検査の組, 不合格になるはずの項目, [[元, 壊した後], …]]
 ['今のゲームの曲が残る','oldnew',/今の曲は(残らない|聞こえない)/,[['stop(d=0.6){ if(!AU.ok) return;','stop(d=0.6){ return;']]],
 ['画面の表示だけ切り替わる','identity',/録音の波形が一致/,[['s.buffer=bufs[id];','s.buffer=(window.__b=window.__b||bufs[id]);']]],
 ['違う曲のファイルを鳴らす','identity',/D2 .*録音の波形が一致/,[[`"file":"${D2}"`,`"file":"${C3}"`],['if(h&&h!==t.sha)','if(false)']]],
 ['音が出ない','identity',/録音の波形が一致/,[['E.volume(LV.new,0);','E.volume(0,0);']]],
 ['再生を断られても知らせない','blocked',/理由と「音を戻す」/,[["log('再生を断られた',{id,msg:e.name}); E.blocked=e.name;",''],['.catch(e=>{ E.blocked=e.name; }); }','.catch(e=>{}); }']]],
 ['3曲が同時に鳴る','race',/2本まで/,[['const D=[mkDeck(0),mkDeck(1)];','const D=[mkDeck(0),mkDeck(1),mkDeck(2)];'],['const outD=o.out??1,','const outD=6,']]],
 ['遅れて届いた曲が鳴り出す','race',/遅れて届いた曲は鳴らさない/,[["if(gen!==E.gen){ log('遅れて届いた曲は使わない',{id}); return; }","if(gen!==E.gen) log('遅れて届いた曲は使わない',{id});"],['if(gen!==E.gen) return; const o=E.opt;','const o=E.opt;'],['if(!keep.has(id)){ delete bufs[id];','if(false){ delete bufs[id];']]],
 ['音を消しても鳴る','control',/音を消している間は/,[['const v=set.mute?0:Math.pow','const v=Math.pow']]],
 ['乱数を使う','identity',/乱数を使わない/,[['E.tick(); }','Math.random(); E.tick(); }']]],
 ['本編のセーブの鍵に書く','identity',/研究用の鍵だけ/,[['localStorage.setItem(KEY,JSON.stringify(set));',"localStorage.setItem(KEY,JSON.stringify(set)); localStorage.setItem('eiheiji_vs_beasts_v010','x');"]]],
 ['同じ曲の要求で頭へ戻る','story',/頭へ戻らない|聞こえた曲の順|戦い/,[['if(id===E.want&&!o.force) return false;',''],["if(l0&&l0.id===id&&l0.st==='on'&&!o.force){ log('そのまま',{id}); return; }",'']]],
 ['くり返さない','seamA',/くり返した/,[["if(l&&l.st==='on') loopNext(l);",'']]],
 ['戦いの終わりを待たない','story',/また戦っても頭へ戻らない|4秒待って/,[['fightHold:4','fightHold:0']]],
 ['場所が落ち着くのを待たない','story',/2.5秒落ち着いて/,[['areaHold:2.5','areaHold:0']]],
 ['敵が近いだけで戦いの曲','story',/聞こえた曲の順/,[['fight:sim.fight,','fight:sim.fight||sim.near,']]],
 ['画面を離れても止めない','control',/画面を離れると止まる/,[['const h=document.hidden||userPause','const h=userPause']]],
 ['戻ると二重に鳴る','control',/録音でも1本だけ|一時停止/,[["try{ s.stop(t+0.07); }catch(e){} s.onended=()=>s.disconnect(); d.st='free';","s.disconnect(); s.connect(bus); d.st='free';"]]],
 ['代わりの曲が無い','fail2',/代わりの曲/,[["fallback:song==='C2c'?['A4']:['C2c','A4']",'fallback:[]']]],
 ['代わりの曲を、鳴らす前に捨てる','fail2',/代わりの曲/,[['E.want,E.sub,...','E.want,...'],["if(!ready(id)){ log('準備が消えていた',{id}); if(id===E.want||id===E.sub) attempt(id,gen); return; }",'']]],
 ['素材の差を掛けない','identity',/素材の差どおり/,[['const gainOf=id=>Math.pow(10,tracks[id].db/20);','const gainOf=id=>1;']]],
 ['読めないと前の曲も止まる','fail',/前の曲が続き|無音にならない/,[["log('失敗',{id,msg:e.message,retry:wait});","log('失敗',{id,msg:e.message,retry:wait}); for(const d of D) stopDeck(d);"]]],
 ['二度と読み直さない','fail',/自分で読み直して/,[["log('もう一度読む',{id:E.want}); attempt(E.want,E.gen);",'']]],
 ['押す前に鳴らす','identity',/始める前/,[["labels(); })();\n","labels(); start(); })();\n"]]],
 ['つなぎ目が0.06秒ずれる','seamA',/決めた位置/,[['buf?d.t0+(T.le-d.off):t+Math.max(0,left))','buf?d.t0+(T.le-d.off)+0.06:t+Math.max(0,left))']]],
 ['大きすぎる','identity',/素材の差どおり|割れない/,[['E.volume(LV.new,0);','E.volume(2.2,0);']]],
 ['入れ替えで、ぷつ音が出る','race',/急な段差/,[["fade(d,v,0,t,dur,c||E.curve);","fade(d,v,0,t+0.2,0,'linear');"],['g.gain.linearRampToValueAtTime(0,t+EDGE-0.01);','']]],
 ['倒れても曲が続く','story',/倒れた：曲が消える/,[["cat==='dead'?null:S[cat]","cat==='dead'?S.danger:S[cat]"]]],
 ['始めに9曲まとめて読む','identity',/まとめて読まない/,[["log('要求',{id,from:prev,why:o.why||''});","log('要求',{id,from:prev,why:o.why||''}); if(gen===1) for(const x in tracks) getBytes(x);"]]],
 ['広げた曲を捨てない','identity',/広げたままの曲は2つまで/,[["if(!keep.has(id)){ delete bufs[id]; log('メモリーから外す',{id}); }",'if(false){}']]],
 ['戦いの曲が2秒遅れる','story',/1秒以内に/,[['const a=acquire(); const off=startPos','const a=acquire(); a.at+=id===\'E\'?2:0; const off=startPos']]],
 ['くり返しで音が抜ける','seamC',/無音の穴|決めた位置/,[["startDeck(other,d.id,0,at); other.st='wait';","startDeck(other,d.id,0,at+1.5); other.st='wait';"],['fade(d,level(d,t),0,from,cut,\'linear\')','fade(d,level(d,t),0,from-0.5,0.1,\'linear\')']]],
];
(async()=>{ const a=+(process.argv[2]||1), z=+(process.argv[3]||B.length), jobs=+(process.env.JOBS||3); let hit=0,tot=0; const root=fs.mkdtempSync(path.join(os.tmpdir(),'mu2a-broken-')); const q=B.map((b,i)=>[i+1,b]).filter(([i])=>i>=a&&i<=z);
 const one=async([i,[name,g,want,ch]])=>{ tot++; let h=HTML; for(const [x,y] of ch){ const n=h.split(x).length-1; if(n!==1){ console.log(`FAIL ${i} ${name}：壊す所が ${n} か所：${x.slice(0,50)}`); return; } h=h.replace(x,()=>y); } const d=path.join(root,String(i)); fs.mkdirSync(d); fs.writeFileSync(path.join(d,'index.html'),h); fs.symlinkSync(path.join(L.ROOT,'previews/par-mu2a/audio'),path.join(d,'audio')); const out=await new Promise(k=>{ let t=''; const c=spawn('node',[path.join(__dirname,'check.cjs'),g],{env:{...process.env,MU2A_DIR:d}}); c.stdout.on('data',x=>t+=x); c.stderr.on('data',x=>t+=x); c.on('close',()=>k(t)); }); const f=out.split('\n').filter(l=>l.startsWith('FAIL')); const m=f.filter(l=>want.test(l)); if(m.length) hit++; console.log(`${m.length?'見つけた':'見逃した'} ${i} ${name}（${g}：不合格 ${f.length}）  ${(m[0]||f[0]||'').slice(5,170)}`); };
 const next=async()=>{ while(q.length) await one(q.shift()); }; await Promise.all(Array.from({length:jobs},next)); fs.rmSync(root,{recursive:true,force:true}); console.log(`故意に壊した版 ${hit}/${tot}`); process.exit(hit===tot?0:1); })();
