#!/usr/bin/env python3
"""CF-1：lab.py の equal（同じ乱数・同じ入力の戦い）の結果を、候補どうしで比べる。使い方：C=記録のフォルダ python3 tools/par-cf1/equal.py 名前の頭"""
import json,os,sys
C=os.environ['C']; pre=sys.argv[1] if len(sys.argv)>1 else 'e-'
D={m:json.load(open(f'{C}/{pre}{m}.json'))['結果'] for m in ('A','A2','B','C') if os.path.exists(f'{C}/{pre}{m}.json')}
for i,a in enumerate(D['A']):
    print(len(a['foes']),a['foes'][0],a['hz'],'強調' if a['stop'] else '基準','歩数',a['steps'],{m:('一致' if D[m][i]['hash']==a['hash'] else '違う '+str(next((k for k,(x,y) in enumerate(zip(D[m][i]['hash'],a['hash'])) if x!=y),None))) for m in D if m!='A'},'実時間 秒',{m:D[m][i]['real'] for m in D})
