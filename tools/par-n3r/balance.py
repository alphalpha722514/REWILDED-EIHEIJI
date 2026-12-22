"""固定した領域で第三段の線だけを差し替え、実走行との比較も出す。"""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
DOMAIN = json.loads((HERE/'domain.json').read_text(encoding='utf-8'))
COLORS = np.array([[38,45,56], [230,115,75], [70,165,234], [139,194,115]], dtype=np.uint8)


def classify(x, z, old, fresh, ymin, ymax, radius, thickness, margin):
    """本体と同じ水平最近点から高さを照合。状態更新や丸めを挟まない。"""
    flags = np.zeros(len(x), dtype=np.uint8)
    for bit, lines in ((1, old), (2, fresh)):
        hit = np.zeros(len(x), dtype=bool)
        for (bx, by, bz), (tx, ty, tz) in lines:
            dx, dz = tx-bx, tz-bz
            u = np.clip(((x-bx)*dx+(z-bz)*dz)/(dx*dx+dz*dz or 1e-6),0,1)
            h = by+(ty-by)*u
            hit |= ((x-bx-dx*u)**2+(z-bz-dz*u)**2 <= (radius+thickness)**2) & (h>=ymin-margin) & (h<=ymax+margin)
        flags |= bit*hit.astype(np.uint8)
    return flags


