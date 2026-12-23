#!/usr/bin/env python3
"""AR-QA-R：Node と Chromium の 168点の測定を、(1) それぞれ単独で、(2) 互いに、(3) 前の記録と照合し、A・B・C を決める。
使い方：python3 -B tools/par-arqa-r/judge.py <node.json.gz> <chromium.json.gz> <node の証拠.json.gz> <出力.json>
- C：両方の環境の差・欠測・条件の不一致が1つでもある（終了コード2）／B：環境は一致したが 1.2cm を超えた点がある（1）／A：4経路すべて 1.2cm 以下（0）。道具が途中で落ちた時は 3
- AR-1 で境目を直した Chromium の記録と違う値も C にする（同じ本編・同じ姿勢なので、違えば条件のどこかが違う）。その記録は4経路とも 1.2cm 以下なので、今回の4経路で B になるのは、その記録ごと入れ替えた時だけ
- めり込みの合否は正式な mesh-check.js の深さ d だけで決める（d > 0.012 で不合格）。n は「深さ 1.2cm 以上の点の数」で、0 でなくても不合格ではない。
- 数は丸めずに比べる。空（None）・NaN・無限大は、仕様で決まった所のほかは、両方が同じでも不合格にする。"""
import array, base64, gzip, hashlib, json, math, re, sys, traceback
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sha = lambda b: hashlib.sha256(b).hexdigest()
gz = lambda p: json.loads(gzip.decompress(Path(p).read_bytes()))
ITEMS = {0: '条件・道具の版', 1: '経路・点の番号・時刻', 2: '骨の局所の値', 3: '主人公と装備の行列', 4: '鉈と輪郭線の形・親子', 5: 'chestRestY', 6: '1.2cm の格子', 7: '検査した頂点と除外',
         8: '本体・輪郭線の内訳', 9: '正式な検査の全部位', 10: '前の記録との照合', 11: 'Node と Chromium の一致'}

# ---- 形（欠測・空・長さ・型を、相手と比べずに単独で見つける） ----
finite = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
N = lambda v: finite(v)
I = lambda v: finite(v) and v == int(v) and v >= 0
T = lambda v: isinstance(v, bool)
STR = lambda v: isinstance(v, str) and v != ''
H = lambda v: isinstance(v, str) and re.fullmatch('[0-9a-f]{64}', v) is not None
Z = lambda n: [N]*n
TRS = {'p': Z(3), 'q': Z(4), 's': Z(3)}
AT = lambda v: v is None or (isinstance(v, list) and len(v) == 3 and all(map(finite, v)))
VOLUME = {'mn': Z(3), 'dims': [I]*3, 'tris': I, 'dist': H}
SUB = {'d': N, 'n': I, 'over': I}
WEAPON = {'isOutline': T, 'sampled': I, 'bladePoints': I, 'weapon_torso': {'torso': SUB}, 'weapon_head': {'head': SUB}, 'weapon_legs': dict.fromkeys(('thighL', 'thighR', 'shinL', 'shinR'), SUB),
          'blade_arms': dict.fromkeys(('farmL', 'farmR', 'uarmL', 'uarmR'), SUB), 'weapon_sheath': {'sheath': SUB}}
POINTS = {'count': I, 'ids': H, 'fields': dict.fromkeys(('local', 'world', 'hand', 'rest', 'branch', 'cell', 'depth'), H), 'inHand': I, 'afterHand': I, 'atLeast': I, 'over': I, 'max': N, 'maxVertex': N,
          'hits': lambda v: isinstance(v, list) and all(isinstance(x, list) and len(x) == 2 and I(x[0]) and N(x[1]) for x in v)}
VOLS = ('torso', 'head', 'thighL', 'shinL', 'thighR', 'shinR', 'uarmL', 'farmL', 'uarmR', 'farmR')


def mesh_schema(k):
    s = {'k': I, 'parent': lambda v: v == 'weaponMesh' or I(v), 'children': I, 'visible': T, 'visibleChain': T, 'isOutline': T, 'parLook': T, 'side': I, 'vertices': I, 'indices': I,
         'drawRange': lambda v: v == [0, None], 'interleaved': T, 'step': I, 'local': TRS, 'world': Z(16),  # [0, None]＝全部を描く（None は無限大の決まった書き方）
         'arrays': {'position': H, 'normal': (lambda v: v is None) if k == 2 else H, 'index': H}}  # 輪郭線（3つ目）は仕様で法線を持たない
    return s if k == 0 else {**s, 'points': POINTS}  # 1つ目は非表示なので点が無い


