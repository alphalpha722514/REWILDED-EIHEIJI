# 記録の骨・鉈・鞘の行列（168点）と、変わらない形だけから、正式な検査の全16部位を自分の numpy で計算し直す（mesh-check.js の仕様を読んで別に書いた）
import json,gzip,base64,hashlib,numpy as np,collections,sys
sha=lambda b:hashlib.sha256(b).hexdigest(); gz=lambda p: json.loads(gzip.open('docs/par/'+p).read())
T=json.load(open(sys.argv[1])); n,c,F=gz('arqa-r/node.json.gz'),gz('arqa-r/chromium.json.gz'),gz('arqa-f/chromium.json.gz'); m=json.load(open('docs/par/arqa-r/manifest.json'))
raw=[{k:np.frombuffer(base64.b64decode(v),'<f4').reshape(-1,3) for k,v in x['arrays'].items() if k=='position'} for x in F['cases']['D-early']['stage']['meshes']][1:]
C=.012
pos=np.array(T['pos'],float).reshape(-1,3); si=np.array(T['si']).reshape(-1,4); sw=np.array(T['sw'],float).reshape(-1,4)
BI=[np.array(x).reshape(4,4).T for x in T['bi']]; bind=np.array(T['bind']).reshape(4,4).T; bindI=np.linalg.inv(bind)
vols={k:{'mn':np.array(v['mn']),'dims':v['dims'],'arr':np.array(v['dist'],np.uint8).reshape(v['dims'])} for k,v in {**T['vols'],'sheath':T['sheath']}.items()}
rec=n['paths']['strict-edge'][0]['volumes']; print('格子の実体のハッシュ=記録',all(sha(vols[k]['arr'].tobytes())==rec['body'][k]['dist'] and list(vols[k]['mn'])==rec['body'][k]['mn'] for k in T['vols']),sha(vols['sheath']['arr'].tobytes())==rec['sheath']['dist'],'肌',sha(np.array(T['pos'],'<f4').tobytes())==rec['skin']['position'],sha(np.array(T['si'],'<f4').tobytes())==rec['skin']['skinIndex'],sha(np.array(T['sw'],'<f4').tobytes())==rec['skin']['skinWeight'],'bindMode',T['mode'],'親',T['parents'])
BN=dict(head=2,thighL=9,shinL=10,thighR=12,shinR=13,uarmL=3,farmL=4,uarmR=6,farmR=7)
sh=T['sh']; print('鞘のメッシュ',[(x['vis'],x['outline'],x['count']) for x in sh])
W4=lambda a:np.array(a).reshape(4,4).T; ap=lambda M,p:(np.c_[p,np.ones(len(p))]@M.T)[:,:3]
def cell(v,r):
    q=np.floor((r-v['mn'])/C+.5).astype(int); ok=((q>=0)&(q<np.array(v['dims']))).all(1); o=np.zeros(len(r)); qq=q[ok]; o[ok]=v['arr'][qq[:,0],qq[:,1],qq[:,2]]*C; return o
FLIP=[]
def deep2(v,r,sel):
    """1目の点から、2目以上の目までの最短の距離（目の境界まで）。あと何mm入ると 2.4cm と判定されるかの目安"""
    if not sel.any(): return
    idx=np.argwhere(v['arr']>=2); 
    for p in r[sel]:
        lo=v['mn']+(idx-.5)*C; hi=lo+C; d=np.linalg.norm(np.maximum(np.maximum(lo-p,p-hi),0),axis=1).min(); FLIP.append(d*1000)
def inside(name,p,B,mark=None):
    f=lambda b:np.linalg.inv(B[b]@BI[b]@bind)
    if name=='torso':
        r1,r0=ap(f(1),p),ap(f(0),p); d=np.maximum(np.where(r1[:,1]>=T['chestRestY'],cell(vols['torso'],r1),0),np.where(r0[:,1]<T['chestRestY'],cell(vols['torso'],r0),0))
        if mark is not None: s=(d>.01)&mark; deep2(vols['torso'],np.where((r1[:,1]>=T['chestRestY'])[:,None],r1,r0),s)
        return d
    r=ap(f(BN[name]),p); d=cell(vols[name],r)
    if mark is not None: deep2(vols[name],r,(d>.01)&mark)
    return d
