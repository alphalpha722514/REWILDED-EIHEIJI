#!/usr/bin/env python3
"""Chromium の同一姿勢照合を判定し、研究の分類と差の位置を出す。"""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path


HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1]/'docs/par/ar1'
LIMIT = .012


def load(path):
    return json.loads(path.read_bytes())


def distance(a,b):
    return math.dist(a,b)


def max_distance(a,b):
    if len(a)!=len(b) or not a:
        raise ValueError('測定点の個数が一致しません')
    return max(distance(x,y) for x,y in zip(a,b))


def diffs(expected, measured):
    if set(expected)!=set(measured) or not expected:
        raise ValueError('mesh-check の部位が一致しません')
    d, n, changes = {}, {}, []
    for k, x in expected.items():
        y = measured[k]
        if isinstance(x,dict):
            if x['d'] != y['d']:
                d[k] = [x['d'],y['d']]
            if x['n'] != y['n']:
                n[k] = [x['n'],y['n']]
            if (x['d']>LIMIT)!=(y['d']>LIMIT):
                changes.append(k)
    return {'depth':d,'pointCounts':n,'classificationChanges':changes}


def compare(node, browser, with_signature=False):
    if abs(node['t']-browser['t'])>1e-9:
        raise ValueError('測定時刻が一致しません')
    expected=node['node']
    row=diffs(expected['mesh'],browser['mesh'])
    row['max']=[expected['max'],browser['max']]
    row['bladeM']=max_distance(expected['blade'],browser['blade'])
    row['soleM']=max_distance([x['sole'] for x in expected['feet']],[x['sole'] for x in browser['feet']])
    # 足裏で最も低い点が同高の時は別の頂点を選ぶことがある。高さと足の目標を別に確認。
    row['footHeightM']=max(abs(x['h']-y['h']) for x,y in zip(expected['feet'],browser['feet']))
    row['footTargetsM']=max_distance([x['target'] for x in expected['feet']],[x['target'] for x in browser['feet']])
    gear=expected['gear']
    g=browser['gear']
    row['gearParents']=gear['parents']==g['parents']
    row['gearPositionM']=max(distance(gear[k][12:15],g[k][12:15]) for k in ('bladeMatrix','sheathMatrix'))
    row['gearLinearMax']=max(abs(gear[k][i]-g[k][i]) for k in ('bladeMatrix','sheathMatrix') for i in range(12))
    if with_signature:
        a,b=node['signature'],browser['signature']
        row['gridAndModel']=all(a[k]==b[k] for k in ('geometry','gear','grid'))
        row['skinM']=max_distance(a['samples'],b['samples'])
        row['localPositionM']=max_distance([x['p'] for x in a['bones']],[x['p'] for x in b['bones']])
        row['localScale']=max_distance([x['s'] for x in a['bones']],[x['s'] for x in b['bones']])
        row['localRotation']=max(min(distance(x['q'],y['q']),distance(x['q'],[-v for v in y['q']]))
                                 for x,y in zip(a['bones'],b['bones']))
        row['fine']=diffs(node['fine'],browser['fine'])
        if 'site' in browser:
            row['site']=dict(browser['site'])
            row['site']['comparedToOrigin']=diffs(browser['mesh'],row['site'].pop('mesh'))
        dirty=browser['offsetProbe']['dirty']
        clean=browser['offsetProbe']['clean']
        base=[node['pose']['bones'][i]['p'][1] for i in (1,3,6)]
        row['absoluteOffsetReplay']=distance(clean,base)<=1e-9 and distance(dirty,[a+b for a,b in zip(base,(.010,-.022,-.035))])<=1e-9
    return row


def precision(row):
    return (row['gearParents'] and row['gearPositionM']<=3e-7 and row['gearLinearMax']<=5e-7
            and row['bladeM']<=5e-7 and row['footTargetsM']<=5e-7 and row['footHeightM']<=5e-7
            and ('skinM' not in row or row['skinM']<=5e-7 and row['gridAndModel']
                 and row['absoluteOffsetReplay'] and row['localPositionM']<=1e-8 and row['localScale']<=1e-8 and row['localRotation']<=1e-8))