def schema(m, ends):
    official = {**{p: {'d': N, 'n': I, 'at': AT} for p in m['parts']}, **{v: N for v in m['values']}}
    grid = {**{v: {'tris': I, 'grid': [I]*3} for v in VOLS}, 'chestRestY': N, 'q_upL': I, 'q_loL': I, 'q_upR': I, 'q_loR': I}
    foot = {'heel': Z(3), 'toe': Z(3), 'sole': Z(3), 'h': N, 'target': Z(3), 'yaw': N}
    parents = {'pivot': STR, 'mesh': STR, 'sheath': T}
    clock = [N, STR, T, STR]
    return {'id': STR, 'i': I, 't': N, 'time': clock, 'after': clock,
            'snap': {'hero': TRS, 'root': TRS, 'bones': [TRS]*15, 'hip': TRS, 'pivot': TRS, 'mesh': TRS, 'rig': TRS, 'parents': parents},
            'frame': {'mesh': official, 'max': N, 'feet': [foot]*2, 'blade': [Z(3)]*2, 'dir': Z(3),
                      'gear': {'parents': parents, 'bladeMount': Z(3), 'sheathMount': Z(3), 'bladeMatrix': Z(16), 'sheathMatrix': Z(16), 'handDistance': N}},
            'stage': {'revision': STR, 'bones': [{'n': STR, **TRS, 'world': Z(16)}]*15, 'hero': dict.fromkeys(('g', 'root', 'skin'), Z(16)),
                      'gear': {**dict.fromkeys(('pivot', 'weapon', 'rig', 'hip', 'sheath'), Z(16)), **dict.fromkeys(('sheathParent', 'hipParent', 'wglb', 'weaponParent', 'pivotParent'), STR), 'weaponVisible': T},
                      'hands': {'hdR': Z(3), 'hdL': Z(3)}, 'chestRestY': N, 'grid': {'C': N, **VOLUME}, 'meshes': [mesh_schema(k) for k in range(3)], 'official': official, 'officialGrid': grid, 'diagCopy': official},
            'weapon': [WEAPON]*2,
            'inputs': {'arms': dict.fromkeys(('upL', 'loL', 'upR', 'loR'), {'count': I, 'ids': H, 'points': H}), 'sheath': {'count': I, 'points': H}},
            'volumes': {'body': dict.fromkeys(VOLS, VOLUME), 'sheath': VOLUME, 'skin': {'vertices': I, 'drawRange': [I]*2, **dict.fromkeys(('position', 'skinIndex', 'skinWeight', 'index'), H)}} if ends else (lambda v: v == 'なし')}


def shape(s, v, at, bad):
    if callable(s):
        if not s(v):
            bad(f'{at} の値が不正：{str(v)[:60]}')
    elif isinstance(s, dict):
        if not isinstance(v, dict) or set(s) != set(v):
            return bad(f'{at} の項目が違う：{sorted(set(s) ^ set(v)) if isinstance(v, dict) else type(v).__name__}')
        for k in s:
            shape(s[k], v[k], f'{at}.{k}', bad)
    else:
        if not isinstance(v, list) or len(s) != len(v):
            return bad(f'{at} の長さが違う：{len(v) if isinstance(v, list) else type(v).__name__}')
        for i, (a, b) in enumerate(zip(s, v)):
            shape(a, b, f'{at}[{i}]', bad)


def gap(a, b):
    """数は差の最大、ほかは一致で 0。形の違い・空・NaN・無限大は、両方が同じでも無限大。"""
    if isinstance(a, dict) and isinstance(b, dict):
        return max([0]+[gap(a[k], b[k]) for k in a]) if set(a) == set(b) else math.inf
    if isinstance(a, list) and isinstance(b, list):
        return max([0]+[gap(x, y) for x, y in zip(a, b)]) if len(a) == len(b) else math.inf
    if finite(a) and finite(b):
        return abs(a-b)
    return 0 if type(a) is type(b) and isinstance(a, (str, bool)) and a == b else math.inf


