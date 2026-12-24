#!/usr/bin/env python3
"""AR-4：vis.py の記録から、段階ごとの可視率・面積・長さ・遮った物・UI の重なり・隠れた時間を表にする。使い方：python3 tools/par-ar4/vistable.py 出力.json vis1.json …"""
import json, sys
from pathlib import Path
R = [x for f in sys.argv[2:] for x in json.loads(Path(f).read_text())]; t = lambda r: r['t'] if r['id'] == 'N3' else r['lt']; out = []
PH = {'溜め 0〜0.12': (0, .12), '命中 0.12〜0.18': (.12001, .18), '振り抜き 0.18〜0.30': (.18001, .30), '復帰 0.30〜0.46': (.30001, .46), '戻り 0.46〜0.72': (.46001, .73), '0.15〜0.30': (.15, .30), '0.15〜0.583': (.15, .5834)}
for x in R:
    rows = [r for r in x['rows'] if (r['id'] == 'N3' or r['phase'] == 'tail') and t(r) is not None]; o = {'name': x['name'], 'screen': x['screen'], 'phase': {}}
    for n, (a, b) in PH.items():
        l = [r['vis'] for r in rows if a-1e-6 <= t(r) <= b+1e-6]
        if not l: continue
        s = lambda k, w: sum(v[k][w] for v in l); by = {}
        for v in l:
            for part in v['by'].values():
                for k, n2 in part.items(): by[k] = by.get(k, 0)+n2
        hid = sum(by.values()); al = s('all', 'blade')+s('all', 'handle')
        o['phase'][n] = {'frames': len(l), 'blade': round(s('seen', 'blade')/max(1, s('all', 'blade')), 3), 'handle': round(s('seen', 'handle')/max(1, s('all', 'handle')), 3), 'areaPx': round(al/len(l)), 'seenPx': round((s('seen', 'blade')+s('seen', 'handle'))/len(l)), 'lenPx': round(sum(v['len'] for v in l)/len(l)), 'seenLenPx': round(sum(v['seenLen'] for v in l)/len(l)), 'occluder': {k: round(v/hid, 2) for k, v in sorted(by.items(), key=lambda q: -q[1])} if hid else {}, 'uiPx': round(sum(v['ui'] for v in l)/len(l), 1)}
    def longest(f):
        run = best = 0; at = None; cur = None
        for r in rows:
            if f(r['vis']): cur = cur or r['key']; run += 1
            else: run = 0; cur = None
            if run > best: best, at = run, (cur, r['key'])
        return {'ms': round(best*1000/60), 'at': at}
    stop = [r for r in rows if r['id'] == 'N3' and sum(1 for q in rows if q['key'] == r['key']) > 1]
    o['hidden'] = longest(lambda v: v['seen']['blade']+v['seen']['handle'] < 1); o['hiddenBlade'] = longest(lambda v: v['seen']['blade'] < 1); o['under20'] = longest(lambda v: v['seen']['blade'] < .2*max(1, v['all']['blade']))
    o['hitstop'] = {'key': stop[0]['key'], 'frames': len(stop), 'blade': round(stop[0]['vis']['seen']['blade']/max(1, stop[0]['vis']['all']['blade']), 2), 'seenPx': round(stop[0]['vis']['seen']['blade']), 'seenLenPx': round(stop[0]['vis']['seenLen'])} if stop else None
    o['edge'] = max(r['vis'].get('edge', 0) for r in rows); o['camera'] = [round(min(r['cam']['distance'] for r in rows), 2), round(max(r['cam']['distance'] for r in rows), 2), round(rows[0]['cam']['height'], 2)]
    o['frames'] = [{'key': r['key'], 'blade': [round(r['vis']['seen']['blade']), round(r['vis']['all']['blade'])], 'handle': [round(r['vis']['seen']['handle']), round(r['vis']['all']['handle'])], 'len': [round(r['vis']['seenLen']), round(r['vis']['len'])], 'ui': round(r['vis']['ui'])} for r in rows]; out.append(o)
    print(o['name'], o['screen'], 'カメラ', o['camera'], '隠れ', o['hidden'], '刃だけ', o['hiddenBlade'], '停止のコマ', o['hitstop'], 'はみ出し', o['edge'])
    for n, p in o['phase'].items(): print('   ', n, p)
Path(sys.argv[1]).write_text(json.dumps(out, ensure_ascii=False)+'\n')