def worst(name,p,B,skip=None):
    k=np.ones(len(p),bool) if skip is None else ~skip; d=inside(name,p,B,k)[k]; return round(float(d.max()),3),int((d>.01).sum())
def anyw(names,p,B,skip=None):
    r=[worst(x,p,B,skip) for x in names]; return max(x[0] for x in r),max(x[1] for x in r)
LEG=('thighL','thighR','shinL','shinR')
near=lambda p,h,r:((p-h)**2).sum(1)<r*r
ok=collections.Counter(); ng=[]; flips={}; mv=collections.defaultdict(lambda:9e9)
for k,rows in n['paths'].items():
  for f,g in zip(rows,c['paths'][k]):
    assert f['stage']['bones']==g['stage']['bones'] and f['stage']['gear']==g['stage']['gear'] and f['stage']['meshes'][1]['world']==g['stage']['meshes'][1]['world'] and f['stage']['hands']==g['stage']['hands']
    B=[W4(x['world']) for x in f['stage']['bones']]; FLIP.clear()
    skm=[B[i]@BI[i] for i in range(15)]
    def skin(ids):
        ids=np.array(ids); bp=ap(bind,pos[ids]); out=np.zeros((len(ids),3))
        for j in range(4):
            for b in np.unique(si[ids,j]).astype(int): s=(si[ids,j]==b)&(sw[ids,j]!=0); out[s]+=ap(skm[b],bp[s])*sw[ids[s],j:j+1]
        return out # bindMatrixInverse×matrixWorld＝単位行列（bindMode attached）
    Q={q:skin(v) for q,v in T['qv'].items()}
    hd=[np.array(f['stage']['hands'][h]) for h in('hdR','hdL')]; ws=[ap(W4(b['world']),r['position'][::3].astype(float)) for b,r in zip([x for x in f['stage']['meshes'] if x['visible']],raw)]; wp=np.vstack(ws); ih=near(wp,hd[0],.08)|near(wp,hd[1],.08)
    wm=W4(f['stage']['gear']['weapon']); loc=ap(np.linalg.inv(wm),wp); bl=wp[loc[:,1]<-.25]
    sm=W4(f['stage']['gear']['sheath']); shp=np.vstack([ap(sm@W4(x['m']),np.array(x['p'],float).reshape(-1,3)[::max(1,x['count']//1200)]) for x in sh if x['vis']])
    o={}; o['loR_torso']=worst('torso',Q['loR'],B); o['loL_torso']=worst('torso',Q['loL'],B); o['upR_torso']=worst('torso',Q['upR'],B,near(Q['upR'],B[6][:3,3],.12)); o['upL_torso']=worst('torso',Q['upL'],B,near(Q['upL'],B[3][:3,3],.12))
    o['armR_head']=worst('head',np.vstack([Q['upR'],Q['loR']]),B); o['armL_head']=worst('head',np.vstack([Q['upL'],Q['loL']]),B); o['loR_legs']=anyw(LEG,Q['loR'],B)
    o['weapon_torso']=worst('torso',wp,B,ih); o['weapon_head']=worst('head',wp,B,ih); o['weapon_legs']=anyw(LEG,wp,B,ih)
    a,b=anyw(('uarmR','farmR'),Q['loL'],B),anyw(('uarmL','farmL'),Q['loR'],B); o['arms_cross']=b if b[0]>a[0] else a
    ARM=('farmL','farmR','uarmL','uarmR'); o['blade_arms']=anyw(ARM,bl,B); o['sheath_legs']=anyw(LEG,shp,B); o['sheath_arms']=anyw(ARM,shp,B); o['sheath_torso']=worst('torso',shp,B)
    d=cell(vols['sheath'],ap(np.linalg.inv(sm),wp)); o['weapon_sheath']=(round(float(d.max()),3),int((d>.01).sum()))
    for q,v in o.items():
        e=f['stage']['official'][q]; same=(e['d'],e['n'])==(v[0],v[1]); ok[q]+=same
        if not same: ng.append((f['id'],q,v,e))
    if FLIP: flips[f['id']]=min(FLIP)
print('部位ごとの一致（168が満点）',dict(ok),'部位数',len(ok)); print('違い',len(ng),ng[:8])
print('触れている点の数',len(flips),'2.4cm の判定になるまでの最短の距離 mm：',sorted((round(v,2),k) for k,v in flips.items())[:12])