def spec_none(f):
    """仕様で空と決まった所だけを名前に替える（形の検査を通った後に使う）。"""
    f = {**f, 'frame': {k: v for k, v in f['frame'].items()}, 'stage': dict(f['stage'])}
    seen = lambda o: {k: ({**v, 'at': '貫通なし'} if isinstance(v, dict) and v['at'] is None and v['d'] == 0 and v['n'] == 0 else v) for k, v in o.items()}
    f['frame']['mesh'] = seen(f['frame']['mesh'])
    f['frame']['feet'] = [dict(t) for t in f['frame']['feet']]
    f['stage'].update({k: seen(f['stage'][k]) for k in ('official', 'diagCopy')})
    f['stage']['meshes'] = [{**{k: v for k, v in m.items() if k != 'interleaved'}, 'drawRange': '全部', 'arrays': {**m['arrays'], 'normal': m['arrays']['normal'] or '法線なし'}} for m in f['stage']['meshes']]
    return {k: v for k, v in f.items() if k not in ('time', 'after')}


def total(weapon, part, pick=None):
    """部品別の内訳から正式な値を組み立てる：深さは最大、点の数は「格子ごとの合計」の最大（mesh-check の worst・worstAny と同じ）。"""
    w = [x for x in weapon if pick is None or x['isOutline'] == pick]
    vols = w[0][part].keys()
    return {'d': max(x[part][v]['d'] for x in w for v in vols), 'n': max(sum(x[part][v]['n'] for x in w) for v in vols)}


# ---- 途中の値の作り直し（独立確認の指摘で足した。両方の環境が同じように壊れていても見つける） ----
PARENT = dict(chest='body', head='chest', armL='chest', foreL='armL', handL='foreL', armR='chest', foreR='armR', handR='foreR', legL='body', shinL='legL', footL='shinL', legR='body', shinR='legR', footR='shinR')
BONES = ['body', 'chest', 'head', 'armL', 'foreL', 'handL', 'armR', 'foreR', 'handR', 'legL', 'shinL', 'footL', 'legR', 'shinR', 'footR']
mat = lambda a: np.array(a, float).reshape(4, 4).T


def compose(t):
    (x, y, z, w), m = t['q'], np.eye(4)
    m[:3, :3] = np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)], [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])*np.array(t['s'])
    m[:3, 3] = t['p']
    return m


def rebuilt(pose):
    """保存した局所の値だけから、骨・主人公・装備・手の世界の値を作る。"""
    w = {'g': compose(pose['hero'])}
    w['root'] = w['skin'] = w['g']@compose(pose['root'])
    for b, t in zip(BONES, pose['bones']):
        w[b] = w[PARENT[b]]@compose(t) if b in PARENT else w['root']@compose(t)
    w['pivot'] = w['handL']@compose(pose['pivot'])
    w['weapon'], w['rig'], w['hip'] = w['pivot']@compose(pose['mesh']), compose(pose['rig']), w['body']@compose(pose['hip'])
    w['sheath'] = w['hip']  # 鞘の入れ物は腰の台と同じ位置（局所の変換なし）
    return w


def shapes():
    """検査する頂点（3つおき）の番号と局所の座標。AR-QA-F の Chromium の記録の形から作る。"""
    out = []
    for m in gz(ROOT/'docs/par/arqa-f/chromium.json.gz')['cases']['D-early']['stage']['meshes'][1:]:
        p = np.frombuffer(base64.b64decode(m['arrays']['position']), '<f4').reshape(-1, 3)[::m['step']].astype(float)
        out.append({'p': p, 'ids': sha(np.arange(0, m['vertices'], m['step'], dtype='<u4').tobytes()), 'local': sha(p.T.tobytes()), 'step': m['step']})
    return out


def world_points(p, e):
    x, y, z = p.T
    w = 1/(e[3]*x+e[7]*y+e[11]*z+e[15])  # three.js の applyMatrix4 と同じ順の計算（ビットまで同じになる）
    return np.array([(e[i]*x+e[4+i]*y+e[8+i]*z+e[12+i])*w for i in range(3)])


