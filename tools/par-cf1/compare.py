#!/usr/bin/env python3
"""CF-1：lab.py の matrix の結果を、A・B・C で比べる。使い方：C=記録のフォルダ python3 tools/par-cf1/compare.py 名前の頭"""
import json,os,sys
from collections import defaultdict
C=os.environ['C']; pre=sys.argv[1] if len(sys.argv)>1 else 'm-'
D={m:{(r['stop'],str(r['hz']),r['lay'],r['n']):r for r in json.load(open(f'{C}/{pre}{m}.json'))['結果']} for m in 'ABC'}
def col(m,key): return D[m][key]
print('更新の速さ・設定ごと、扇形 5体の三連撃の合計停止ms（単体）／停止の回数／命中の間に動いたコマの割合')
for st in (False,True):
    for hz in ('20','30','60','144','var'):
        print('強調' if st else '基準',hz,{m:(D[m][(st,hz,'fan',5)]['chain']['freeze'],'単体',D[m][(st,hz,'fan',1)]['chain']['freeze'],'回数',D[m][(st,hz,'fan',5)]['chain']['stops'],[s['longest'] for s in D[m][(st,hz,'fan',5)]['swings']]) for m in 'ABC'})
bad=[]
for m in 'BC':
    for k,r in D[m].items():
        base={s['id']:s for s in D[m][(k[0],k[1],'fan',1)]['swings']}
        for s in r['swings']:
            b=base.get(s['id']); 
            if b and s['freeze']>b['freeze']+1000/(20 if k[1]=="var" else float(k[1]))+.5: bad.append((m,k,s['id'],s['freeze'],b['freeze']))
            if len(s['runs'])>1: bad.append((m,k,s['id'],'停止が2回以上',s['runs']))
print('B・C で、単体より1コマを超えて長い、または停止が2回以上の振り',len(bad),bad[:6])
diff=[k for k in D['A'] if k[3]==1 and json.dumps([(s['hits'],s['freeze'],s['real']) for s in D['A'][k]['swings']])!=json.dumps([(s['hits'],s['freeze'],s['real']) for s in D['B'][k]['swings']])]
print('単体で A と B が違う条件',diff)
h=lambda r:[(x['id'],[(a,b) for a,b,_ in x['hits']]) for x in r['swings']]
print('命中（誰に・攻撃の時計の何秒に）が A と違う条件 B',[k for k in D['A'] if h(D['A'][k])!=h(D['B'][k])][:12],'C',len([k for k in D['A'] if h(D['A'][k])!=h(D['C'][k])]))
