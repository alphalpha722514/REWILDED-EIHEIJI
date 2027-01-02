// MU-2B：故意に壊した版を作り、検査が見つけるかを確かめる。使い方：node broken.cjs [番号,…|i/m（分けて流す）]
// B：[壊し方, 元の字, 替える字, 見つけるはずの検査の組]。守りが二重・三重の所は、[元の字,…]・[替える字,…] で全部外す（1か所だけでは害が出ない）。same＝ゲームの中身の比較（same.py）
const path=require('path'), fs=require('fs'), os=require('os'), {spawnSync}=require('child_process');
const B=[
 ['曲が鳴らない（表示だけ替わる）',"s.loopEnd=d.nat.le; } s.connect(d.g);","s.loopEnd=d.nat.le; } ",'story'],
 ['違う曲が鳴る',"s.buffer=bufs[id]; d.nat=","s.buffer=Object.values(bufs)[0]; d.nat=",'story'],
 ['前の曲が消えずに重なる',"d.st='out'; fade(d,v,0,t,dur,c||E.curve);","d.st='out'; fade(d,v,v,t,dur,c||E.curve);",'story'],
 ['遅れて届いた古い曲が鳴る',["if(gen!==E.gen){ log('遅れて届いた曲は使わない',{id}); return; } if(!E.paused) begin(id,gen);","const need=id=>id===E.want","const keep=new Set([E.want,"],["if(!E.paused) begin(id,E.gen);","const need=id=>true||id===E.want","const keep=new Set([...Object.keys(bufs),E.want,"],'fail'],
 ['BGM を切った後も鳴る',"const silent=()=>document.hidden||!SND.bgm;","const silent=()=>false;",'control'],
 ['端末が音を止めても、何も言わない',"const dead=()=>AC&&(AC.state!=='running'||stall>1.5);","const dead=()=>false;",'control'],
 ['ゲームの時間で数える',"const real=()=>performance.now()/1000;","const real=()=>S.time;",'clock'],
 ['読み取りで乱数を使う',"const real=()=>performance.now()/1000;","const real=()=>(Math.random(),performance.now()/1000);",'same'],
 ['読み取りで敵に触る',"const h=e.lastHit??-99, was=seen.get(e);","const h=e.lastHit??-99, was=seen.get(e); e.cd=(e.cd||0)+.0001;",'same'],
 ['強攻撃が前の版になる',"if(C.mode!=='old'&&C.mode!=='off'){ if(silent())","if(C.mode==='auto') __cf1h.set(true,__HS.fix); if(C.mode!=='old'&&C.mode!=='off'){ if(silent())",'same'],
 ['前の版の保存に書く',"\"eiheiji_parMU2B_equipQuality\",\"eiheiji_parMU2B_music\"]);","\"eiheiji_parMU2B_equipQuality\",\"eiheiji_parMU2B_music\",\"eiheiji_parCF1HS_sound\"]); setTimeout(()=>localStorage.setItem('eiheiji_parCF1HS_sound','x'),3000);",'save'],
 ['今のゲームの曲が残る',"door(C.mode==='old'?1:0);","door(1);",'old'],
 ['曲が大きすぎる',"(tracks[id].db+(tracks[id].mix||0))/20","(tracks[id].db+(tracks[id].mix||0)+6)/20",'story'],
 ['くり返しで頭に戻る（0秒から）',"s.loopStart=d.nat.ls;","s.loopStart=0;",'seam'],
 ['近くにいるだけで戦いの曲',"if(MU2B_FIGHT.has(e.state)) come=true;","come=true;",'near'],
 ['穏やかな曲が、すぐ替わる',"(CALM.has(d.area)?rule.dwell:rule.stay)-(t-d.since):0;","0:0;",'dwell'],
 ['戦いの曲が、ゆっくり入る',"fight:{out:0.6,inn:0.35}","fight:{out:0.6,inn:2.5}",'story'],
 ['戦いの後、すぐ戻る',"fightHold:4,","fightHold:0.5,",'again'],
 ['選んだ曲の名前を、鳴っている曲として出す',"const l=E.lead(), id=l&&l.id, a=C.mode==='auto'","const l=E.lead(), id=E.want, a=C.mode==='auto'",'fail'],
 ['乱れた末尾を、そのまま使う',"const g=L.find(q=>q[1]<-20)||","const g=L[0]||",'safari'],
 ['戻ると二重に鳴る',"s.stop(t+0.07);","0;",'control'],
 ['同じ曲を頼まれるたびに、頭から鳴らす',["if(id===E.want&&!o.force) return false;","const same=m==='auto'&&C.mode==='auto'&&gate&&!broken,","if(l0&&l0.id===id&&l0.st==='on'&&!o.force){"],["","const same=false,","if(false){"],'again'],
 ['読めない時に、ゲームが止まる',"setInterval(()=>safe(()=>tick()),200);","setInterval(()=>{ tick(); if(E&&Object.keys(E.err).length) throw new Error('読めない'); },200);",'fail'],
 ['倒れても曲が続く',"const id=cat==='dead'||cat==='wait'?null:song[cat]","const id=cat==='wait'?null:cat==='dead'?'F3':song[cat]",'night'],
 ['夜の曲が鳴らない',"f.night=f31Night()&&!f10Story();","f.night=false;",'night'],
 ['復号が返って来ないと、ずっと待つ',"),15000); })]);","),9e8); })]);",'hang'],
 ['広げる曲の数を守らない',"await room(id);","",'race'],
 ['先に音の仕組みを作る（今の曲が漏れる）',"if(!same){ C.mode=m; broken=''; } audioInit(); wake(true); if(same||(!had&&gate)){ keep(); show(); return; }","audioInit(); wake(true); if(!same){ C.mode=m; broken=''; } if(same){ keep(); show(); return; }",'leak'],
 ['敵の攻めを見落とす（追う行動だけ見る）',"const MU2B_FIGHT=new Set(['chase','kite','tuskRec','recover',...ATK_ST]);","const MU2B_FIGHT=new Set(['chase']);",'states'],
 ['光明寺の危険を見ない',"if(zoneNow==='danger'&&!kami){","if(false){",'kom'],
 ['建物の中で、場所が決まらない',"(inside&&!hq&&!P3A.ret)","(inside&&!hq)",'inside'],
 ['「音を戻す」が効かない',"{ quiet=0; E.again(); }","{ quiet=0; }",'inside'],
 ['当てた時をゲームの時間で数える',"if(!f.defense&&(come||t-(M.hit??-99)<A.recent)){","if(!f.defense&&(come||enemies.some(e=>S.time-(e.lastHit??-99)<4))){",'clock'],
 ['選んだ物を覚えない',",\"eiheiji_parMU2B_music\"]);","]);",'blocked'],
];
const edit=k=>h=>{ const [n,a,b]=B[k-1], A=[].concat(a), Z=[].concat(b); A.forEach((a,i)=>{ if(h.split(a).length!==2) throw new Error(`壊せない ${k} ${n} ${i} ${h.split(a).length-1}`); h=h.replace(a,()=>Z[i]); }); return h; };
module.exports={B,edit}; if(require.main===module){ const q=process.argv[2]||'0/1'; const pick=q.includes('/')?(([i,m])=>B.map((_,k)=>k+1).filter(k=>k%m===i))(q.split('/').map(Number)):q.split(',').map(Number); let hit=0; const ROOT=path.resolve(__dirname,'../..');
 for(const k of pick){ const [n,,,g]=B[k-1]; let out, found; if(g==='same'){ const f=path.join(os.tmpdir(),`mu2b-broken-${k}.html`); fs.writeFileSync(f,edit(k)(fs.readFileSync(path.join(ROOT,'previews/par-mu2b/index.html'),'utf8'))); const r=spawnSync('python3',['-B',path.join(__dirname,'same.py'),f,f+'.json','--n=1','--only=受付｜NH0・ふつう,動く敵｜猿3・連打と強'],{encoding:'utf8',timeout:200000}); out=(r.stdout||'')+(r.stderr||''); found=/違う [1-9]/.test(out)&&!/例外 \['/.test(out); fs.rmSync(f,{force:true}); fs.rmSync(f+'.json',{force:true}); }
  else { const r=spawnSync('node',[path.join(__dirname,'check.cjs'),g],{encoding:'utf8',env:{...process.env,MU2B_BREAK:String(k),MU2B_KEEP:''},timeout:300000}); out=(r.stdout||'')+(r.stderr||''); found=/^FAIL/m.test(out)&&!/壊せない/.test(out); }
  if(found) hit++; console.log((found?'見つけた ':'見逃した ')+k+' '+n+'  '+((out.match(/^(FAIL|違う).*/m)||[''])[0]).slice(0,170)); } console.log(`故意に壊した版 ${hit}/${pick.length}`); process.exit(hit===pick.length?0:1); }
