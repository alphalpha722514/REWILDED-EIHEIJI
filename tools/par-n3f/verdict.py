#!/usr/bin/env python3
"""N3-F の metrics.json を技術項目ごとに判定する。"""
import argparse
import json
import math
import secrets
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / 'cases.json').read_text(encoding='utf-8'))
INDEX = '5bccb9230d429cef15508cf656c56a706fda703ccbd0b76229e491321a95ed0d'
D = dict(v=12, link='B', connect=.18, fx=4, gh=2, snd=2, hol=1)
MOVE = dict(dur=.46, a0=.12, a1=.22, chain=.30, mul=1.5, lunge=.60, poise=10,
            anim='spinUp', cancel=0, stam=0, shape='slash', arc=2)
SHOTS = ('early60', 'normal60', 'late60')
POSES = ('P0','P1','P2','P2b','P3','P4')
VIEWS = ('game','front','side','back','right25')
GAPS = ('rootM','tipM','angleDeg','hausdorffM')
PA05 = {'loR_torso','loL_torso','upR_torso','upL_torso','armR_head','armL_head',
        'loR_legs','weapon_torso','weapon_head','weapon_legs'}
PA02 = {'sheath_legs','sheath_torso'}
PA11 = {'arms_cross','blade_arms','sheath_arms','weapon_sheath'}
PAIRS = PA05 | PA02 | PA11
GRID = .012
# 数値の丸め誤差だけを許す。長さは m、回転は度。
EPS = 1e-7
ROT_EPS = 1e-4


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def angle(a, b):
    la, lb = math.sqrt(sum(x*x for x in a)), math.sqrt(sum(x*x for x in b))
    dot = abs(sum(x*y for x,y in zip(a,b))) / (la*lb)
    return math.degrees(2*math.acos(max(0,min(1,dot))))


def pose_equal(a,b):
    if not a or not b or a.get('joints',{}).keys()!=b.get('joints',{}).keys():
        return False
    def matches(x,y):
        return math.dist(x['p'],y['p'])<=EPS and angle(x['q'],y['q'])<=ROT_EPS
    return (len(a['joints'])==15 and
            all(matches(x,b['joints'][k]) and math.dist(x['s'],b['joints'][k]['s'])<=EPS
                for k,x in a['joints'].items()) and
            all(matches(a[k],b[k]) for k in ('body','chest','head')) and
            all(matches(a['gear'][k],b['gear'][k]) for k in ('weapon','sheath')) and
            all(math.dist(x,y)<=EPS for x,y in zip(a['blade'],b['blade'])))


class Checks:
    def __init__(self):
        self.values = {str(i):{'failures':[], 'missing':[]} for i in range(1,7)}

    def add(self, key, state, message):
        values = self.values[str(key)][state]
        if message not in values:
            values.append(message)

    def fail(self, key, message):
        self.add(key,'failures',message)

    def need(self, key, message):
        self.add(key,'missing',message)

    def finish(self):
        for row in self.values.values():
            row['status'] = ('不合格' if row['failures'] else '資料不足' if row['missing'] else '合格')
        return self.values


def blade_checks(result, run, case, variant):
    rows = [s for s in run.get('sweeps',[]) if s.get('attack',{}).get('id')=='N3']
    pairs = 0
    maxima = {field:None for field in GAPS}
    worst = {}
    expected = 0
    for sweep in rows:
        actual=sweep['samples']
        compared=actual or sweep.get('referenceNoEligibleTarget',[])
        expected+=len(compared)
        for sample in compared:
            old = sample.get('oldGap')
            new = sample.get('variants',{}).get(variant)
            if not old or not new or not all(number(g.get(k)) for g in (old,new) for k in GAPS):
                continue
            pairs += 1
            for field in GAPS:
                diff=new[field]-old[field]
                if maxima[field] is None or diff>maxima[field]:
                    maxima[field]=diff
                    worst[field]={'delta':diff,'old':old[field],'candidate':new[field],
                                  'queryClock':sample['queryClock'],'attackClock':sweep['attack']['t'],
                                  'actual':bool(actual)}
    for field, example in worst.items():
        if example['delta']>(ROT_EPS if field=='angleDeg' else EPS):
            result.fail(3,f'{case} {field} が旧N3より悪化 ({example["delta"]:.4g})')
    if not pairs or pairs!=expected:
        result.need(3,f'{case} の判定線と表示の対応に欠測')
    return {'count':pairs,'worst':worst}