def middle(at, f, pose, m, geo, sheath_count, fixed, e):
    st, w = f['stage'], rebuilt(pose)
    far = lambda a, b: float(np.abs(mat(a)-b).max()) if len(a) == 16 else float(np.abs(np.array(a)-b).max())
    if [b['n'] for b in st['bones']] != BONES or max(far(b['world'], w[b['n']]) for b in st['bones']) > 1e-12:
        e(2, f'{at} 骨の世界の行列が、保存した姿勢から作り直した値と違う')
    if max([far(st['hero'][k], w[k]) for k in ('g', 'root', 'skin')]+[far(st['gear'][k], w[k]) for k in ('pivot', 'weapon', 'rig', 'hip', 'sheath')]+[far(st['hands']['hdL'], w['handL'][:3, 3]), far(st['hands']['hdR'], w['handR'][:3, 3])]) > 1e-12:
        e(3, f'{at} 主人公・装備・手の世界の値が、保存した姿勢から作り直した値と違う')
    for a, g in zip(st['meshes'][1:], geo):
        if far(a['world'], w['weapon']@compose(st['meshes'][1]['local'])) > 1e-12:
            e(4, f'{at} 鉈のメッシュの世界の行列が、作り直した値と違う')
        q, x = a['points'], world_points(g['p'], a['world'])
        near = np.zeros(x.shape[1], bool)
        for h in (st['hands']['hdR'], st['hands']['hdL']):
            near |= (x[0]-h[0])**2+(x[1]-h[1])**2+(x[2]-h[2])**2 < .08*.08
        if q['ids'] != g['ids'] or q['fields']['local'] != g['local'] or q['fields']['world'] != sha(x.tobytes()) or q['fields']['hand'] != sha(near.astype('<f8').tobytes()) or q['inHand'] != int(near.sum()):
            e(7, f'{at} 頂点の番号・座標・握りの除外が、形と行列から作り直した値と違う')
    grid, i = st['officialGrid'], f['inputs']
    if any(i['arms'][k]['count'] != grid['q_'+k] for k in i['arms']) or i['sheath']['count'] != sheath_count:
        e(7, f'{at} 腕・鞘の検査点の数が違う')
    same = {'ids': {k: v['ids'] for k, v in i['arms'].items()}}
    if f['volumes'] != 'なし':
        v = f['volumes']
        same['volumes'] = v
        if v['body']['torso'] != {k: m['grid'][k] for k in ('mn', 'dims', 'tris', 'dist')} or any(v['body'][k]['dims'] != grid[k]['grid'] or v['body'][k]['tris'] != grid[k]['tris'] for k in VOLS):
            e(6, f'{at} 各部位の格子の実体が、正式な検査の格子の情報と違う')
    for k, v in same.items():
        if fixed.setdefault(k, v) != v:
            e(6 if k == 'volumes' else 7, f'{at} {k} が途中で変わった')
    for x in f['weapon']:
        if any((s['d'] > m['limitM']) != (s['over'] > 0) or s['over'] > s['n'] or (s['d'] == 0) != (s['n'] == 0) for k in PARTS for s in x[k].values()):
            e(8, f'{at} 内訳の深さ・点の数・超えた点の数が食い違う')


PARTS = ('weapon_torso', 'weapon_head', 'weapon_legs', 'blade_arms', 'weapon_sheath')


