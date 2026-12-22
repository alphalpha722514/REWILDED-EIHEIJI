#!/usr/bin/env python3
"""第114回のソフトウェア描画器を使って Node の作画資料を並べる。"""
import argparse
import gzip
import json
from pathlib import Path
import runpy

from PIL import Image, ImageDraw


def main():
    here=Path(__file__).resolve().parent
    out=here.parents[1]/'docs/par/ar1'
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pilot',action='store_true')
    args=parser.parse_args()
    prefix='pilot-' if args.pilot else ''
    with gzip.open(out/(prefix+'polygons.json.gz'),'rt') as f:
        scenes=json.load(f)
    draw=runpy.run_path(str(here.parent/'par-n3/render-node.py'))['draw']
    views=('game','front','side')
    sheet=Image.new('RGB',(270*len(views),214*len(scenes)),'#181c21')
    labels=ImageDraw.Draw(sheet)
    for i,(name,scene) in enumerate(scenes.items()):
        for j,view in enumerate(views):
            x,y=j*270,i*214
            sheet.paste(draw(scene,view),(x,y+22))
            labels.text((x+7,y+4),f'{name} / {view}',fill='white')
    sheet.save(out/(prefix+'node-poses.jpg'),quality=89)
    (out/(prefix+'polygons.json.gz')).unlink()


if __name__=='__main__':
    main()