def mesh_checks(result, run, case, variant):
    keys=run.get('keys',{})
    entry=run.get('dEntry')
    coverage=run.get('coverage',{})
    rows=[(k, v['seconds'],v.get('samples',{}).get(variant))
          for k,v in keys.items()]
    dense=run.get('interpolation',{}).get(variant,[])
    rows += [('補間',row['t'],row['visual']) for row in dense]
    inherited={}
    added={}
    missing=False
    counted=set()
    for label, seconds, sample in rows:
        mesh=(sample or {}).get('mesh') or {}
        if not all(number(mesh.get(k,{}).get('d')) for k in PAIRS):
            missing=True
        for k in sorted(PAIRS & mesh.keys()):
            d=mesh[k].get('d')
            if not number(d) or d<=GRID:
                continue
            from_d=(abs(seconds-(coverage.get('start') or -10))<=EPS and pose_equal(sample,entry)
                    and (entry.get('mesh') or {}).get(k,{}).get('d')==d)
            index=(k,round(seconds,9),from_d)
            if index in counted:
                continue
            counted.add(index)
            dest=inherited if from_d else added
            item=dest.setdefault(k,{'count':0,'maxM':0})
            item['count']+=1
            if d>item['maxM']:
                item.update(maxM=d,seconds=seconds,pose=label)
    if added:
        result.fail(4,f'{case} の新規超過 ({", ".join(added)})')
    if missing or not dense or len(keys)!=len(POSES):
        result.need(4,f'{case} の主要ポーズまたは補間の面計測が不足')
    return {'inherited':inherited,'new':added}


def motion_rows(rows):
    def plane_angle(a,b):
        return math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(a,b))))))
    stats={'leftWristStepM':0., 'elbowBendStepDeg':0., 'elbowPlaneStepDeg':0.,
           'jointStepDeg':0., 'rotationStepDeg':{'weapon':0.,'sheath':0.},
           'translationStepM':{'weapon':0.,'sheath':0.},
           'feet':[{'supportIntervals':[], 'supportSlideStepM':0., 'footStepM':0., 'footTurnStepDeg':0.}
                   for _ in range(2)]}
    for i, foot in enumerate(stats['feet']):
        begin=None
        for t, visual in rows:
            supported=any(visual['feet'][i]['support'])
            if supported and begin is None:
                begin=t
            if not supported and begin is not None:
                foot['supportIntervals'].append([begin,t])
                begin=None
        if begin is not None:
            foot['supportIntervals'].append([begin,rows[-1][0]])
    for (_,a),(_,b) in zip(rows,rows[1:]):
        L,R=a['left'],b['left']
        stats['leftWristStepM']=max(stats['leftWristStepM'],abs(L['wristM']-R['wristM']))
        stats['elbowBendStepDeg']=max(stats['elbowBendStepDeg'],abs(L['bendDeg']-R['bendDeg']))
        if L['plane'] and R['plane']:
            stats['elbowPlaneStepDeg']=max(stats['elbowPlaneStepDeg'],plane_angle(L['plane'],R['plane']))
        stats['jointStepDeg']=max(stats['jointStepDeg'],
                                  *(angle(a['joints'][k]['q'],b['joints'][k]['q']) for k in a['joints']))
        for part in ('weapon','sheath'):
            u,v=a['gear'][part],b['gear'][part]
            stats['translationStepM'][part]=max(stats['translationStepM'][part],math.dist(u['p'],v['p']))
            stats['rotationStepDeg'][part]=max(stats['rotationStepDeg'][part],angle(u['q'],v['q']))
        for i, foot in enumerate(stats['feet']):
            u,v=a['feet'][i],b['feet'][i]
            foot['footTurnStepDeg']=max(foot['footTurnStepDeg'],angle(u['q'],v['q']))
            for j,(m,n) in enumerate(zip(u['points'],v['points'])):
                p,q=m['world'],n['world']
                foot['footStepM']=max(foot['footStepM'],math.dist(p,q))
                if u['support'][j] and v['support'][j]:
                    foot['supportSlideStepM']=max(foot['supportSlideStepM'],math.hypot(p[0]-q[0],p[2]-q[2]))
    return stats