def single(env, r, m, pack, bad):
    """片方の測定だけを見て、条件・欠測・形・仕様を確かめる。"""
    e = lambda item, s: bad(item, f'{env}：{s}')
    if r.get('environment') != env or r.get('trial') is not False:
        e(0, '環境の名前が違う、または試し用の測定')
    if r.get('errors') != []:
        e(0, f"読み込みのエラー：{r.get('errors')}")
    if r.get('sha256') != m['sha256']:
        e(0, '本編・保存データ・検査の道具・three.js の版がマニフェストと違う')
    want = {'docs/par/arqa-r/manifest.json', 'tools/par-arqa-r/diag-line.txt', 'tools/par-arqa-r/parts.js'} | ({'tools/par-arqa-r/run-node.cjs'} if env == 'node' else {'tools/par-arqa-r/run-chromium.py', 'tools/par-n3/capture.js', 'tools/par101/gamepage.py'})
    tools = r.get('tools') or {}
    if set(tools) != want or any(tools[p] != sha((ROOT/p).read_bytes()) for p in tools if p in want):
        e(0, '測定の道具の版が今のファイルと違う')
    if env == 'node' and r.get('setting') != {'nataOutline': True}:
        e(0, '輪郭線の設定が指定されていない')
    if env == 'chromium' and 'Chrome/' not in str(r.get('userAgent')):
        e(0, 'Chromium の記録ではない')
    s = r.get('setup') or {}
    if r.get('three') != '128' or s.get('revision') != '128' or s.get('yaw') != 25 or s.get('weapon') != 'nata2' or s.get('sheath') != 'sheath' or any((s.get('guard') or {}).get(k) != v for k, v in m['baseline'].items()):
        e(0, 'three.js・カメラ・D の設定・鉈・鞘の条件が違う')
    paths = r.get('paths') or {}
    if list(paths) != list(m['paths']):
        e(1, f'経路が違う：{list(paths)}')
    clock, geo, fixed, sheath = None, shapes(), {}, math.ceil(pack['calibration'][0]['signature']['gear'][1]/(pack['calibration'][0]['signature']['gear'][1]//1200))
    for name, p in m['paths'].items():
        rows, saved = paths.get(name) or [], pack['paths'][name]['frames']
        if len(rows) != p['samples'] or len(saved) != p['samples']:
            e(1, f"{name} の点の数が違う：{len(rows)}")
            continue
        t = [f.get('t') for f in rows]
        if t != p['times'] or t != [f['t'] for f in saved] or not all(map(finite, t)) or any(b <= a for a, b in zip(t, t[1:])) or t[0] != p['start'] or t[-1] != p['end']:
            e(1, f'{name} の時刻に欠け・重複・逆転・違いがある')
        if [f.get('id') for f in rows] != [f'{name}-{i:03}' for i in range(len(rows))] or [f.get('i') for f in rows] != list(range(len(rows))):
            e(1, f'{name} の点の番号に欠け・重複・逆転がある')
        for i, (f, old) in enumerate(zip(rows, saved)):
            at, found = f'{name}-{i:03}', []
            f = {**f, 'frame': {k: v for k, v in f['frame'].items() if not (k == 'fine' and v is None)}} if isinstance(f.get('frame'), dict) else f  # 6mm の補助の検査は頼んでいないので空
            shape(schema(m, i in (0, len(rows)-1)), f, at, lambda x: found.append(x))
            if found:
                for x in found[:3]:
                    e(9 if 'official' in x or 'mesh.' in x else 1, x)
                continue
            q, pose, st = (lambda item, what, a, b: gap(a, b) == 0 or e(item, f'{at} {what}が違う（差 {gap(a, b)}）')), old['pose'], f['stage']
            clock = clock or f['time']
            if f['time'] != clock or f['after'] != clock or f['time'][2] is not True:
                e(0, f'{at} 測定の間にゲームの時間が進んだ')
            q(2, '保存した骨の局所の値', f['snap']['bones'], pose['bones'])
            q(2, '骨の局所の値（2つの読み出し）', [{k: b[k] for k in 'pqs'} for b in st['bones']], pose['bones'])
            q(3, '保存した主人公と装備の値', {k: v for k, v in f['snap'].items() if k != 'bones'}, {k: v for k, v in pose.items() if k != 'bones'})
            g = st['gear']
            if (g['sheathParent'], g['hipParent'], g['wglb'], g['weaponParent'], g['pivotParent'], g['weaponVisible']) != ('hip', 'body', 'nata2', 'pivot', 'right', True):
                e(3, f'{at} 装備の親・種類が違う')
            ms, x = st['meshes'], m['mesh']
            if [(a['parent'], a['children'], a['visible'], a['visibleChain'], a['isOutline'], a['parLook'], a['side']) for a in ms] != [('weaponMesh', 0, False, False, False, False, 0), ('weaponMesh', 1, True, True, False, True, 0), (1, 0, True, True, True, False, 1)]:
                e(4, f'{at} メッシュの親子・可視・輪郭線の数が違う')
            for a, b in zip(ms, (x['source'], x['body'], x['outline'])):
                if {k: v for k, v in a['arrays'].items() if v} != b['sha256'] or any(a[k] != b[k] for k in ('vertices', 'indices', 'step')) or gap(a['local'], b['local']) != 0:
                    e(4, f"{at} メッシュ {a['k']} の形・数・局所の変換が違う")
            q(4, '輪郭線と本体の行列', ms[1]['world'], ms[2]['world'])
            q(5, 'chestRestY', st['chestRestY'], m['chestRestY'])
            q(6, '胴の格子', st['grid'], m['grid'])
            q(6, '正式な検査の格子の情報', st['officialGrid'], m['officialGrid'])
            if st['grid']['C'] != m['limitM'] or st['officialGrid']['torso']['grid'] != st['grid']['dims']:
                e(6, f'{at} 正式な格子が 1.2cm ではない')
            for a, w in zip(ms[1:], f['weapon']):
                p2 = a['points']
                if a['isOutline'] != w['isOutline'] or p2['count'] != math.ceil(a['vertices']/a['step']) or p2['count'] != w['sampled'] or p2['inHand']+p2['afterHand'] != p2['count'] or not 0 < w['bladePoints'] < w['sampled']:
                    e(7, f'{at} 検査した頂点の数・除外の数が合わない')
                h = [d for _, d in p2['hits']]
                if len(h) != p2['atLeast'] or max(h+[0]) != p2['max'] or sum(d > m['limitM']+1e-9 for d in h) != p2['over'] or w['weapon_torso']['torso'] != {'d': round(p2['max'], 3), 'n': p2['atLeast'], 'over': p2['over']}:
                    e(8, f'{at} 点ごとの記録と内訳が合わない')
            middle(at, f, pose, m, geo, sheath, fixed, e)
            seen = spec_none(f)
            for k in m['parts']:
                v = st['official'][k]
                if not (v['d'] == 0) == (v['n'] == 0) == (v['at'] is None) or v['d'] < 0 or abs(v['d']/m['limitM']-round(v['d']/m['limitM'])) > 1e-6:
                    e(9, f'{at} {k} の深さ・点の数・場所が食い違う：{v}')
            q(9, '正式な検査と frame の値', seen['stage']['official'], seen['frame']['mesh'])
            q(9, '正式な検査と診断の写し', seen['stage']['official'], seen['stage']['diagCopy'])
            if f['frame']['max'] != max(st['official'][k]['d'] for k in m['parts']):
                e(9, f'{at} 最大の深さが合わない')
            for k in PARTS:
                if total(f['weapon'], k) != {'d': st['official'][k]['d'], 'n': st['official'][k]['n']}:
                    e(8, f'{at} {k}：内訳の合計が正式な値と違う')


def judge(node, chrom, m, pack, before, broken):
    problems, count, diffs = [], {k: 0 for k in ITEMS}, {}

    def bad(item, s):
        count[item] += 1
        if sum(p['item'] == item for p in problems) < 5:
            problems.append({'item': item, 'what': s})
    for env, r in (('node', node), ('chromium', chrom)):
        try:
            single(env, r, m, pack, bad)
        except Exception as ex:  # 形が壊れて最後まで見られない時も、合格にはしない
            bad(1, f'{env}：照合の途中で止まった（{type(ex).__name__}: {ex}）')
    report = {'classification': 'C', 'checks': {}, 'problems': problems, 'paths': {}}
    if not problems:
        shared = [p for p in node['tools'] if p in chrom['tools']]
        if len(shared) != 3 or any(node['tools'][p] != chrom['tools'][p] for p in shared):
            bad(0, '両方で使う道具の版が違う')
        ref = {'blade': 0, 'footYaw': 0, 'footYawCount': 0, 'ar1': 0}
        for name, p in m['paths'].items():
            rows = list(zip(node['paths'][name], chrom['paths'][name], pack['paths'][name]['frames'], before['paths'][name], broken['paths'][name]))
            if len(rows) != p['samples']:
                bad(10, f'{name}：前の記録の点の数が違う')
            changed, hits, over = [], [], []
            for a, c, old, fix, brk in rows:
                at, x, y = a['id'], spec_none(a), spec_none(c)
                for f in (x, y):
                    f['frame'].pop('fine', None)
                # 刃先の参考の座標は検査に入らない。実地点で求めた端点の丸めが残るので、AR-1 の許容 5e-7m で見て差を報告する
                blade = max(gap(x['frame'].pop('blade'), y['frame'].pop('blade')), gap(x['frame'].pop('dir'), y['frame'].pop('dir')))
                ref['blade'] = max(ref['blade'], blade)
                if not blade <= 5e-7:
                    bad(11, f'{at} 刃先の参考の座標（差 {blade}）')
                # 足の向き（yaw）も検査に入らない参考の値。同じ入力でも atan2 の最後の桁が Node と Chromium で違う（2026-12-23、最初の判定の後に確かめて足した。
                # 336件中82件・最大 2.8e-17）。向きだけを分け、かかと・つま先・靴底・目標の位置は今までどおり差 0 を求める
                yaw = [[t.pop('yaw') for t in f['frame']['feet']] for f in (x, y)]
                turn = gap(*yaw)
                ref['footYaw'], ref['footYawCount'] = max(ref['footYaw'], turn), ref['footYawCount']+sum(a != b for a, b in zip(*yaw))
                if any(abs(a-b) > 2*math.ulp(max(abs(a), abs(b))) for a, b in zip(*yaw)):  # 最後の桁の2つ分まで（独立確認の指摘で 5e-7 から狭めた）
                    bad(11, f'{at} 足の向き（差 {turn}）')
                for k in x:
                    d = gap(x[k], y[k])
                    diffs[k] = max(diffs.get(k, 0), d)
                    if d != 0:
                        bad(11, f'{at} {k}（差 {d}）')
                o = old['node']
                d = max(gap(a['frame'][k], o[k]) for k in ('feet', 'gear', 'blade', 'dir'))
                ref['ar1'] = max(ref['ar1'], d)
                if not d <= 5e-7:
                    bad(10, f'{at} AR-1 の足・装備・刃の記録（差 {d}）')
                if old['t'] != fix['t'] or old['t'] != brk['t']:
                    bad(10, f'{at} 前の Chromium の記録と時刻が違う')
                dn = lambda v: {'d': v['d'], 'n': v['n']}
                for k in PARTS:
                    if total(a['weapon'], k, False) != dn(o['mesh'][k]):
                        bad(10, f'{at} {k}：本体だけの値が AR-1 の Node の記録と違う')
                new = a['stage']['official']
                for k in m['parts']+m['values']:
                    if k not in PARTS and new[k] != o['mesh'][k]:
                        bad(10, f'{at} {k}：鉈と関係の無い部位が AR-1 の Node の記録と違う')
                    if c['stage']['official'][k] != fix['mesh'][k]:
                        bad(10, f'{at} {k}：AR-1 の Chromium（境目を直した時）の記録と違う')
                for k in m['parts']:
                    if dn(new[k]) != dn(o['mesh'][k]):
                        changed.append({'id': at, 't': a['t'], 'part': k, 'old': dn(o['mesh'][k]), 'new': dn(new[k]), 'body': total(a['weapon'], k, False) if k in PARTS else None, 'outline': total(a['weapon'], k, True) if k in PARTS else None})
                    if new[k]['d'] > 0:
                        hits.append({'id': at, 't': a['t'], 'part': k, 'd': new[k]['d'], 'n': new[k]['n'], 'old': dn(o['mesh'][k]), 'at': new[k]['at'], **({'body': total(a['weapon'], k, False), 'outline': total(a['weapon'], k, True)} if k in PARTS else {})})
                for env, f in (('node', a), ('chromium', c)):
                    for k in m['parts']:
                        if f['stage']['official'][k]['d'] > m['limitM']:
                            over.append({'env': env, 'id': at, 't': a['t'], 'part': k, 'd': f['stage']['official'][k]['d']})
            top = lambda get: {'maxCm': round(max(get(r) for r in rows)*100, 1), 'over': sum(get(r) > m['limitM'] for r in rows)}
            of = lambda i: (lambda r: max(r[i]['stage']['official'][k]['d'] for k in m['parts']))
            tip = shapes()[1]['p']
            chest = [(np.linalg.inv(mat(r[0]['stage']['bones'][1]['world']))@mat(r[0]['stage']['meshes'][2]['world'])@np.c_[tip, np.ones(len(tip))].T)[:3] for r in rows]
            step = [float(np.sqrt(((b-a)**2).sum(0)).max()*1000) for a, b in zip(chest, chest[1:])]  # 胸から見て、鉈の表面が次の点までに動く距離の最大
            report['paths'][name] = {'stepMm': {'median': round(float(np.median(step)), 1), 'max': round(max(step), 1), 'from': rows[step.index(max(step))][0]['id'], 'over12mm': sum(s > 12 for s in step), 'steps': len(step)}, 'label': p['label'], 'samples': len(rows), 'brokenChromium': top(lambda r: r[4]['max']), 'oldNode': top(lambda r: r[2]['node']['max']), 'oldChromium': top(lambda r: r[3]['max']),
                                     'node': top(of(0)), 'chromium': top(of(1)), 'pass': not over, 'over': over, 'changedFromOldNode': changed, 'touching': hits,
                                     'keptOldEvaluation': {'failures': p['oldFailures'], 'overspeed': p['oldOverspeed'], 'timing': p['oldTiming'], 'strict': p['oldStrict']}}
        report['maxDifference'] = {**diffs, **ref}
        if not problems:
            report['classification'] = 'A' if all(p['pass'] for p in report['paths'].values()) else 'B'
    report['checks'] = {f'{k} {v}': ('合格' if not count[k] else f'不合格 {count[k]}件') for k, v in ITEMS.items()}
    return report


def evidence_ok(ev, node, m):
    """証拠に残した生の値から、ハッシュ・点の数・深さを計算し直す（深さは格子の中身と番号から引き直す）。"""
    out = {}
    for name, e in ev.items():
        f = next(x for x in node['paths'][name] if x['id'] == e['id'])
        dist, dims = base64.b64decode(e['grid']['dist']), e['grid']['dims']
        ok = sha(dist) == m['grid']['dist'] and gap(e['chestRestY'], m['chestRestY']) == 0 and [a['isOutline'] for a in e['meshes']] == [False, True]
        for a, b in zip(e['meshes'], [x for x in f['stage']['meshes'] if x['visible']]):
            v, w = array.array('d', base64.b64decode(a['points']['stages'])), a['points']['fields']
            col = lambda j: v[j::w]
            ok &= len(v) == b['points']['count']*w and sha(base64.b64decode(a['points']['ids'])) == b['points']['ids']
            for k, (lo, hi) in {'local': (0, 3), 'world': (3, 6), 'hand': (6, 7), 'rest': (7, 13), 'branch': (13, 14), 'cell': (14, 17), 'depth': (17, 18)}.items():
                ok &= sha(b''.join(col(j).tobytes() for j in range(lo, hi))) == b['points']['fields'][k]
            n = top = 0
            for i in range(0, len(v), w):
                q = v[i:i+w]
                up, low = q[8] >= m['chestRestY'], q[11] < m['chestRestY']

                def look(r):
                    c = [round_js((r[j]-e['grid']['mn'][j])/.012) for j in range(3)]
                    return dist[(c[0]*dims[1]+c[1])*dims[2]+c[2]]*.012 if all(0 <= c[j] < dims[j] for j in range(3)) else 0
                d = max(look(q[7:10]) if up else 0, look(q[10:13]) if low else 0)
                near = any(math.dist(q[3:6], h) < .08 for h in e['hands'].values())
                ok &= d == q[17] and near == bool(q[6])
                if not near:
                    n, top = n+(d > .01), max(top, d)
            ok &= n == b['points']['atLeast'] and round(top, 6) == b['points']['max']
        out[name] = {'id': e['id'], 'ok': bool(ok)}
    return out


round_js = lambda x: math.floor(x+.5)


def refs():
    m = json.loads((ROOT/'docs/par/arqa-r/manifest.json').read_text(encoding='utf-8'))
    js = lambda p: json.loads((ROOT/p).read_text(encoding='utf-8'))
    return m, gz(ROOT/m['source']), js('docs/par/ar1/chromium-fixsplit/metrics.json'), js('docs/par/ar1/chromium/metrics.json')


def main():
    node, chrom, ev = map(gz, sys.argv[1:4])
    m, pack, before, broken = refs()
    r = judge(node, chrom, m, pack, before, broken)
    r['judgeSHA256'] = {p: sha((ROOT/p).read_bytes()) for p in ('tools/par-arqa-r/judge.py', 'tools/par-arqa-r/selftest.py')}
    r['knownDifferences'] = {'setup.base（主人公の元の地点。測定は両方とも原点で行うので使わない）': [node['setup']['base'], chrom['setup']['base']], 'interleaved（配列の持ち方。値は同じ）': [[x['interleaved'] for x in q['paths']['strict-edge'][0]['stage']['meshes']] for q in (node, chrom)]}
    r['evidence'] = evidence_ok(ev, node, m) if set(ev) == set(m['paths']) else {}
    if len(r['evidence']) != 4 or not all(x['ok'] for x in r['evidence'].values()):
        r['classification'] = 'C'
        r['problems'].append({'item': 7, 'what': '証拠の生の値から計算し直した結果が合わない'})
    Path(sys.argv[4]).write_text(json.dumps(r, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    for k, v in r['checks'].items():
        print(k, v)
    for p in r['problems']:
        print('問題', p)
    print('差の最大', r.get('maxDifference'))
    print('証拠の計算し直し', r['evidence'])
    for k, p in r['paths'].items():
        print(k, p['samples'], '点', {x: p[x] for x in ('brokenChromium', 'oldNode', 'oldChromium', 'node', 'chromium', 'pass')}, '変化', len(p['changedFromOldNode']), '件')
    print('分類', r['classification'])
    return {'A': 0, 'B': 1, 'C': 2}[r['classification']]


if __name__ == '__main__':
    try:
        code = main()
    except Exception:
        traceback.print_exc()
        code = 3
    sys.exit(code)