def map_slices(name, old, out):
    d=DOMAIN
    size, cell, sub = d['outerExtentM'], d['cellM'], d['boundaryCellM']
    mid = np.arange(-size+cell/2,size,cell)
    x,z = [a.ravel() for a in np.meshgrid(mid,mid[::-1])]
    lines = [v for s in old['sweeps'] if s['id']=='N3' for v in s['lines']]
    if not lines:
        return None
    old_lines, new_lines = [[p[key] for p in lines] for key in ('localOld','localNew')]
    n=len(mid)
    fixed=[]
    table=[]
    slices=[]
    area_changed=0
    for animal in d['sizes']:
        radius=old['rules']['sizes'][animal]
        low,high=old['rules']['band'][animal]
        for y in d['heightsM']:
            def check(xx,zz):
                return classify(xx,zz,old_lines,new_lines,low+y,high+y,radius,.32,.45)
            coarse=check(x,z).reshape(n,n)
            cells=np.zeros_like(coarse,dtype=bool)
            for i in (0,1):
                diff=(np.diff(coarse,axis=i)!=0)
                if i==0:
                    cells[1:,:]|=diff
                    cells[:-1,:]|=diff
                else:
                    cells[:,1:]|=diff
                    cells[:,:-1]|=diff
            edge=bool(np.any(coarse[0,:]) or np.any(coarse[-1,:]) or np.any(coarse[:,0]) or np.any(coarse[:,-1]))
            offsets=np.arange(-cell/2+sub/2,cell/2,sub)
            ox,oz=[a.ravel() for a in np.meshgrid(offsets,offsets)]
            mask=cells.ravel()
            fx=(x[mask,None]+ox).ravel()
            fz=(z[mask,None]+oz).ravel()
            xx=np.concatenate((x[~mask],fx))
            zz=np.concatenate((z[~mask],fz))
            labels=np.concatenate((coarse.ravel()[~mask], check(fx,fz)))
            area=np.concatenate((np.full((~mask).sum(),cell**2),np.full(len(fx),sub**2)))
            bins=d['distanceBinsM']
            vectors= np.hypot(xx,zz)
            angles= np.degrees(np.arctan2(xx,zz))
            ai=d['directionBinsDeg']
            for r0,r1 in zip(bins,bins[1:]):
                for a0,a1 in zip(ai,ai[1:]):
                    m=(vectors>=r0)&(vectors<r1)&(angles>=a0)&(angles<a1)
                    counts=np.bincount(labels[m],weights=area[m],minlength=4)
                    table.append([name,animal,y,r0,r1,a0,a1,*counts])
            core=(np.abs(xx)<d['extentM'])&(np.abs(zz)<d['extentM'])
            areas=np.bincount(labels,weights=area,minlength=4)
            central=np.bincount(labels[core],weights=area[core],minlength=4)
            area_changed+=areas[1]+areas[2]
            summaries={}
            for variant, bit in (('old',1),('candidate',2)):
                m=(labels&bit)!=0
                summaries[variant]={
                    'maxM':float(vectors[m].max()) if m.any() else None,
                    'backM2':float(area[m&(zz<0)].sum()),
                    'closeM2':float(area[m&(vectors<.5)].sum()),
                    'forwardM2':float(area[m&(zz>=0)].sum()),
                    'directionsDeg':[[a,b] for a,b in zip(ai,ai[1:]) if np.any(m&(angles>=a)&(angles<b))]}
            fixed.append({'type':animal,'heightM':y,'areasM2':areas.tolist(),'centralAreasM2':central.tolist(),'extentReached':edge,**summaries})
            slices.append((animal,y,coarse))
    pic=Image.new('RGB',(len(d['heightsM'])*(n+20)+16,len(d['sizes'])*(n+34)+42),'#171d25')
    draw=ImageDraw.Draw(pic)
    draw.text((8,7),f'{name}   +Z: forward, +X: left   cells 0.05 m',fill='white')
    for i,(animal,y,pixels) in enumerate(slices):
        x0=8+i%len(d['heightsM'])*(n+20)
        y0=24+i//len(d['heightsM'])*(n+34)
        img=Image.fromarray(COLORS[pixels])
        pic.paste(img,(x0,y0+17))
        margin=round((d['outerExtentM']-d['extentM'])/cell)
        draw.rectangle((x0+margin,y0+17+margin,x0+n-margin-1,y0+17+n-margin-1),outline='#64748b')
        draw.text((x0,y0),f'{animal} {y:+.2f} m',fill='white')
        draw.line((x0+n//2-3,y0+17+n//2,x0+n//2+3,y0+17+n//2),fill='white')
        draw.line((x0+n//2,y0+17+n//2-3,x0+n//2,y0+17+n//2+3),fill='white')
    for i,label in enumerate(('both miss','old only','new only','both hit')):
        x0=8+i*140
        draw.rectangle((x0,pic.height-19,x0+8,pic.height-11),fill=tuple(COLORS[i]))
        draw.text((x0+14,pic.height-22),label,fill='white')
    pic.save(out/f'range-{name}.png')
    with (out/f'range-{name}.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f)
        writer.writerow(('case','enemy','groundM','nearM','farM','fromDeg','toDeg',
                         'bothMissM2','oldOnlyM2','newOnlyM2','bothHitM2'))
        for row in table:
            writer.writerow([*row[:7],*(f'{v:.6f}' for v in row[7:])])
    return {'slices':fixed,'areaChangedM2Sum':area_changed,'samples':len(lines)}


def battle(run):
    contacts=[]
    for row in run['sweeps']:
        for hit in row['contacts']:
            i=hit['sample']
            contact={**hit,'caseUpdate':row['update'],'wall':row['wall'],'seconds':row['seconds'],
                     'sweepPlayer':row['pos'],'stopBefore':hit['stopBefore'],'gapToPaint':row['used'][i].get('gapToUpdatePose')}
            contacts.append(contact)
    n3=[c for c in contacts if c['attack']=='N3']
    start=next((e for e in run['events'] if e['name']=='entry'),None)
    finish=run['end']
    start_pos=start['pos'] if start else None
    traveled=[np.hypot(r['after']['pos']['x']-start_pos['x'],r['after']['pos']['z']-start_pos['z'])
              for r in run['rows'] if start and r['update']>=start['update'] and r['before']['atk']
              and r['before']['atk']['id']=='N3']
    return {'allContacts':contacts,'n3Contacts':n3,'hitIDs':sorted({c['enemy']['id'] for c in n3}),
            'firstContact':n3[0] if n3 else None,'maxTravelM':float(max(traveled,default=0)),
            'links':[e for e in run['events'] if e['name']=='start'],
            'durabilityAtStart':start['dur'] if start else None,
            'durabilityAfterLast':run['rows'][-1]['after']['dur'] if run['rows'] else None,
            'end':finish}


def report(data,out):
    results={}
    for name,runs in data['cases'].items():
        if not {'old','candidate'}<=runs.keys():
            continue
        old,fresh=runs['old'],runs['candidate']
        size=map_slices(name,old,out) if name in ('early60','normal60','late60','turn','slope','step') else None
        a,b=battle(old),battle(fresh)
        contacts=lambda r:{(c['enemy']['id'],c['attack'],c['updateClock']):c for c in r['allContacts']}
        ac,bc=contacts(a),contacts(b)
        diff=[]
        for key in ac.keys()|bc.keys():
            u,v=ac.get(key),bc.get(key)
            if not u or not v or any(u[k]!=v[k] for k in ('damage','point','stopAfter','after')):
                diff.extend(c['caseUpdate'] for c in (u,v) if c)
        split=min(diff,default=None)
        results[name]={'old':a,'candidate':b,'firstContactDifferenceUpdate':split,
                       'fixedComparison':size,
                       'context':{'old':old.get('context'),'candidate':fresh.get('context')}}
    return results
