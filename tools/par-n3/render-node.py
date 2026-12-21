#!/usr/bin/env python3
"""analyze.cjs --review のポリゴンから、Node 診断用の比較画像を描く。"""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

def draw(pose, view):
    w,h=270,192
    model=pose['meshes']
    org=np.array(pose['origin'])
    f=pose['facing']
    fw=np.array([np.sin(f),0,np.cos(f)])
    right=np.array([-fw[2],0,fw[0]])
    up=np.array([0,1,0])
    center=org+1.14*up
    offsets={'front':4*fw+.28*up,'side':4*right+.28*up,'back':-4*fw+.28*up,
             'game':np.array(pose['camera']['p'])-center}
    z=offsets[view]/np.linalg.norm(offsets[view])
    x=np.cross(up,z); x/=np.linalg.norm(x)
    y=np.cross(z,x)
    R=np.stack([x,y,z],axis=1)
    painter=[]
    for obj in model:
        points=np.array(obj['points'])
        ijk=np.array(obj['indices']).reshape(-1,3)
        world=points[ijk]
        lighting=np.cross(world[:,1]-world[:,0],world[:,2]-world[:,0])
        norm=np.linalg.norm(lighting,axis=1)
        lighting=lighting@np.array([.30,.78,.54])/np.maximum(norm,1e-12)
        colors={'body':np.array([101,144,170]),'weapon':np.array([222,218,195]),'sheath':np.array([165,116,71])}
        c=(colors[obj['color']][None,:]*(.67+.30*lighting[:,None])).clip(0,255).astype(int)
        xyz=(points-center)@R
        px=xyz[:,:2]*71*np.array([1,-1])+[w/2, h/2]
        for ids,depth,col in zip(ijk,xyz[ijk,2].mean(axis=1),c):
            painter.append((depth,[tuple(v) for v in px[ids]],tuple(col)))
    frame=Image.new('RGB',(w,h),'#272c34'); d=ImageDraw.Draw(frame)
    floor=(org-center)@R
    y0=h/2-71*floor[1]
    d.line((0,y0,w,y0),fill='#555d68',width=1)
    for _,triangle,color in sorted(painter,key=lambda a:a[0]):
        d.polygon(triangle,fill=color)
    return frame

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('views', nargs='+', choices=('game','front','side','back'))
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]
    if not args.output.resolve().is_relative_to(root) or args.output.exists():
        parser.error('作業フォルダ内の新しい出力先を指定してください')
    p=json.loads(args.data.read_text(encoding='utf-8'))['review']['meta']['polygons']
    views=args.views
    sheet=Image.new('RGB',(810*len(views),len(p)*214),'#181c21')
    d=ImageDraw.Draw(sheet)
    for i,(name,variants) in enumerate(p.items()):
        for j,(view,v) in enumerate((view,v) for view in views for v in ('old','A','B')):
            x=j*270
            y=i*214
            sheet.paste(draw(variants[v],view),(x,y+22))
            d.text((x+8,y+4),f'{name}   {view}   {v}',fill='white')
    sheet.save(args.output,quality=90)


if __name__=='__main__':
    main()