def continuity_checks(result, run, case, variant):
    frames=run.get('frames',[])
    dense=run.get('interpolation',{}).get(variant,[])
    keys=run.get('keys',{})
    def sample(key):
        return keys.get(key,{}).get('samples',{}).get(variant)
    entry=run.get('dEntry')
    p0,p4=sample('P0'),sample('P4')
    if not p0 or not entry or keys['P0'].get('reason')!='entry':
        result.need(2,f'{case} の切替その瞬間の装備資料が不足')
    else:
        for name in ('weapon','sheath'):
            a,b=entry['gear'][name],p0['gear'][name]
            if math.dist(a['p'],b['p'])>EPS or angle(a['q'],b['q'])>ROT_EPS:
                result.fail(2,f'{case} の入口で {name} の世界変換が不連続')
    if not p4:
        result.need(2,f'{case} の出口の候補資料が不足')
    bad_mount=any(not g.get('right') or not g['sheath'].get('onWaist')
                  for g in (r['visual']['gear'] for r in dense))
    if bad_mount:
        result.fail(2,f'{case} で右手または腰の親を失う')
    elif p0 and any(
        math.dist(p0['gear']['weapon']['inRight'],r['visual']['gear']['weapon']['inRight'])>EPS or
        angle(p0['gear']['weapon']['rotationInRight'],r['visual']['gear']['weapon']['rotationInRight'])>ROT_EPS
        for r in dense
    ):
        result.fail(2,f'{case} の右手局所で柄が動く')
    elif not dense:
        result.need(2,f'{case} の装備の連続資料が不足')
    dt=[b['t']-a['t'] for a,b in zip(dense,dense[1:])]
    if not dt or max(dt)>1/120+EPS or any(x < -EPS for x in dt):
        result.need(5,f'{case} に 1/120 秒以下の補間資料が不足')
    if not frames or any(not number(r.get('seconds')) for r in frames):
        result.need(5,f'{case} のゲーム時計が不足')
    if run.get('coverage',{}).get('posesOnly'):
        result.need(5,'実フレームへの候補の適用、停止解除と復帰の実測が未提出')
    if case=='earlyN1' and run.get('coverage',{}).get('posesOnly'):
        result.need(2,'N3→N1 の候補の直接受け渡し姿勢が未提出')
    release=[{'raw':b['raw'],'previousClock':(a.get('attack') or {}).get('t'),
              'clock':(b.get('attack') or {}).get('t'),
              'oldMotion':motion_rows([(a['wall'],a['visual']),(b['wall'],b['visual'])])}
             for a,b in zip(frames,frames[1:]) if a['hitstop']>0 and b['hitstop']<=0]
    return {'samples':len(dense),'stepMaxS':max(dt,default=None),
            'oldMotion':motion_rows([(r['wall'],r['visual']) for r in frames]),
            'diagnosticMotion':motion_rows([(r['t'],r['visual']) for r in dense]),
            'hitstopReleaseFrames':release}


