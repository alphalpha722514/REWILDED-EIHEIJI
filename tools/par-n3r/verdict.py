#!/usr/bin/env python3
"""技術・同期・性能を合格／不合格／資料不足で評価し、距離図と実戦比較を出す。"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from balance import HERE, report

CASES=json.loads((HERE/'cases.json').read_text())
POSES={'P0','P1','P2','P2b','P3','P4'}
MESH={'loL_torso','loR_torso','upL_torso','upR_torso','armL_head','armR_head','loR_legs',
      'weapon_torso','weapon_head','weapon_legs','sheath_legs','sheath_arms','sheath_torso',
      'weapon_sheath','arms_cross','blade_arms'}
MOVE={'dur':.46,'a0':.12,'a1':.22,'chain':.30,'mul':1.5,'lunge':.60,
      'poise':10,'stam':0,'cancel':0,'shape':'slash','kind':'light','anim':'spinUp'}
D={'v':12,'link':'B','connect':.18,'fx':4,'gh':2,'snd':2,'hol':1}
HASH='5bccb9230d429cef15508cf656c56a706fda703ccbd0b76229e491321a95ed0d'
GAPS=('rootM','tipM','angleDeg','hausdorffM')
EPS=1e-7


class Check:
    def __init__(self):
        self.fail=[]
        self.missing=[]

    def need(self, condition, reason):
        if not condition:
            self.missing.append(reason)

    def test(self, condition, reason):
        if not condition:
            self.fail.append(reason)

    def state(self, qualified=True):
        return '不合格' if self.fail and qualified else '資料不足' if self.missing or not qualified else '合格'

    def as_dict(self, qualified):
        return {'state':self.state(qualified), 'fail':self.fail,'missing':self.missing}


def same(x,y):
    if type(x) is not type(y) and not (isinstance(x,(int,float)) and isinstance(y,(int,float))):
        return False
    if isinstance(x,dict):
        return x.keys()==y.keys() and all(same(x[k],y[k]) for k in x)
    if isinstance(x,list):
        return len(x)==len(y) and all(same(a,b) for a,b in zip(x,y))
    if isinstance(x,(float,int)) and not isinstance(x,bool):
        return abs(x-y)<=EPS
    return x==y


def distance(x,y):
    return math.dist(x,y)


def angle(x,y):
    cosine=abs(sum(a*b for a,b in zip(x,y)))/(math.hypot(*x)*math.hypot(*y))
    return 2*math.degrees(math.acos(min(1,cosine)))


def exceed(mesh):
    return {pair:v['d'] for pair,v in (mesh or {}).items()
            if pair in MESH and v['d']>.012+EPS}


def qualified(data):
    return (data.get('environment')=='chromium' and bool(re.search(r'Chrome/\d+',data.get('userAgent','')))
            and data.get('indexSHA256')==HASH and data.get('sourceUnchanged') is True
            and data.get('schema')==1 and data.get('gridM')==.012
            and len(data.get('glbSHA256',{}))==2
            and all((HERE/f).is_file() and hashlib.sha256((HERE/f).read_bytes()).hexdigest()==d
                    for f,d in data.get('toolSHA256',{}).items())
            and len(data.get('toolSHA256',{}))==7)


def attack_checks(name,old,new,perf,balance,comparison):
    for run in (old,new):
        r=run['rules']
        perf.test(all(r['move'].get(k)==v for k,v in MOVE.items()) and r['D']==D and r['three']=='128'
                  and r['thickness']==.32 and r['buffer']==.35 and r['speeds']['nata2']==1,
                  f'{name}/{run["variant"]} の固定設定')
        perf.need(run['entry'] is not None and run['coverage']['reachedD'],f'{name} の D→N3 資料')
    if not old['entry'] or not new['entry']:
        return
    perf.test(same(old['rules'],new['rules']) and same(old['entry']['shape'],new['entry']['shape']),
              f'{name} の設定または D の入口が新旧で異なる')
    if old.get('context') and new.get('context'):
        perf.test(same(old['context'],new['context']), f'{name} の初期状態・乱数列・カメラが異なる')
        perf.test(old['context']['cameraYaw']==25 and old['context']['camFix'] and
                  old['context']['aim']['v']==1 and old['context']['model']=='nata2' and old['context']['sheath']=='sheath',
                  f'{name} のカメラ・狙い・モデル')
    else:
        perf.need(False,f'{name} の Chromium 初期状態の照合')
    stop_at=comparison['firstContactDifferenceUpdate']
    def before(r):
        return stop_at is None or r['update']<stop_at
    for field in ('rows','sweeps'):
        def invariant(run):
            comps=[]
            for r in run[field]:
                if not before(r):
                    break
                if field=='rows':
                    comps.append([r['before'],r['after'],r['foes'],r.get('frozen')])
                elif r['id']!='N3':
                    comps.append([r['id'],r['lo'],r['hi'],r['used'],r['contacts']])
            return comps
        perf.test(same(invariant(old),invariant(new)),f'{name} の初回分岐前の {field} が異なる')
    if name in ('early60','normal60','late60'):
        t={'early60':10/60,'normal60':13/60,'late60':21/60}[name]
        perf.test(same(t,new['entry']['clock']['t']),f'{name} の D 連携時刻')
    if name=='earlyN1':
        nxt=next((e for e in new['events'] if e['name']=='start' and e['from'] and e['from']['id']=='N3'),None)
        perf.test(nxt and same(nxt['from']['t'],.30),f'{name} の N3→N1 の受付')
    if name=='afterN2':
        perf.test(new['entry']['clock'] is None,f'{name} の N2 終了後の入力')
    for r in (old,new):
        by_move=set()
        contacts=0
        for sw in r['sweeps']:
            if sw['id']!='N3':
                continue
            perf.test(sw['lo']>=.12-EPS and sw['hi']<=.24+EPS and sw['hi']>=sw['lo'],
                      f'{name}/{r["variant"]} 更新{sw["update"]} の判定窓')
            perf.need('shadowRestored' in sw,f'{name}/{r["variant"]} の無副作用照合')
            if 'shadowRestored' in sw:
                perf.test(sw['shadowRestored'],f'{name}/{r["variant"]} の比較照会で姿勢・戦闘状態が変わった')
            expected=max(2,math.ceil((sw['hi']-sw['lo'])/.008))+1
            perf.test(len(sw['lines'])==expected and len(sw['used']) in (0,expected),
                      f'{name}/{r["variant"]} 更新{sw["update"]} の小区間')
            for hit in sw['contacts']:
                contacts+=1
                balance.test(hit['enemy']['id'] not in by_move and .12-EPS<=hit['t']<=.24+EPS,
                             f'{name}/{r["variant"]} 更新{sw["update"]} の重複または窓外')
                by_move.add(hit['enemy']['id'])
                balance.test(same(hit['stopAfter'],max(.05,hit['stopBefore'])),
                             f'{name}/{r["variant"]} 更新{sw["update"]} の命中停止')
        if name in ('early60','normal60','late60'):
            balance.test(bool(contacts),f'{name}/{r["variant"]} の正面1.9mで第三段が空振り')
        if name=='miss':
            balance.test(contacts==0,f'{name}/{r["variant"]} の5mで第三段が命中')
    damages=lambda r:{c['damage'] for c in r['n3Contacts']}
    a,b=map(damages,[comparison['old'],comparison['candidate']])
    if a and b:
        perf.test(same(sorted(a),sorted(b)),f'{name} の同装備で N3 の生ダメージが異なる')


def pose_checks(name,new,technology,whole):
    e=new['entry']
    if not e:
        return {}
    first=e['visual']
    technology.need(e['previous'] and e['previous']['rendered'],
                    f'{name} の直前に表示された入口の証跡')
    technology.test(first['gear']['right'] and first['gear']['hipParent'],
                    f'{name} の入口で右手または腰の親が一致しない')
    held=[r for r in new['steps'] if r['atk'] and r['atk']['id']=='N3']
    zero=[r for r in held if abs(r['atk']['t'])<=EPS]
    for r in zero:
        technology.test(same(e['shape'],r.get('entryShape')),f'{name} の入口世界姿勢の一致')
    technology.need(held and new['end'] and any(not r['atk'] for r in new['steps']) or name in ('earlyN1','mash'),
                    f'{name} の復帰の資料')
    all_poses=[('entry',first,True)]
    all_poses.extend((f'update {r["update"]} / t={r["atk"]["t"]:.6f}',r['visual'],
                      abs(r['atk']['t'])<=EPS and same(e['shape'],r.get('entryShape'))) for r in held)
    all_poses.extend((f'dense {r["update"]} / {r["t"]}',r['visual'],False) for r in new['dense'])
    exits=[r for r in new['steps'] if not r['atk']]
    next_pose=next((r for r in new['steps'] if r['atk'] and r['atk']['id']!='N3'),None)
    if next_pose:
        exits.append(next_pose)
    all_poses.extend((f'exit {r["update"]}',r['visual'],False) for r in exits)
    inherited,new_excess={},{}
    for stamp,v,entry_same in all_poses:
        m=v.get('mesh')
        technology.need(m is not None and MESH<=m.keys(),f'{name} {stamp} の面資料')
        if not m:
            whole.need(False,f'{name} {stamp} の面資料')
        for pair,d in exceed(m).items():
            store=inherited if entry_same else new_excess
            if pair not in store or d>store[pair]['m']:
                store[pair]={'m':d,'when':stamp}
    whole.test(not inherited and not new_excess,f'{name} PA-05／02／11 で1.2cm超過')
    for pair,x in new_excess.items():
        technology.test(False,f'{name} {x["when"]} {pair} {100*x["m"]:.1f}cm')
    max_reach=0
    motion=[]
    old_pose=first
    for r in [*held,*exits]:
        v=r['visual']
        if r in held:
            technology.test(v['gear']['right'] and v['gear']['hipParent'] and same(first['gear']['local'],v['gear']['local'])
                            and angle(first['gear']['localQ'],v['gear']['localQ'])<=1e-4
                            and same(first['gear']['hipLocal'],v['gear']['hipLocal']),
                            f'{name} 更新{r["update"]} の保持・腰局所')
            technology.test(same([a['lengths'] for a in first['arms']],[a['lengths'] for a in v['arms']]),
                            f'{name} 更新{r["update"]} の骨長')
        for a in (r.get('supports') or []):
            max_reach=max(max_reach,a['residualM'])
            if r in held and r['atk']['t']*r['atk']['sp']>=.10-EPS and a['phase'] in (0,1):
                technology.test(a['residualM']<=EPS,f'{name} 更新{r["update"]} の支持点に未到達')
        motion.append({'update':r['update'],'clock':r['atk']['t'] if r['atk'] else None,
          'sheathM':distance(old_pose['gear']['hip']['p'],v['gear']['hip']['p']),
          'sheathDeg':angle(old_pose['gear']['hip']['q'],v['gear']['hip']['q']),
          'gripM':distance(old_pose['gear']['mount']['p'],v['gear']['mount']['p']),
          'gripDeg':angle(old_pose['gear']['mount']['q'],v['gear']['mount']['q']),
          'heelToeM':[[distance(u['p'],w['p']) for u,w in zip(a['points'],b['points'])]
                      for a,b in zip(old_pose['feet'],v['feet'])],
          'feetDeg':[angle(a['q'],b['q']) for a,b in zip(old_pose['feet'],v['feet'])]})
        old_pose=v
    if any(b['atk']['t']-a['atk']['t']>1/120+EPS for a,b in zip(held,held[1:])):
        technology.need(bool(new['dense']),f'{name} の 1/120秒診断')
    frozen=[f for f in new['frames'] if f['selected']=='held' and f['stopBefore']>0]
    by_raw={f['raw']:f for f in new['frames']}
    for f in frozen:
        p=by_raw.get(f['raw']-1)
        if p:
            technology.test(same(p['blade'],f['blade']) and same(p['paintClock'],f['paintClock']),
                            f'{name} コマ{f["raw"]} の停止時の刃')
    thaw=next((f for f in new['frames'] if f['selected']=='updated' and
               any(g['raw']<f['raw'] for g in frozen)),None)
    if name in ('early60','normal60','late60'):
        technology.need(frozen and thaw,f'{name} の表示上の命中停止と解除')
    return {'inherited':inherited,'new':new_excess,'maxToeResidualM':max_reach,
            'frozenFrames':len(frozen),'resumeRaw':thaw['raw'] if thaw else None,'motion':motion}


def sync_checks(name,old,new,sync):
    result={}
    for run in (old,new):
        used=[l for r in run['sweeps'] if r['id']=='N3' for l in r['used']]
        sync.need(bool(used),f'{name}/{run["variant"]} の実判定線')
        sync.need(all('gap' in l for l in used),f'{name}/{run["variant"]} の表示時刻')
        measured=[l for l in used if 'gap' in l]
        immediate=[l['sameStateModelGap'] for l in measured if l.get('sameStateModelGap')]
        key=run['variant']
        result[key]={'used':len(used),'max':{k:max((l['gap'][k] for l in measured),default=None) for k in GAPS},
                     'sameStatePaintPairs':len(immediate),
                     'sameStateMax':{k:max((l[k] for l in immediate),default=None) for k in GAPS}}
        if key=='candidate':
            for k in GAPS:
                lim=1e-4 if k=='angleDeg' else EPS
                sync.test(all(l['gap'][k]<=lim for l in measured) and all(l[k]<=lim for l in immediate),
                          f'{name} の刃の {k} が同じ時刻・位置の実モデルと不一致')
            painted=[r for r in run['steps'] if r['atk'] and r['atk']['id']=='N3']
            sync.need(all('postCandidateQuery' in r for r in painted),f'{name} の表示後の照会')
            sync.test(all(same(r['visual']['blade'],r['postCandidateQuery']) for r in painted if r.get('postCandidateQuery')),
                      f'{name} の描画モデルと描画後候補線の一致')
            if name in ('early60','normal60','late60'):
                sync.need(immediate,f'{name} の描画された更新との照合')
    if all(result[v]['sameStateMax']['hausdorffM'] is not None for v in result):
        sync.test(result['candidate']['sameStateMax']['hausdorffM']<result['old']['sameStateMax']['hausdorffM'],
                  f'{name} で旧の更新後表示との差から改善を確認できない')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('metrics',type=Path)
    parser.add_argument('--balance-review',type=Path,help='顕著な性能差や視認性の事前審査記録')
    args=parser.parse_args()
    metrics=args.metrics.resolve()
    if not metrics.is_relative_to(HERE):
        parser.error('tools/par-n3r/ 内の測定結果を指定してください')
    data=json.loads(metrics.read_text(encoding='utf-8'))
    out=metrics.parent
    native=qualified(data)
    performance,tech,whole,sync,balance,media=(Check() for _ in range(6))
    checks={'固定仕様と既存挙動':performance,'技術条件':tech,'PA-05・02・11 全体':whole,
            '判定と表示の同期':sync,'バランス':balance,'匿名審査資料':media}
    comparisons=report(data,out)
    for c in checks.values():
        c.need(native,'真正な Chromium と入力ハッシュの記録')
        c.need(not data.get('errors'),'捕捉エラーのない測定')
        c.need(set(CASES)<=comparisons.keys(),'全定義ケースの新旧測定')
    result={}
    for name,comparison in comparisons.items():
        old,new=[data['cases'][name][k] for k in ('old','candidate')]
        performance.test(name in CASES and old['spec']==new['spec']==CASES.get(name),f'{name} 入力条件の一致')
        attack_checks(name,old,new,performance,balance,comparison)
        result[name]={'pose':pose_checks(name,new,tech,whole),'sync':sync_checks(name,old,new,sync),
                      'battleAndRange':comparison}
    slices=[s for r in comparisons.values() if r['fixedComparison'] for s in r['fixedComparison']['slices']]
    balance.need(slices and not any(s['extentReached'] for s in slices),'比較領域の端まで命中が残らない資料')
    if slices and any(s['areasM2'][1]+s['areasM2'][2]>EPS for s in slices):
        # 「著しい」の閾値は定義しない。定量表の結果に対する事前審査を紐づける。
        assessment=None
        if args.balance_review:
            path=args.balance_review.resolve()
            if not path.is_relative_to(HERE):
                parser.error('性能差の評価は tools/par-n3r/ 内に置いてください')
            assessment=json.loads(path.read_text(encoding='utf-8'))
        required={'range','unseen','rearHeight','close','cause'}
        bound=assessment and assessment.get('metricsSHA256')==hashlib.sha256(metrics.read_bytes()).hexdigest()
        entries=assessment.get('criteria',{}) if bound else {}
        for k in sorted(required):
            item=entries.get(k,{})
            balance.need(item.get('comment') and item.get('state') in ('合格','不合格'),
                         f'{k} の性能事前審査')
            balance.test(item.get('state')!='不合格',f'{k} に重大な差')
    for name in ('early60','normal60','late60'):
        record=data.get('media',{}).get(name,{})
        media.need(len(record.get('shots',{}))==24 and len(record.get('videos',{}))==2 and not record.get('errors'),
                   f'{name} の4視点の原画・拡大と2動画')
    result_states={k:c.as_dict(native) for k,c in checks.items()}
    result_states['技術審査']={'state':('不合格' if any(checks[k].state(native)=='不合格' for k in
        ('固定仕様と既存挙動','技術条件','PA-05・02・11 全体','判定と表示の同期')) else
        '資料不足' if any(checks[k].state(native)=='資料不足' for k in
        ('固定仕様と既存挙動','技術条件','PA-05・02・11 全体','判定と表示の同期')) else '合格')}
    (out/'verdict.json').write_text(json.dumps({'checks':result_states,'cases':result},
                                              ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for k,c in result_states.items():
        print(k,c['state'])
        for reason in (c.get('fail',[])[:3]+c.get('missing',[])[:3]):
            print(' ',reason)
    if all(x['state']=='合格' for x in result_states.values()):
        print(f'独立審査用 {out/"blind"}')
        return 0
    return 1 if any(x['state']=='不合格' for x in result_states.values()) else 2


if __name__=='__main__':
    sys.exit(main())
