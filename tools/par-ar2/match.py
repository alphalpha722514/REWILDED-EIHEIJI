#!/usr/bin/env python3
"""AR-2：dense.cjs（Node）と run-chromium.py（Chromium）の全部の点を照合する。1つでも違う・欠ける・壊れていれば「不一致」。
使い方：python3 -B tools/par-ar2/match.py <出力.json> [--sheath=証拠.json] [--at=コミット] <node.json.gz>=<chromium.json.gz> …
見る物：実行ID・版・形（輪郭線1つ・格子・分け目）・点の数・姿勢・正式な検査の全部位（深さ・点の数・場所）・検査点と部位の行列のハッシュ・内訳・足。数は丸めず、差 0 を求める（足の向きだけは atan2 の最後の桁の2つ分まで）。
--at は、測定の後で道具が変わったとき、測った時の版（コミット）と比べる。"""
import gzip, hashlib, json, math, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sha = lambda b: hashlib.sha256(b).hexdigest()
manifest = json.loads((ROOT/'docs/par/arqa-r/manifest.json').read_text(encoding='utf-8'))
PARTS, VALUES, LIMIT = manifest['parts'], manifest['values'], .012
AT = [None]
version = lambda p: subprocess.run(['git', 'show', f'{AT[0]}:{p}'], cwd=ROOT, check=True, capture_output=True).stdout if AT[0] else (ROOT/p).read_bytes()
fin = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def gap(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return max([0]+[gap(a[k], b[k]) for k in a]) if set(a) == set(b) else math.inf
    if isinstance(a, list) and isinstance(b, list):
        return max([0]+[gap(x, y) for x, y in zip(a, b)]) if len(a) == len(b) else math.inf
    if fin(a) and fin(b):
        return abs(a-b)
    return 0 if type(a) is type(b) and isinstance(a, (str, bool)) and a == b else math.inf


def official(o):
    """正式な値の形を単独で確かめる（NaN・欠け・食い違い）。場所が空なのは深さ 0・0点の時だけ。"""
    if set(o) != set(PARTS) | set(VALUES) or not all(fin(o[v]) for v in VALUES):
        return None
    out = {v: o[v] for v in VALUES}
    for k in PARTS:
        v = o[k]
        if not (fin(v['d']) and fin(v['n']) and v['d'] >= 0 and (v['d'] == 0) == (v['n'] == 0) == (v['at'] is None) and abs(v['d']/LIMIT-round(v['d']/LIMIT)) < 1e-6):
            return None
        out[k] = {**v, 'at': v['at'] if v['at'] is not None else '貫通なし'}
    return out


def fixed_ok(a, b, sheath):
    """形・格子・分け目。鞘の格子だけは、最初に呼んだ場所（Chromium は原点から約6.4km の実地点）の丸めで原点が 1e-13m ほどずれるので、
    中身・大きさ・数が同じで原点の差が 1e-8m 以下だという証拠（両方の環境で書き出した値。ハッシュで測定とつながる）がある時だけ認める。"""
    if a == b:
        return True
    strip = lambda f: {**f, 'grids': {k: v for k, v in f['grids'].items() if k != 'sheath'}}
    if strip(a) != strip(b) or not sheath:
        return False
    n, c = sheath['node'], sheath['chromium']
    return n['gridHash'] == a['grids']['sheath'] and c['gridHash'] == b['grids']['sheath'] and all(n[k] == c[k] for k in ('dims', 'tris', 'dist', 'filled')) and gap(n['mn'], c['mn']) <= 1e-8


def match(npath, cpath, sheath=None):
    raw = Path(npath).read_bytes()
    n, c, bad = json.loads(gzip.decompress(raw)), json.loads(gzip.decompress(Path(cpath).read_bytes())), []
    need = lambda ok, what: ok or bad.append(what)
    need(n.get('done') is True and c.get('done') is True, '完了していない')
    need(c.get('sourceRunId') == n.get('runId') and c.get('sourceSHA256') == sha(raw) and c.get('name') == n.get('name'), '別の実行の結果を渡している')
    need(c.get('errors') == [], f"読み込みのエラー {c.get('errors')}")
    need(c['sha256'] == {p: sha(version(p)) for p in c['sha256']} and c['sha256']['index.html'] == manifest['sha256']['index.html'] and c['sha256']['tools/qa/mesh-check.js'] == manifest['sha256']['tools/qa/mesh-check.js'], '版が違う')
    need(c['three'] == manifest['sha256']['three'], 'three.js が違う')
    s = c['setup']
    need(s['revision'] == '128' and s['weapon'] == 'nata2' and s['sheath'] == 'sheath' and s['yaw'] == 25 and all(s['guard'].get(k) == v for k, v in manifest['baseline'].items()), '本編の条件が違う')
    need(n['nataOutline'] is True and c['fixed'] == c['fixedAfter'] and fixed_ok(n['fixed'], c['fixed'], sheath) and n['fixed']['C'] == LIMIT and n['fixed']['chestRestY'] == manifest['chestRestY'] and set(n['fixed']['shapes']) == {'body', 'outline', 'skin'}, '形・格子・分け目が違う')
    need(len(n['rows']) == len(c['rows']) == n['summary']['samples'] and len(n['rows']) >= 2, '点の数が違う')
    t = [r['t'] for r in n['rows']]
    need(all(map(fin, t)) and all(a < b for a, b in zip(t, t[1:])) and len(n['spans']) == len(t)-1, '時刻に欠け・重複・逆転がある')
    top, over, worst = 0, 0, 0
    for i, (a, b) in enumerate(zip(n['rows'], c['rows'])):
        x, y = official(a['official']), official(b['official'])
        if x is None or y is None:
            bad.append(f'{i} 正式な値の形が壊れている')
            continue
        yaw = [[f.pop('yaw') for f in r['feet']] for r in (a, b)]
        d = {'正式な値': gap(x, y), '姿勢': b['poseGap'], '診断': gap(a['detail'], b['detail']), '足': gap(a['feet'], b['feet']), '最大': gap(a['max'], b['max'])} | ({'超えた点': gap(a.get('deep', {}), b['deep'])} if 'deep' in b else {})
        for k, v in d.items():
            if v != 0:
                bad.append(f"{i} t={a['t']} {k} の差 {v}")
        worst = max([worst]+list(d.values()))
        need(all(abs(p-q) <= 2*math.ulp(max(abs(p), abs(q))) for p, q in zip(*yaw)), f'{i} 足の向き')
        need(b['held'] and b['parents'] == {'pivot': 'right', 'mesh': 'pivot', 'sheath': True} and a['detail']['outlines'] == 1 and a['detail']['visible'] == 2 and b['detail']['outlines'] == 1, f'{i} 時計・装備の親・輪郭線')
        m = max(x[k]['d'] for k in PARTS)
        need(m == a['max'] == b['max'], f'{i} 最大の深さ')
        top, over = max(top, m), over+(m > LIMIT)
    need(over == n['summary']['over'] and round(top*100, 1) == n['summary']['maxCm'], '要約の値が点の値と違う')
    return {'name': n['name'], 'match': not bad, 'samples': len(t), 'maxCm': round(top*100, 1), 'over': over, 'worstDifference': worst, 'nodeRun': n['runId'], 'chromiumRun': c['runId'], 'nodeSHA256': sha(raw), 'chromiumSeconds': round(c['seconds'], 1), 'nodeSeconds': round(n['summary']['seconds'], 1), 'problems': bad[:20], 'problemCount': len(bad)}


if __name__ == '__main__':
    args = sys.argv[2:]
    sheath = json.loads(Path(args.pop(0)[9:]).read_text(encoding='utf-8')) if args[0].startswith('--sheath=') else None
    if args[0].startswith('--at='):
        AT[0] = args.pop(0)[5:]
    rows = [match(*p.split('='), sheath) for p in args]
    Path(sys.argv[1]).write_text(json.dumps(rows, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    for r in rows:
        print(r['name'], '一致' if r['match'] else '不一致', r['samples'], '点 最大', r['maxCm'], 'cm 超過', r['over'], '差', r['worstDifference'], r['problems'][:3])
    sys.exit(not all(r['match'] for r in rows))