def verify(raw, pack, summary, pack_sha):
    errors=list(raw.get('errors',[]))
    if (raw.get('environment')!='chromium' or 'Chrome' not in raw.get('userAgent','')
            or not raw.get('sourceUnchanged') or raw.get('indexSHA256')!=pack['hash']
            or raw.get('threeSHA256')!=pack['three'] or raw.get('replaySHA256')!=pack_sha):
        errors.append('Chromium・本体・再生データの来歴不足')
    setting=raw.get('setup',{})
    if (setting.get('revision')!='128' or setting.get('yaw')!=25 or setting.get('weapon')!='nata2'
            or setting.get('sheath')!='sheath'
            or any(setting.get('guard',{}).get(k)!=v for k,v in pack['baseline'].items())):
        errors.append('カメラ、D の設定、または装備の照合不足')
    comparisons={}
    known={'guard':0,'n3r-early-0667':.108,'near-012':.012}
    for group in ('calibration','transfers'):
        for node in pack[group]:
            name=node['name']
            try:
                item=raw[group][name]
                row=comparisons[name]=compare(node,item,True)
                if not precision(row) or row['classificationChanges']:
                    errors.append(f'{name} 姿勢・装備・肌精度、または 1.2cm の判定不一致')
                if name in known and (row['max']!=[known[name]]*2 or row['depth']):
                    errors.append(f'{name} 対照の部位別深さが不一致')
                if name in known and row.get('site',{}).get('comparedToOrigin',{}).get('classificationChanges'):
                    errors.append(f'{name} 実地点で1.2cmの判定が変わりました')
                if name=='n3r-early-0667' and item['mesh']['weapon_torso']['d']!=.108:
                    errors.append('0.0667秒の鉈と胴 10.8cm を再現できません')
            except (KeyError,TypeError,ValueError) as ex:
                errors.append(f'{name} {ex}')
    if 'blender' in raw:
        b=raw['blender']
        try:
            if any(b['skin'][f]['maxMm']>.0005 or b['skin'][f]['points']<=0 for f in ('0','10')):
                errors.append('Blender 60fps の肌頂点差が 0.0005mm を超えています')
            if any(b['rigid']['rigid'][n]['dpos_mm']>.0003 for n in ('rig0_','rig1_','rig3_')):
                errors.append('Blender の装備の位置差が 0.0003mm を超えています')
        except (KeyError,TypeError) as ex:
            errors.append(f'Blender の結果不足 {ex}')
    paths={}
    for name, values in pack['paths'].items():
        recorded=raw.get('paths',{}).get(name,[])
        rows=values['frames']
        if len(rows)!=len(recorded) or len(rows)<2:
            errors.append(f'{name} 経路の測定数が一致しません')
            continue
        times=[r['t'] for r in recorded]
        if abs(times[0])>1e-8 or abs(times[-1]-values['duration'])>2e-8 or any(
                not 0<b-a<=1/120+2e-8 for a,b in zip(times,times[1:])):
            errors.append(f'{name} 時間刻みが欠けています')
            continue
        stats=paths[name]={'samples':len(rows),'nodeStrict':values['strict'],'nodeTiming':values['timing'],
                           'nodeFailures':values['summary'],'meshOver':0,'depthPairsChanged':0,
                           'pointCountPairsChanged':0,'changes':[],'firstOver':None,'max':0,'shotCount':0}
        for node,browser in zip(rows,recorded):
            if browser.get('shot'):
                stats['shotCount']+=1
            try:
                comp=compare(node,browser)
                stats['depthPairsChanged']+=len(comp['depth'])
                stats['pointCountPairsChanged']+=len(comp['pointCounts'])
                if not precision(comp) or comp['classificationChanges']:
                    stats['changes'].append({'t':node['t'],'comparison':comp})
                if browser['max']>LIMIT:
                    stats['meshOver']+=1
                    if stats['firstOver'] is None:
                        stats['firstOver']=node['t']
                stats['max']=max(stats['max'],browser['max'])
            except (KeyError,TypeError,ValueError) as ex:
                errors.append(f'{name} t={node["t"]} {ex}')
                break
        if stats['changes'] or not stats['shotCount']:
            errors.append(f'{name} 校正の差または画像不足')
        stats['strictUnderResearchConstraints']=values['strict'] and stats['meshOver']==0
    a = bool(summary['timed']) and set(summary['timed'])==set(summary['entries']) and all(
        t['strict'] and t['timing'] for t in summary['timed'].values())
    strict_partial=any(p['strictUnderResearchConstraints'] for p in paths.values())
    # B の根拠は Chromium でも再測定した部分経路、またはそこで明示的に測った新規姿勢。
    b=strict_partial or any(
        'mesh' not in row['failures'] and not row['failures'] and raw['paths'][name][i]['max']<=LIMIT
        for name in paths for i,row in enumerate(pack['paths'][name]['frames'])
        if name.startswith(('strict-edge','geometric-','timed-'))
    )
    classification='D' if errors else 'A' if a else 'B' if b else 'C' if summary['provisional']=='C' else 'D'
    return {'classification':classification,'errors':errors,'comparisons':comparisons,'paths':paths,
            'blender':raw.get('blender'),'technicalAcceptance':'未判定（研究用の近似条件）',
            'visualAcceptance':'未審査','physicalDeviceAcceptance':'未検証'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('metrics',type=Path)
    args=parser.parse_args()
    file=args.metrics.resolve()
    if not file.is_relative_to(DATA) or file.parent==DATA:
        parser.error('docs/par/ar1/ 内の Chromium 出力を指定してください')
    p=DATA/'replay.json.gz'
    with gzip.open(p,'rt',encoding='utf-8') as f:
        pack=json.load(f)
    raw=load(file)
    report=verify(raw,pack,load(DATA/'summary.json'),hashlib.sha256(p.read_bytes()).hexdigest())
    photographed=list(raw.get('calibration',{}).items())
    for key, rows in raw.get('paths',{}).items():
        photographed.extend((f'{key}-{i:03}', row) for i,row in enumerate(rows) if row.get('shot'))
    for name,row in photographed:
        if not row.get('shot') or any(not (file.parent/'images'/f'{name}-{kind}.jpg').is_file()
                                     for kind in ('game','zoom')):
            report['errors'].append(f'{name} 原画または拡大のファイル不足')
            report['classification']='D'

    (file.parent/'verdict.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'AR-1 {report["classification"]}、技術検収 {report["technicalAcceptance"]}')
    for key,val in report['comparisons'].items():
        print(f'{key} {val["max"]} 深さ差 {len(val["depth"])} 点数差 {len(val["pointCounts"])} 頂点差 {val["skinM"]*1000:.7f}mm')
    for key,val in report['paths'].items():
        print(f'{key} {val["samples"]}点 超過 {val["meshOver"]} 最大 {val["max"]*100:.1f}cm 判定差 {len(val["changes"])}')
    for error in dict.fromkeys(report['errors']):
        print('資料不足',error)
    return 2 if report['classification']=='D' else 0


if __name__=='__main__':
    raise SystemExit(main())
