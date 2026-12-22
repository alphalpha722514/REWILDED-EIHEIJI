#!/usr/bin/env python3
"""刃先の分布と、同じ位置域にある複数の全身姿勢の例を保存する。"""
from collections import Counter, defaultdict
import gzip
import itertools
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2]/'docs/par/ar1'
ROLES = {'load':'#b45326','front':'#137e7f','finish':'#6c4eae','other':'#777e85'}


def read_pack(name):
    with gzip.open(OUT/name,'rt',encoding='utf-8') as f:
        return json.load(f)


def angle(a,b):
    def norm(q):
        return math.sqrt(sum(x*x for x in q))
    dot=abs(sum(x*y for x,y in zip(a,b)))/(norm(a)*norm(b))
    return 2*math.degrees(math.acos(min(1,dot)))


def map_summary(states):
    resolution=.05
    cells=defaultdict(list)
    feet=Counter()
    for s in states:
        cells[tuple(math.floor(v/resolution) for v in s['o']['blade'][1])].append(s)
        feet[','.join(map(str,s['check']['support']))]+=1
    multi={k:v for k,v in cells.items() if len(v)>1}
    best=None
    for cell,poses in multi.items():
        for a,b in itertools.combinations(poses,2):
            # 空いた腕、足、胴なども含め、刃先の距離と別の指標を出す。
            joint,which=max((angle(x['q'],y['q']),i) for i,(x,y) in enumerate(zip(a['p']['bones'],b['p']['bones'])))
            if best is not None and joint<=best['maxJointDeg']:
                continue
            best={'cell':cell,'states':[a['id'],b['id']],'tipDistanceM':math.dist(a['o']['blade'][1],b['o']['blade'][1]),
                  'maxJointDeg':joint,'boneIndex':which,'roles':[a['role'],b['role']],
                  'support':[a['check']['support'],b['check']['support']]}
    spans=lambda key: [[min(s['o']['blade'][key][axis] for s in states),
                         max(s['o']['blade'][key][axis] for s in states)] for axis in range(3)]
    return {'cellM':resolution,'states':len(states),'tipCells':len(cells),'cellsWithMultipleStates':len(multi),
            'example':best,'supportCounts':dict(feet),'bladeBaseBoundsXYZ':spans(0),'bladeTipBoundsXYZ':spans(1)}


def draw(states):
    image=Image.new('RGB',(1020,580),'#faf8f3')
    pen=ImageDraw.Draw(image)
    pen.text((34,25),'AR-1 / STANDING AND ACTION POSES',fill='#17262c')
    pen.text((34,48),'Blade-tip projections (m)   |   +X anatomical left, +Z forward',fill='#46545b')
    for j,(axis,label) in enumerate([(2,'forward Z'),(1,'height Y')]):
        x0,y0,x1,y1=(75+j*505,115,470+j*505,452)
        coords=[s['o']['blade'][1] for s in states]
        xlo=math.floor(min(p[0] for p in coords)*4)/4
        xhi=math.ceil(max(p[0] for p in coords)*4)/4
        ylo=math.floor(min(p[axis] for p in coords)*4)/4
        yhi=math.ceil(max(p[axis] for p in coords)*4)/4
        xhi=max(xlo+.25,xhi)
        yhi=max(ylo+.25,yhi)
        px=lambda x:x0+(x1-x0)*(x-xlo)/(xhi-xlo)
        py=lambda y:y1-(y1-y0)*(y-ylo)/(yhi-ylo)
        for i in range(round(xlo*4),round(xhi*4)+1):
            x=px(i/4)
            pen.line((x,y0,x,y1),fill='#d8d7d0' if i else '#889298')
            if i%2==0:
                pen.text((x-10,y1+6),f'{i/4:g}',fill='#26373d')
        for i in range(round(ylo*4),round(yhi*4)+1):
            y=py(i/4)
            pen.line((x0,y,x1,y),fill='#d8d7d0' if i else '#889298')
            if i%2==0:
                pen.text((x0-38,y-6),f'{i/4:g}',fill='#26373d')
        pen.text((x0,y0-22),label,fill='#26373d')
        pen.text((x0+(x1-x0)/2-22,y1+29),'right / left X',fill='#26373d')
        for s in states:
            p=s['o']['blade'][1]
            role=next((r for r in ('finish','load','front') if s['role'][r]),'other')
            x,y=px(p[0]),py(p[axis])
            pen.ellipse((x-3,y-3,x+3,y+3),fill=ROLES[role])
    for i,(label,color) in enumerate(ROLES.items()):
        x=34+i*175
        pen.ellipse((x,520,x+9,529),fill=color)
        pen.text((x+16,516),label,fill='#17262c')
    image.save(OUT/'tip-map.png')


def path_recurrence(paths):
    out={}
    for name, p in paths.items():
        frames=p['frames']
        over=lambda row:{k for k,v in row['node']['mesh'].items() if isinstance(v,dict) and v['d']>.012}
        initially=over(frames[0])
        remains=initially.copy()
        recur=defaultdict(list)
        last=initially.copy()
        for row in frames[1:]:
            current=over(row)
            remains.intersection_update(current)
            for k in (initially-remains)&(current-last):
                recur[k].append(row['t'])
            last=current
        out[name]={'overAtStart':sorted(initially),'aboveLimitAgainAfterClearing':dict(recur)}
    return out


if __name__=='__main__':
    states=read_pack('map.json.gz')['states']
    evidence={'map':map_summary(states),'paths':path_recurrence(read_pack('replay.json.gz')['paths'])}
    (OUT/'evidence.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    draw(states)
