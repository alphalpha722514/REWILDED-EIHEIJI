"""python3 tools/par/render.py 計測フォルダ 画像フォルダ [--movie]。初期服と GLB を CPU で再投影。"""
import argparse
import ctypes
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('capture', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--attack', action='store_true', help='初段を7視点で描く')
parser.add_argument('--movie', action='store_true')
parser.add_argument('--match', type=Path, help='新旧比較で同じ歩行コマを採る計測フォルダ')
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
lib = args.capture / 'raster.so'
subprocess.run(['cc', '-O2', '-fPIC', '-shared', Path(__file__).with_name('raster.c'), '-o', lib, '-lm'], check=True)
draw = ctypes.CDLL(str(lib.resolve())).raster
draw.argtypes = [ctypes.c_int]*3 + [ctypes.c_void_p]*5
draw.restype = None


def read(name):
    return json.loads((args.capture / (name + '.json')).read_text())


def matrix(elements):
    return np.asarray(elements).reshape(-1, 4, 4).transpose(0, 2, 1)


def unit(v):
    return v / np.maximum(1e-12, np.linalg.norm(v, axis=-1, keepdims=True))


class Surface:
    def __init__(self, name):
        geo = read(name)
        pts = np.reshape(geo['position'], (-1, 3))
        self.pts = np.column_stack([pts, np.ones(len(pts))])
        self.tris = np.array(geo['indices'], np.int32).reshape(-1, 3)
        if name == 'body':
            self.joints = np.reshape(geo['skinIndex'], (-1, 4))
            self.weights = np.reshape(geo['skinWeight'], (-1, 4, 1))
            self.color = 255 * np.reshape(geo['color'], (-1, 3))[self.tris].mean(axis=1)
        else:
            tex = np.asarray(Image.open(args.capture / (name + '.jpg')).convert('RGB'))
            uv = np.reshape(geo['uv'], (-1, 2))[self.tris].mean(axis=1) % 1
            self.color = tex[(uv[:,1]*len(tex)).astype(int), (uv[:,0]*tex.shape[1]).astype(int)]

    def posed(self, transforms):
        mats = matrix(transforms)[:, :3, :]
        if len(mats) == 1:
            pts = self.pts @ mats[0].T
        else:
            pts = sum(np.einsum('nij,nj->ni', mats[self.joints[:,k]], self.pts)*self.weights[:,k] for k in range(4))
        a, b, c = pts[self.tris].transpose(1, 0, 2)
        light = np.clip(unit(np.cross(b-a, c-a)) @ [.36, .84, .36], 0, 1)
        color = np.ascontiguousarray(np.clip(self.color*(.77+.36*light[:,None]), 0, 255), np.uint8)
        return pts, self.tris, color


frames = read('frames')
parts = [Surface(n) for n in ['body','nata2','sheath']]


def surfaces(f):
    return [s.posed(f[k]) for s, k in zip(parts, ['bones', 'blade', 'sheath'])]


def render(f, objs, view, width, height):
    rgb = np.empty((height, width, 3), np.uint8)
    rgb[:] = (215, 218, 208)
    depth = np.full((height, width), np.inf, np.float32)
    directions = {'front':[0,.04,1], 'side':[-1,.03,0], 'back':[0,.04,-1],
                  'oblique':[-.82,.22,.76], 'grip':[-1,.19,.30], 'belt':[.85,.12,-.50]}
    if view == 'game-crop':
        # 本編の透視投影のまま、人物を含む矩形を切り出す。カメラを寄せない。
        vp = matrix(f['camera'])[0].copy()
        point = vp @ [0, 1, f['z'], 1]
        vp[0] = (vp[0] - point[0]/point[3]*vp[3])*16/9*height/width*2.7
        vp[1] = (vp[1] - point[1]/point[3]*vp[3])*2.7
        return render(dict(f,camera=vp.T.ravel()),objs,'game',width,height)
    if view != 'game':
        direction = unit(directions[view])
        right = unit(np.cross([0,1,0], direction))
        up = np.cross(direction, right)
        center = np.array([0,1.00,f['z']])
        if view == 'side':
            center[2] += .15
        span = 2.42 if args.attack else 2.20
        if view in ('grip','belt'):
            center = np.array(f['hand' if view=='grip' else 'hip'])
            center[1] -= .06 if view=='grip' else .14
            span = .74 if view=='grip' else .98
    if view in ('front','side','back','oblique','game'):
        # 同じ世界座標の床を全コマで使う。白線は50cm間隔。
        yy,xx=np.mgrid[0:height,0:width]
        if view=='game':
            xy=np.stack([2*(xx+.5)/width-1,1-2*(yy+.5)/height,np.zeros_like(xx),np.ones_like(xx)],axis=-1)
            inv=np.linalg.inv(matrix(f['camera'])[0])
            near=xy@inv.T
            xy[:,:,2]=1
            far=xy@inv.T
            origin=near[:,:,:3]/near[:,:,3,None]
            ray=far[:,:,:3]/far[:,:,3,None]-origin
        else:
            origin=center + direction*5 + (xx+.5-width/2)[:,:,None]*right*span/height + (height/2-yy-.5)[:,:,None]*up*span/height
            ray=-direction
        with np.errstate(divide='ignore',invalid='ignore'):
            t=-origin[:,:,1]/ray[...,1]
            x=origin[:,:,0]+t*ray[...,0]
            z=origin[:,:,2]+t*ray[...,2]
            floor=(t>=0)&(np.abs(x)<9)&(np.abs(z-f['z'])<12)
            lines=(np.abs((x+.25)%.5-.25)<.009)|(np.abs((z+.25)%.5-.25)<.009)
        rgb[floor]=(187,184,166)
        rgb[floor&lines]=(166,163,148)
    for pts, idx, colors in objs:
        if view == 'game':
            clip = np.column_stack([pts,np.ones(len(pts))]) @ matrix(f['camera'])[0].T
            screen = clip[:,:3] / clip[:,3,None]
            screen[:,0]=(1+screen[:,0])*width/2
            screen[:,1]=(1-screen[:,1])*height/2
        else:
            rel = pts-center
            screen = np.column_stack([width/2 + rel@right*height/span,
                                      height/2 - rel@up*height/span, -rel@direction])
        screen=np.ascontiguousarray(screen,np.float32)
        draw(width,height,len(idx),*(a.ctypes.data for a in [screen,idx,colors,rgb,depth]))
    return Image.fromarray(rgb)


def sheet(name, selected, views):
    w,h = (272,232) if args.attack else (216,232)
    sheet = Image.new('RGB',(w*len(selected),h*len(views)),(215,218,208))
    pen = ImageDraw.Draw(sheet)
    for col,f in enumerate(selected):
        objs=surfaces(f)
        for row,view in enumerate(views):
            tile=render(f,objs,view,w,round(w*9/16) if view=='game' else h-17)
            sheet.paste(tile,(w*col,h*row+17))
            pen.text((w*col+3,h*row+2),f"{view}  {f['label']} {f['i']}",fill=(26,38,44))
    sheet.save(args.output/(name+'.jpg'),quality=90)


def compare_blade(cut):
    # 固定世界座標の平面図と側面図。太さは判定が水平距離へ加える半径。
    active=[f for f in cut if f['t'] is not None and .099 < f['t'] < .22]
    unique={f['t']:f for f in active}
    w,h,scale=180,180,43
    out=Image.new('RGB',(w*len(unique),2*h),'#faf8f1')
    pen=ImageDraw.Draw(out)
    origin=cut[0]['z']
    for col,(t,f) in enumerate(unique.items()):
        for row in range(2):
            def xy(p):
                x,y,z=p
                return (int(col*w+(90+x*scale if row==0 else 65+(z-origin)*scale)),
                        int(row*h+(120-(z-origin)*scale if row==0 else 145-y*scale)))
            pen.text((col*w+5,row*h+4),f"{'XZ' if row==0 else 'ZY'}  {t:.4f} s",fill='#263540')
            ref=list(map(xy,f['curve']))
            if row==0 and .11<=t<=.20:
                radius=round(scale*f['hitWidth'])
                pen.line(ref, fill='#eac6b6', width=2*radius)
                for x,y in ref:
                    pen.ellipse((x-radius,y-radius,x+radius,y+radius),fill='#eac6b6')
            pen.line(ref, fill='#b14b2c', width=3)
            steel=list(map(xy,f['steel']))
            pen.line(steel,fill='#165b80',width=4)
            for ends,color in [(ref,'#b14b2c'),(steel,'#165b80')]:
                x,y=ends[1]
                pen.ellipse((x-3,y-3,x+3,y+3),fill=color)
            x,y=xy([0,0,f['z']])
            pen.line((x-4,y,x+4,y),fill='#292929')
            pen.line((x,y-4,x,y+4),fill='#292929')
    out.save(args.output/'n1-trajectory.jpg',quality=90)


if args.attack:
    cut=read('boundary')
    if any(f.get('hitWidth') for f in cut):
        compare_blade(cut)
    if (args.capture/'examples.json').exists():
        examples=read('examples')
        for label in sorted({f['label'] for f in examples}):
            sheet('entry-'+label,[f for f in examples if f['label']==label],['side','front'])
    selected=[cut[0]]+[min((f for f in cut if f['t'] is not None),key=lambda f:abs(f['t']-t)) for t in (.067,.117,.167,.217,.3,.35)]+[cut[-1]]
    sheet('n1-body',selected,['game-crop','side','front','back','oblique'])
    sheet('n1-detail',selected,['grip','belt','game'])
    if args.movie:
        clip=frames[-12:]+cut[1:]+read('after')
        proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','480x432',
                               '-r','60','-i','-','-threads','2','-pix_fmt','yuv420p',str(args.output/'n1.mp4')],stdin=subprocess.PIPE)
        for f in clip:
            proc.stdin.write(render(f,surfaces(f),'game-crop',480,432).tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('初段の動画を出力できません')
    raise SystemExit

groups={name:[f for f in frames if f['label']==name] for name in ('idle','walk','stop','guard')}
phase_frames=(json.loads((args.match/'frames.json').read_text()) if args.match else frames)
walk=[f for f in phase_frames if f['label']=='walk']
if walk[0]['phase'] is not None:
    wraps=[i for i in range(25,len(walk)) if walk[i]['phase'] < walk[i-1]['phase']]
    cycle=walk[wraps[0]:wraps[1]] if len(wraps)>=2 else walk[10:]
    distance=sum((b['phase']-a['phase'])%1 for a,b in zip(cycle,cycle[1:]))
    if len(wraps)<2 and distance<1:
        raise ValueError('歩きの計測が一周期に足りません')
    indices=[min(cycle,key=lambda f:abs(f['phase']-p/8))['i'] for p in range(8)]
else:
    indices=list(range(30,62,4))
keys=[groups['walk'][i] for i in indices]
views=['front','side','back','oblique','game','grip','belt']
sheet('idle-stop-guard',[groups[n][i] for n,i in
      [('idle',0),('idle',75),('idle',138),('stop',9),('stop',21),('guard',104),('guard',152),('guard',202)]],views)
sheet('walk',keys,views)
if (args.capture/'keys.json').exists():
    authored=read('keys')
    sheet('key-walk',[f for f in authored if f['label']=='walk'],views)
    sheet('key-idle-stop-guard',[f for f in authored if f['label']!='walk'],views)
sequence=[groups['idle'][65],*keys,groups['stop'][9],groups['stop'][21],groups['guard'][104]]
sheet('sequence',sequence,['side','game'])
boundary=args.capture/'boundary.json'
if boundary.exists():
    cut=read('boundary')
    sheet('attack-entry',cut[:4]+cut[-2:],['front','oblique','game'])
if (args.capture/'corrections.json').exists():
    sheet('corrections',read('corrections'),['side','oblique'])
if args.movie:
    proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','768x432',
                           '-r','30','-i','-','-threads','2','-pix_fmt','yuv420p',str(args.output/'game.mp4')],stdin=subprocess.PIPE)
    for f in frames[::2]:
        proc.stdin.write(render(f,surfaces(f),'game',768,432).tobytes())
    proc.stdin.close()
    if proc.wait(): raise RuntimeError('動画の出力失敗')
