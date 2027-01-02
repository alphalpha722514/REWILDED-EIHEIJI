// MU-2B：混ぜた音。基準版・「今の曲」・「新しい曲」を、効果音と環境音も出したまま、同じ流れで録り、真の山・割れ・今の曲の一致を見る。
// 使い方：node mixcheck.cjs fight 出力フォルダ（猿5体と戦う40秒ずつ） ／ node mixcheck.cjs old 出力フォルダ（効果音・環境音なしで、基準版と「今の曲」の波形を比べる）
const L=require('./lib.cjs'), fs=require('fs'), path=require('path'), {spawnSync}=require('child_process'); const {sleep}=L; const [,,kind,dir]=process.argv; fs.mkdirSync(dir,{recursive:true}); const loud=kind==='fight';
async function rec(name,page,mode){ const mu=!!mode, pre=mu?'eiheiji_parMU2B_':'eiheiji_parCF1HS_', f=path.join(dir,name); const s=await L.serve({page}); const x=await L.open(s,{rec:f+'.raw',init:`localStorage.setItem('${pre}sound',JSON.stringify({v:1,se:${loud},bgm:true,amb:${loud},car:${loud}}));${mu?`localStorage.setItem('${pre}music',JSON.stringify({v:1,mode:'${mode}',vol:'high'}))`:''}`}); await L.begin(x,'complete'); await sleep(2500);
 if(loud){ await x.ev2("(()=>{ const s=stfSpot(6413,683); P.x=P._px=s.x; P.z=P._pz=s.z; for(let i=0;i<5;i++){ const a=i*1.25; const e=spawnEnemy('monkey',P.x+Math.sin(a)*3,P.z+Math.cos(a)*3,'duel',{aggro:true}); e.hp=e.maxHp=9999; } window.__hp=setInterval(()=>{ P.hp=P.maxHp; P.st=100; },100); })();0"); await x.p.mouse.move(520,215); for(let i=0;i<14;i++){ for(let k=0;k<3;k++){ await x.p.mouse.click(520,215); await sleep(230); } await x.p.keyboard.press('k'); await sleep(900); } } else { await x.p.evaluate(()=>{ window.requestAnimationFrame=()=>0; }); /* 描くのを止める：今の曲は、画面が重いと拍が揺れる作りなので、止めないと基準版どうしでも合わない */ await sleep(22000); }
 const t=await x.ev2('AC.currentTime'); const e=x.errs.filter(e=>!/404/.test(e)); await x.close(); await s.close(); return {name,t,err:e.slice(0,2)}; }
(async()=>{ const P=[['base','previews/par-cf1hs/index.html',null],['old',L.PAGE,'old'],...(loud?[['new',L.PAGE,'auto']]:[['base2','previews/par-cf1hs/index.html',null]])]; const r=await Promise.all(P.map(a=>rec(...a))); console.log(JSON.stringify(r)); const py=`
import numpy as np,sys
SR=48000
def raw(n): x=np.fromfile('${dir}/'+n+'.raw','<i2'); return x[:len(x)//2*2].reshape(-1,2)/32768.0
def tp(x):
    m=0.0
    for i in range(0,len(x),SR*5):
        y=x[max(0,i-256):i+SR*5+256]; n=len(y); F=np.fft.rfft(y,axis=0); G=np.zeros((n*2+1,2),complex); G[:len(F)]=F; z=np.fft.irfft(G,n*4,axis=0)*4; m=max(m,float(np.abs(z[512:-512]).max()))
    return round(20*np.log10(m+1e-12),2)
if '${kind}'=='fight':
    for n in ('base','old','new'):
        x=raw(n); print(n,'秒',round(len(x)/SR,1),'真の山',tp(x),'dBTP','割れた標本',int((np.abs(x)>=32767/32768).sum()))
else:
    # 今の曲は、画面が重いと拍が少しずれる作りなので、0.8秒ずつ、いちばん合う所を探して引き算する。基準版どうし（base2）のばらつきと並べる
    def comp(a,b):
        N=1<<21; A=np.fft.rfft(a,N); R=[]; L=int(SR*.8); f=np.fft.rfftfreq(L); cs=np.concatenate([[0],np.cumsum(a*a)])
        for t in np.arange(10,len(b)/SR-3,.8):
            w=b[int(t*SR):int(t*SR)+L]; p=(w*w).sum()
            if p<1e-4: continue
            c=np.fft.irfft(A*np.conj(np.fft.rfft(w,N)),N)[:len(a)-L]; e=cs[L:L+len(c)]-cs[:len(c)]; k=int(np.argmax(np.where(e>p*.2,c/np.sqrt(e+1e-9),0))); best=(99,0)
            for d in (-1,0,1):
                s=a[max(0,k+d):max(0,k+d)+L]; S=np.fft.rfft(s)
                for q in np.linspace(-.5,.5,11):
                    z=np.fft.irfft(S*np.exp(2j*np.pi*f*q),L); g=(z*w).sum()/((z*z).sum()+1e-12); r=10*np.log10(((w-g*z)[300:-300]**2).sum()/(w[300:-300]**2).sum()+1e-9); best=min(best,(r,g))
            R.append(best)
        r=np.array(R); return len(r),'残り 中央',round(float(np.median(r[:,0])),1),'dB・合った割合(-25dB 以下)',round(float((r[:,0]<-25).mean()),2),'大きさの比 中央',round(float(np.median(r[:,1])),4)
    print('基準版 対 基準版：',*comp(raw('base').mean(1),raw('base2').mean(1))); print('基準版 対 今の曲：',*comp(raw('base').mean(1),raw('old').mean(1)))
`; console.log(spawnSync('python3',['-c',py],{encoding:'utf8'}).stdout.trim()); })().catch(e=>{ console.log('FAIL '+String(e.stack||e).slice(0,400)); process.exit(1); });