def image_check(run, variant, file_exists):
    images,keys=run.get('images',{}),run.get('keys',{})
    for pose in POSES:
        if not {'old',variant}.issubset(keys.get(pose,{}).get('samples',{})):
            return False
        for view in VIEWS:
            view_row=images.get(pose,{}).get(view,{})
            rect=view_row.get('sourceRectPx',[])
            if (view_row.get('clipped') is not False or len(rect)!=4 or
                not (0<rect[2]-rect[0]<1280 and 0<rect[3]-rect[1]<720)):
                return False
            for role in ('native','crop'):
                files=view_row.get(role,[])
                if len(files)<2 or not all(file_exists(f) for f in files):
                    return False
    return keys['P2'].get('reason')=='hitstop' and keys['P0'].get('reason')=='entry'


def performance(result, run, case, variant):
    rules=run.get('rules',{})
    if not rules:
        result.need(1,f'{case} の性能設定が不足')
        return
    if (any(rules.get('move',{}).get(k)!=v for k,v in MOVE.items())
        or any(rules.get('D',{}).get(k)!=v for k,v in D.items())
        or rules.get('bufferSeconds')!=.35 or rules.get('windowExtra')!=.02
        or rules.get('stopLight')!=.05 or rules.get('travelPrototype') is not False):
        result.fail(1,f'{case} の凍結設定が異なる')
    cover=run.get('coverage',{})
    if cover.get('overlaysRestored') is False:
        result.fail(1,f'{case} の表示診断後に状態差分')
    if cover.get('start') is None or cover.get('end') is None or not cover.get('reachedD'):
        result.need(1,f'{case} の N1→D→N3 の記録が不足')
    starts=[e for e in run.get('events',[]) if e['kind']=='start' and (e.get('attack') or {}).get('id')=='N3']
    expected={'early60':1/6,'normal60':13/60,'late60':.35}
    if case in expected:
        t=(starts[0].get('from') or {}).get('t') if starts else None
        if not number(t):
            result.need(1,f'{case} の接続時計が不足')
        elif abs(expected[case]-t)>EPS:
            result.fail(1,f'{case} の接続時計が異なる ({t:.8g})')
    if not run.get('sweeps') or not (rules.get('aim') and rules.get('poise') and rules.get('speeds')):
        result.need(1,f'{case} の本番の判定線または武器係数が不足')
    baseline=run.get('performanceBaseline')
    candidate=run.get('performanceCandidates',{}).get(variant)
    if cover.get('posesOnly') is not False or not baseline or not candidate:
        result.need(1,'候補を表示更新に適用した走行と旧版の全行比較が未提出')
    elif baseline!=candidate:
        result.fail(1,f'{case} の候補と旧版の戦闘ログに差分')


def evaluate(metrics, file_exists=lambda _:False):
    report={}
    for variant in ('A','B'):
        result=Checks()
        details={}
        chromium=(metrics.get('environment')=='chromium' and 'Chrome/' in metrics.get('userAgent','')
                  and metrics.get('indexSHA256')==INDEX
                  and metrics.get('sourceUnchanged') is True and metrics.get('gridM')==GRID)
        cases=metrics.get('cases',{}) if metrics.get('schema')==1 else {}
        if not chromium:
            result.need(6,'同じ本体を使った Chromium・正式モデルの資料が不足')
        errors=metrics.get('errors',{})
        if errors:
            result.need(6,'Chromium の失敗または未取得の条件がある')
        for case, spec in CASES.items():
            run=cases.get(case)
            if not run:
                for key in range(1,7):
                    result.need(key,f'{case} の資料が不足')
                continue
            if run.get('spec',{}).get('dt')!=spec['dt']:
                result.need(5,f'{case} の刻みが指定と異なる')
            if chromium and run.get('rules',{}).get('three')!='128':
                result.need(6,f'{case} の three.js r128 の証拠が不足')
            performance(result,run,case,variant)
            details[case]={'blade':blade_checks(result,run,case,variant),
                           'mesh':mesh_checks(result,run,case,variant),
                           'continuity':continuity_checks(result,run,case,variant)}
            if case in SHOTS and not image_check(run,variant,file_exists):
                result.need(6,f'{case} の命中姿勢・原画・同視点拡大が不足')
        checks=result.finish()
        if not chromium:
            # 予備の反例は表示する。ブラウザー審査の結果には用いない。
            for row in checks.values():
                row['status']='資料不足'
        overall=('不合格' if any(r['status']=='不合格' for r in checks.values())
                 else '合格' if all(r['status']=='合格' for r in checks.values()) else '資料不足')
        pa05_fail=any(PA05 & (set(m['mesh']['inherited']) | set(m['mesh']['new'])) for m in details.values())
        report[variant]={'technical':overall,'checks':checks,'details':details,
                         'PA-05':('不合格' if pa05_fail else checks['4']['status']) if chromium else '資料不足'}
    return report


