import json,gzip,base64,numpy as np
n=json.loads(gzip.open('docs/par/arqa-r/node.json.gz').read()); F=json.loads(gzip.open('docs/par/arqa-f/chromium.json.gz').read())
P=np.frombuffer(base64.b64decode(F['cases']['D-early']['stage']['meshes'][2]['arrays']['position']),'<f4').reshape(-1,3)[::3].astype(float); h=np.c_[P,np.ones(len(P))]
W=lambda a:np.array(a).reshape(4,4).T
for k,r in n['paths'].items():
    t=np.array([f['t'] for f in r]); rel=[(h@(np.linalg.inv(W(f['stage']['bones'][1]['world']))@W(f['stage']['meshes'][2]['world'])).T)[:,:3] for f in r]
    s=[np.linalg.norm(b-a,axis=1).max()*1000 for a,b in zip(rel,rel[1:])]; dt=np.diff(t)*1000
    print(k,'間隔ms %.3f〜%.3f 種類%d'%(dt.min(),dt.max(),len(set(np.round(dt,3)))),'胸から見た鉈の1歩の動きmm 中央 %.1f 最大 %.1f（点%d→）'%(np.median(s),max(s),int(np.argmax(s))))
    if k=='load-to-finish': print(t[:7].tolist(), (t[2]+t[4])/2==t[3])
