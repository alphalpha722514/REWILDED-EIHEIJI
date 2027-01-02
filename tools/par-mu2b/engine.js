// MU-2B の再生の本体。MU-2A の部品（tools/par-mu2a/engine.js。検証済み・変えていない）の写しに、次の物だけを足した。
//  1 新しい6曲は、1本の音源を loopStart→loopEnd で正確にくり返す（native）。前からの曲は MU-2A の「重ねてつなぐ」まま
//  2 広げた曲のつなぎ目を、実際の標本で確かめる（seam）。端末の復号で末尾が乱れていれば、つなぎ目を 20〜100ミリ秒だけ手前へ移す
//  3 届いた曲（圧縮のまま）は、新しい方から 5曲まで持つ  4 <audio> で流す予備の方式は、つなぎ目が合わず MU-2A で不合格だったので外した
// 時計は AudioContext の時計だけ。ゲームの dt・乱数・状態には触れない。共有の AudioContext は、止めない・作り直さない・閉じない
function mu2bEngine({ctx,out,tracks,base,fetchImpl,onLog}){
  const E={ctx,tracks,curve:'equal',loop:'overlap',back:'cue',want:null,gen:0,paused:false,err:{},mem:{},loads:{},events:[],loops:0,sub:null,maxLive:0};
  const bus=ctx.createGain(); bus.gain.value=0; bus.connect(out); E.bus=bus;
  const EDGE=0.04;                              // 3本目が要る時に、いちばん古い音を消し切る長さ
  const now=()=>ctx.currentTime;
  // 端末は少し先の音まで作り終えているので、それより先の時刻に予約する（遅れると、始まりとくり返しの拍がずれる）
  const ahead=()=>Math.min(0.12,Math.max(0.02,(ctx.baseLatency||0.02)*2+0.01));
  const log=(ev,o)=>{ const e={t:+now().toFixed(3),ev,...o}; E.events.push(e); if(E.events.length>600) E.events.splice(0,200); if(onLog) onLog(e); };
  E.log=log;
  const mkDeck=k=>{ const g=ctx.createGain(); g.gain.value=0; g.connect(bus); return {k,g,id:null,st:'free',f:{t:0,d:0,a:0,b:0,c:'linear'}}; };
  const D=[mkDeck(0),mkDeck(1)]; E.decks=D;

  // ---- 音の大きさの移り変わり（途中からやり直しても、いまの大きさから続く） ----
  const shape=(c,x)=>c==='equal'?Math.sin(x*Math.PI/2):x;
  function level(d,t){ const f=d.f; if(t<=f.t) return f.a; if(f.d<=0||t>=f.t+f.d) return f.b; const x=(t-f.t)/f.d;
    return f.b>=f.a?f.a+(f.b-f.a)*shape(f.c,x):f.b+(f.a-f.b)*shape(f.c,1-x); }
  function fade(d,a,b,at,dur,c){ const p=d.g.gain; const t=Math.max(at,now()); d.f={t,d:dur,a,b,c}; p.cancelScheduledValues(0); p.setValueAtTime(a,now()); p.setValueAtTime(a,t);
    if(dur<=0){ p.setValueAtTime(b,t); return; } const N=c==='equal'?16:1; for(let i=1;i<=N;i++) p.linearRampToValueAtTime(level(d,t+dur*i/N),t+dur*i/N); }
  const gainOf=id=>Math.pow(10,(tracks[id].db+(tracks[id].mix||0))/20);

  // ---- 読み込み（必要な1曲と、次の候補だけ）。届いた中身のハッシュを照合する ----
  const bytes={}, seams={}, bufs={}, used=[]; E.seams=seams;
  // つなぎ目の前 30ミリ秒どうしの差（dB）。焼き込みが正しく復号できていれば、とても小さい
  function seam(b,T){ const R=b.sampleRate, n=Math.round(.03*R), diff=m=>{ const i=Math.round((T.le-m)*R), j=Math.round((T.ls-m)*R); if(i>b.length||j-n<0) return 99; let e=0, p=1e-12; for(let c=0;c<b.numberOfChannels;c++){ const x=b.getChannelData(c); for(let k=1;k<=n;k++){ const u=x[i-k]-x[j-k]; e+=u*u; p+=x[j-k]*x[j-k]; } } return 10*Math.log10(e/p+1e-12); };
    const m0=Math.max(0,T.le-b.duration); /* 44.1kHz では、復号した長さが1標本ほど短い。その分だけ手前で折り返す */ const L=[m0<1e-4?m0:0,.02,.04,.06,.1].map(m=>[m,diff(m)]); const g=L.find(q=>q[1]<-20)||L.slice().sort((a,b)=>a[1]-b[1])[0]; return {ls:T.ls-g[0],le:T.le-g[0],shift:+g[0].toFixed(6),db:+g[1].toFixed(1)}; }
  E.cache=()=>({bytes:Object.keys(bytes),decoded:Object.keys(bufs),decodedMiB:+(Object.values(bufs).reduce((s,b)=>s+b.length*b.numberOfChannels*4,0)/1048576).toFixed(1)});
  async function sha(buf){ if(!(globalThis.crypto&&crypto.subtle)) return null; const h=await crypto.subtle.digest('SHA-256',buf); return [...new Uint8Array(h)].map(v=>v.toString(16).padStart(2,'0')).join(''); }
  async function getBytes(id){ { const q=used.indexOf(id); if(q>=0) used.splice(q,1); used.push(id); while(used.length>5){ const o=used.shift(); if(o!==E.want) delete bytes[o]; } } if(bytes[id]) return bytes[id]; const t=tracks[id]; const ac=new AbortController(); let to=0; const alive=()=>{ clearTimeout(to); to=setTimeout(()=>ac.abort(),20000); }; alive();
    try{ const r=await (fetchImpl||fetch)(base+t.file,{signal:ac.signal}); if(!r.ok) throw new Error('読み込めません（HTTP '+r.status+'）'); let b; if(r.body&&r.body.getReader){ const q=[], rd=r.body.getReader(); let n=0; for(;;){ const {done,value}=await rd.read(); if(done) break; alive(); q.push(value); n+=value.length; } const u=new Uint8Array(n); n=0; for(const v of q){ u.set(v,n); n+=v.length; } b=u.buffer; } else b=await r.arrayBuffer();
      const h=await sha(b); if(h&&h!==t.sha) throw new Error('届いた曲の中身が違います'); if(!h&&b.byteLength!==t.bytes) throw new Error('届いた曲の大きさが違います');
      bytes[id]=b; log('届いた',{id,sha:h?h.slice(0,12):'照合できない環境',n:b.byteLength}); return b;
    }catch(e){ throw e.name==='AbortError'?new Error('20秒待っても続きが届きません'):e instanceof TypeError?new Error('通信できません'):e; } finally{ clearTimeout(to); } }
  const decode=b=>new Promise((ok,ng)=>{ const c=b.slice(0); const p=ctx.decodeAudioData(c,ok,e=>ng(e||new Error('decode'))); if(p&&p.catch) p.catch(ng); });
  // 広げるのは1曲ずつ。順番が来た時に、もう要らない曲なら広げない。広げている最中も含めて2曲までにするため、消えかけの曲が場所を取っていれば、早めに消してから広げる
  const need=id=>id===E.want||id===E.sub||(E.hint||[]).includes(id)||D.some(d=>d.st!=='free'&&d.id===id); let line=Promise.resolve(); E.opening=0; E.maxBuf=0;
  async function room(id){ const t0=performance.now(); while(need(id)){ trim(); if(Object.keys(bufs).filter(x=>x!==id).length<2) return; for(const d of D) if(d.st==='out'&&!d.tail){ if(performance.now()-t0>1500) stopDeck(d); else if(d.freeAt-now()>0.3) release(d,0.25,'linear'); } await new Promise(r=>setTimeout(r,50)); } }
  function load(id){ if(E.loads[id]) return E.loads[id];
    const p=(async()=>{ const b=await getBytes(id); const turn=line; let pass; line=new Promise(r=>{ pass=r; }); try{ await turn; if(bufs[id]) return; await room(id); if(!need(id)){ log('もう要らないので広げない',{id}); throw Object.assign(new Error('もう要らない曲'),{skip:true}); } const t0=performance.now(); let a; E.opening++; E.maxBuf=Math.max(E.maxBuf,Object.keys(bufs).length+1); let to; /* 返って来ない復号に、次の曲を待たせない。遅れて届いた物は捨てる */ try{ a=await Promise.race([decode(b),new Promise((_,ng)=>{ to=setTimeout(()=>ng(Object.assign(new Error('曲を開くのに15秒より長くかかりました'),{late:true})),15000); })]); }catch(e){ if(e.late) throw e; delete bytes[id]; throw new Error('曲を開けません（壊れている可能性）'); }finally{ clearTimeout(to); E.opening--; } bufs[id]=a; if(tracks[id].native) seams[id]=seam(a,tracks[id]); log('開いた',{id,ms:Math.round(performance.now()-t0),s:+a.duration.toFixed(4),hz:a.sampleRate,n:a.length,ch:a.numberOfChannels,...(tracks[id].native?{seam:seams[id]}:{})}); }finally{ pass(); }
      })().finally(()=>{ delete E.loads[id]; trim(); });
    E.loads[id]=p; return p; }
  const ready=id=>!!bufs[id];
  E.ready=ready;
  E.preload=id=>{ const h=id?[id]:[]; if(E.paused||(E.want&&!ready(E.want))||D.some(d=>d.st==='out'&&!d.tail&&d.id!==id)) return; if(E.hint&&E.hint[0]===h[0]&&(!id||ready(id)||E.loads[id])) return; E.hint=h; trim(); if(id&&!ready(id)&&!E.loads[id]&&!(E.err[id]&&now()<E.err[id].retry)) load(id).catch(e=>{ if(e.skip) return; E.err[id]={msg:e.message,retry:now()+20}; log('先読み失敗',{id,msg:e.message}); }); };
  function trim(){ const keep=new Set([E.want,E.sub,...(E.hint||[]),...D.filter(d=>d.st!=='free').map(d=>d.id)]);
    for(const id in bufs) if(!keep.has(id)){ delete bufs[id]; log('メモリーから外す',{id}); }
  }

  // ---- デッキの開始・停止 ----
  const pos=(d,t=now())=>{ if(d.st==='free') return 0; const r=d.off+Math.max(0,t-d.t0); return d.nat&&r>=d.nat.le?d.nat.ls+(r-d.nat.ls)%(d.nat.le-d.nat.ls):r; };
  E.laps=d=>{ if(!d||!d.nat) return E.loops; const r=d.off+Math.max(0,now()-d.t0); return r<d.nat.le?0:1+Math.floor((r-d.nat.le)/(d.nat.le-d.nat.ls)); };
  E.pos=pos;
  function stopDeck(d){ if(d.src){ try{ d.src.onended=null; d.src.stop(); }catch(e){} d.src.disconnect(); d.src=null; } d.st='free'; d.id=null; d.nat=null; d.tail=false; d.freeAt=0; d.f={t:0,d:0,a:0,b:0,c:'linear'}; d.g.gain.cancelScheduledValues(0); d.g.gain.setValueAtTime(0,now()); }
  function startDeck(d,id,off,at){ d.id=id; d.st='on'; d.tail=false; d.freeAt=0; d.off=off;
    { const s=ctx.createBufferSource(); s.buffer=bufs[id]; d.nat=tracks[id].native?{...seams[id]}:null; if(d.nat){ s.loop=true; s.loopStart=d.nat.ls; s.loopEnd=d.nat.le; } s.connect(d.g); at=Math.max(at,now()+ahead()); /* 重い準備の後で、時刻を読み直す */ s.start(at,off); d.src=s; }
    d.t0=at; E.maxLive=Math.max(E.maxLive,D.filter(x=>x.st!=='free').length); return at; }
  // 空きのデッキ。無ければ、消えかけの古い方を EDGE で消してから使う（同時に鳴るのは最大2本）
  function acquire(){ let d=D.find(x=>x.st==='free'); if(d) return {d,at:Math.max(now()+ahead(),d.busy||0)}; const t=now(); d=D.filter(x=>x.st==='out').sort((a,b)=>(b.tail?1:0)-(a.tail?1:0)||level(a,t)-level(b,t))[0]||D.find(x=>x!==lead()); cutSoft(d); return {d,at:d.busy}; }
  // 急に切ると音が割れるので、EDGE の間に下げてから止める
  function cutSoft(d){ const n0=now(), t=n0+ahead(), v=level(d,n0); if(d.src){ const g=ctx.createGain(), s=d.src; s.disconnect(); s.connect(g); g.connect(bus); g.gain.setValueAtTime(v,n0); g.gain.setValueAtTime(v,t); g.gain.linearRampToValueAtTime(0,t+EDGE-0.01); log('短く消す',{id:d.id,deck:d.k,at:+t.toFixed(6),v:+v.toFixed(5),d:EDGE-0.01}); s.stop(t+EDGE-0.005); s.onended=()=>{ s.disconnect(); g.disconnect(); }; d.src=null; } stopDeck(d); d.busy=t+EDGE; }
  function settle(){ const x=D.find(d=>d.st==='wait'); if(!x||x.t0>now()) return; x.st='on'; const o=D.find(d=>d!==x); if(o.st==='on') o.st='out'; E.loops++; log('くり返し',{id:x.id,n:E.loops+1,at:+x.t0.toFixed(6),gap:x.gap,late:x.late}); }
  const lead=()=>{ settle(); return D.find(d=>d.st==='on')||D.find(d=>d.st==='wait')||null; }; E.lead=lead;
  function release(d,dur,c){ if(d.st==='free') return; const t=now(), v=level(d,t); d.st='out'; fade(d,v,0,t,dur,c||E.curve); log('消す',{id:d.id,deck:d.k,at:+t.toFixed(6),v:+v.toFixed(5),d:dur,c:c||E.curve}); d.freeAt=t+dur+0.02; }
  // くり返しの予約を取り消し、鳴っている回をそのまま続ける（場面が変わった時）
  function unschedule(){ settle(); const x=D.find(d=>d.st==='wait'); if(!x) return; stopDeck(x); const o=D.find(d=>d!==x); if(o.st==='on'&&o.tail){ const t=now(); o.tail=false; o.freeAt=0; if(o.f.b===0) fade(o,level(o,t),gainOf(o.id),t,0.05,'linear'); } }
  function remember(d){ if(d&&d.id) E.mem[d.id]={pos:pos(d),at:now()}; }
  function startPos(id,from){ if(typeof from==='number') return from; const m=E.mem[id], T=tracks[id]; if(!m||from==='head') return 0; if(now()-m.at>120) return 0; if(m.pos>T.le-3) return 0;
    if(from==='pos') return m.pos; let c=0; for(const q of T.cues) if(q<=m.pos+0.05) c=q; return c; }

  // ---- 曲の要求。同じ曲なら何もしない（読み直さない・頭へ戻さない） ----
  E.request=(id,o={})=>{ if(id===E.want&&!o.force) return false; const prev=E.want; E.want=id; E.opt=o; const gen=++E.gen; E.sub=null; E.tries=0; log('要求',{id,from:prev,why:o.why||''}); trim();
    if(id===null){ unschedule(); const l=lead(); remember(l); for(const d of D) if(d.st==='on') release(d,o.out??1.5); return true; }
    if(E.paused){ return true; }
    attempt(id,gen); return true; };
  function attempt(id,gen){ const o=E.opt; const back=D.find(d=>d.id===id&&d.st==='out'&&!d.tail);
    if(back&&!o.force){ // まだ消え切っていない同じ曲へ戻る：鳴っている続きのまま、大きさだけ戻す
      unschedule(); const cur=lead(); if(cur&&cur!==back){ remember(cur); release(cur,o.out??1); } const t=now(), v=level(back,t); back.st='on'; back.freeAt=0; fade(back,v,gainOf(id),t,o.inn??0.6,E.curve); log('戻る',{id,deck:back.k,pos:+pos(back).toFixed(2),at:+t.toFixed(6),v:+v.toFixed(5),d:o.inn??0.6,c:E.curve}); return; }
    const l0=lead(); if(l0&&l0.id===id&&l0.st==='on'&&!o.force){ log('そのまま',{id}); return; } // 次の曲を待つ間に、鳴っている曲へ戻った
    if(ready(id)) return begin(id,gen);
    E.hint=[]; trim(); log('読み込み',{id}); load(id).then(()=>{ if(gen!==E.gen){ log('遅れて届いた曲は使わない',{id}); return; } if(!E.paused) begin(id,gen); }).catch(e=>{ if(gen!==E.gen) return; if(e.skip) return attempt(id,gen); fail(id,e,gen); }); }
  function fail(id,e,gen){ E.tries++; const wait=8*Math.pow(2,Math.min(3,E.tries-1)); E.err[id]={msg:e.message,retry:now()+wait}; log('失敗',{id,msg:e.message,retry:wait});
    if(!lead()){ const f=(E.opt.fallback||[]).find(x=>x!==id&&!E.err[x]); if(f){ E.sub=f; log('代わりの曲',{id:f,for:id}); load(f).then(()=>{ if(gen===E.gen&&!lead()&&!E.paused) begin(f,gen); }).catch(x=>{ if(x.skip) return; E.err[f]={msg:x.message,retry:now()+wait}; log('代わりも失敗',{id:f,msg:x.message}); }); } } }
  function begin(id,gen){ if(gen!==E.gen) return; const o=E.opt; if(!ready(id)){ log('準備が消えていた',{id}); if(id===E.want||id===E.sub) attempt(id,gen); return; } unschedule(); const cur=lead(); const seq=E.curve==='seq'; const c=E.curve==='seq'?'linear':E.curve;
    const outD=o.out??1, inD=cur?(o.inn??1):(o.inn0??0.05); if(cur){ remember(cur); release(cur,seq?Math.min(outD,0.6):outD,c); }
    const a=acquire(); const off=startPos(id,o.from||E.back); let at=a.at; if(seq&&cur) at=Math.max(at,now()+Math.min(outD,0.6)+0.03);
    at=startDeck(a.d,id,off,at); fade(a.d,0,gainOf(id),at,inD,c); if(id===E.want){ E.sub=null; delete E.err[id]; } E.blocked=null; E.loops=0; E.quietSince=0;
    log('始める',{id,...(a.d.nat?{ls:a.d.nat.ls,le:a.d.nat.le}:{}),off:+off.toFixed(6),at:+at.toFixed(6),d:inD,c,out:cur?cur.id:null,mode:seq?'順に':'重ねる',deck:a.d.k}); }

  // ---- くり返し：同じ曲の頭を、もう一方のデッキで鳴らし始める ----
  function loopNext(d){ if(d.tail||d.nat) return; const T=tracks[d.id]; const t=now(); const left=T.le-pos(d,t); const other=D.find(x=>x!==d);
    if(left>8) return; // 画面が数秒止まっても途切れないよう、8秒前に予約する
    if(!ready(d.id)||(left>0.5&&d.f.t+d.f.d>t)) return; // 入りの途中では予約しない（途中の大きさのまま固まるため）
    if(other.st!=='free'){ if(other.st!=='out') return; if(other.freeAt>t&&left>0.1) return; cutSoft(other); }
    const breath=E.loop==='breath', gap=breath?2.5:0; const le=Math.max(t+ahead(),other.busy||0,d.t0+(T.le-d.off)), v=gainOf(d.id); let at=le+gap;
    const room=Math.max(0.05,T.end-T.le-0.01), cut=breath?Math.min(2.2,room):Math.min(T.out,room), from=Math.max(t,le-(breath?0:(T.pre||0)));
    d.tail=true; fade(d,level(d,t),0,from,cut,'linear'); d.freeAt=from+cut+0.05;
    at=startDeck(other,d.id,0,at); other.st='wait'; other.gap=gap; other.late=+Math.max(0,t-(d.t0+T.le-d.off)).toFixed(3); fade(other,breath?0:v*T.from,v,at,breath?1.2:T.inn,'linear');
    log('くり返しの予約',{id:d.id,deck:other.k,at:+at.toFixed(6),from:+from.toFixed(6),cut,v0:v,f0:breath?0:T.from,fi:breath?1.2:T.inn}); }

  // ---- 見回り（100ミリ秒ごと） ----
  E.tick=()=>{ const t=now(); if(E.paused) return; settle(); for(const d of D){ if((d.st==='out'||d.tail)&&d.freeAt&&t>=d.freeAt){ log('止めた',{id:d.id,deck:d.k}); stopDeck(d); trim(); } }
    const l=lead(); if(l&&l.st==='on') loopNext(l);
    revive(); trim();
    if(E.want&&E.err[E.want]&&t>=E.err[E.want].retry&&!E.loads[E.want]&&!(l&&l.id===E.want)){ delete E.err[E.want]; log('もう一度読む',{id:E.want}); attempt(E.want,E.gen); } };

  // ---- 止める・戻す（共有の AudioContext は止めない） ----
  E.pause=()=>{ if(E.paused) return; const l=lead(); E.hold=l?{id:l.id,pos:l.st==='wait'||pos(l)>=tracks[l.id].le-0.05?0:pos(l)}:null; unschedule(); E.paused=true; for(const d of D){ if(d.st==='free') continue; if(d.src){ const n0=now(), t=n0+ahead(), v=level(d,n0); fade(d,v,0,t,0.06,'linear'); log('消す',{id:d.id,deck:d.k,at:+t.toFixed(6),v:+v.toFixed(5),d:0.06,c:'linear'}); const s=d.src; d.src=null; try{ s.stop(t+0.07); }catch(e){} s.onended=()=>s.disconnect(); d.st='free'; d.id=null; d.tail=false; d.busy=t+0.075; } else stopDeck(d); } log('止める（一時）',{id:E.hold&&E.hold.id,pos:E.hold&&+E.hold.pos.toFixed(2)}); };
  E.resume=()=>{ if(!E.paused) return; E.paused=false; const h=E.hold; E.hold=null; log('戻す',{id:E.want}); if(!E.want) return; E.opt={...E.opt,from:h&&h.id===E.want?h.pos:(E.opt&&E.opt.from),inn0:0.3}; attempt(E.want,E.gen); };
  // 音が出ていない時に、今の所から鳴らし直す
  E.again=()=>{ const l=lead(); log('鳴らし直す（押した）',{id:E.want}); if(l) E.jump(pos(l)); else if(E.want){ delete E.err[E.want]; attempt(E.want,++E.gen); } };
  E.jump=s=>{ const l=lead(); if(!l||E.paused) return; const id=l.id; E.opt={...E.opt,from:s,inn:0.08,out:0.08}; begin(id,E.gen); };
  E.setLoop=v=>{ if(v===E.loop) return; E.loop=v; if(!E.paused){ unschedule(); revive(); } };
  // 鳴っているはずの曲が無い時（静けさの最中に予約を取り消した時など）は、鳴らし直す
  function revive(){ if(E.want&&!E.paused&&!lead()&&!E.err[E.want]&&!E.loads[E.want]&&!(E.sub&&E.loads[E.sub])){ log('鳴らし直す',{id:E.want}); E.opt={...E.opt,from:'head'}; attempt(E.want,E.gen); } }
  E.volume=(v,dur=0.15)=>{ const p=bus.gain,t=now(); const c=p.value; p.cancelScheduledValues(t); p.setValueAtTime(c,t); p.linearRampToValueAtTime(v,t+dur); E.vol=v; };
  E.live=()=>D.filter(d=>d.st!=='free').map(d=>({deck:d.k,id:d.id,st:d.st,tail:!!d.tail,wait:d.st==='wait',pos:+pos(d).toFixed(2),gain:+level(d,now()).toFixed(3)}));
  E.dispose=()=>{ for(const d of D){ stopDeck(d); d.g.disconnect(); } bus.disconnect(); };
  return E;
}
if(typeof module!=='undefined') module.exports={mu2bEngine};