def review_package(root, metrics, variant):
    from PIL import Image
    from capture import ROOT, SCREEN, image_path, placed_crop, sheets, write_json

    if not root.is_relative_to(ROOT):
        raise ValueError('撮影結果は作業フォルダ内に置いてください')
    out=root/'independent-review'
    if out.exists():
        raise FileExistsError(out)
    old_key=json.loads((root/'key.json').read_text(encoding='utf-8'))
    source={v:k for k,v in old_key.items()}
    labels=['M','N']
    secrets.SystemRandom().shuffle(labels)
    pairs=dict(zip(('old',variant),labels))
    for case in SHOTS:
        (out/'images'/case).mkdir(parents=True)
        for pose in POSES:
            for view in VIEWS:
                samples=metrics['cases'][case]['keys'][pose]['samples']
                rect=placed_crop([samples[v]['views'][view]['boundsPx'] for v in pairs],SCREEN)
                for v,label in pairs.items():
                    original=image_path(root,case,pose,source[v],view)
                    image_path(out,case,pose,label,view).write_bytes(original.read_bytes())
                    with Image.open(original) as img:
                        img.crop(rect).resize(SCREEN,Image.Resampling.LANCZOS).save(
                            image_path(out,case,pose,label,view,True))
    sheets(out, labels, {name:metrics['cases'][name] for name in SHOTS})
    write_json(out/'key.json',{v:k for k,v in pairs.items()})
    print(f'{out.relative_to(ROOT)} に独立審査用の原画180枚・拡大180枚・一覧30枚と札の対応表を保存しました。')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('metrics',type=Path)
    output=parser.add_mutually_exclusive_group()
    output.add_argument('--json',action='store_true',help='判定と根拠の JSON を標準出力に出す')
    output.add_argument('--review',choices=('A','B'),help='技術合格の一案と旧 N3 の伏せた画像を作る')
    args=parser.parse_args()
    try:
        metrics=json.loads(args.metrics.read_text(encoding='utf-8'))
        root=args.metrics.resolve().parent
        def exists(relative):
            path=(root/relative).resolve()
            return path.is_relative_to(root) and path.is_file()
        verdict=evaluate(metrics,exists)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,ZeroDivisionError) as error:
        print(f'資料不足（metrics.json を判定できません） {error}',file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(verdict,ensure_ascii=False,indent=2,allow_nan=False))
    else:
        names=('性能の保護','保持と鞘','刃と判定の整合','PA-05・02・11 の貫通','連続性','Chromium 実現性')
        for variant, row in verdict.items():
            print(f'案{variant} 技術審査 {row["technical"]} / PA-05 全体 {row["PA-05"]}')
            for (key,check),name in zip(row['checks'].items(),names):
                print(f'  ({key}) {name} {check["status"]}')
                for line in (check['failures'] or check['missing'])[:4]:
                    print(f'      {line}')
    if args.review:
        if verdict[args.review]['technical']!='合格':
            print('独立審査の起動条件を満たさないため画像の組み直しは保留です。')
            return 1 if verdict[args.review]['technical']=='不合格' else 2
        try:
            review_package(root,metrics,args.review)
        except (OSError,ValueError,KeyError) as error:
            print(f'資料不足（独立審査の画像） {error}',file=sys.stderr)
            return 2
    grades=[v['technical'] for v in verdict.values()]
    return 0 if '合格' in grades else 1 if '不合格' in grades else 2


if __name__=='__main__':
    sys.exit(main())
