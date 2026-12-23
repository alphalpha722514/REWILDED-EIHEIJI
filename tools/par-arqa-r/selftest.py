#!/usr/bin/env python3
"""AR-QA-R：わざと壊した測定の記録を判定の道具に渡し、見逃さないかを確かめる（作業用のメモリーの中だけ。測定の記録は変えない）。
使い方：python3 -B tools/par-arqa-r/selftest.py <node.json.gz> <chromium.json.gz> <出力.json> <node の証拠.json.gz>
「両方」は、Node と Chromium を同じように壊す（比べるだけの道具なら見逃す壊し方）。"""
import copy, json, math, multiprocessing, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import judge as J

P, Q = 'load-to-finish', 'inlet-late'
fr = lambda r, i=0, p=P: r['paths'][p][i]
st = lambda r, i=0, p=P: fr(r, i, p)['stage']


def setv(o, k, v):
    o[k] = v


def dup_outline(r):
    s = st(r)
    s['meshes'].append(copy.deepcopy(s['meshes'][2]))


def deep(r, d, n):
    """正式な値の1部位を、食い違いの無い形で深くする（判定が B になる・ならないの確かめ）。"""
    for o in (st(r)['official'], st(r)['diagCopy'], fr(r)['frame']['mesh']):
        o['upR_torso'] = {'d': d, 'n': n, 'at': [0, 1, 0]}
    fr(r)['frame']['max'] = max(fr(r)['frame']['max'], d)


C, BOTH = 'chromium', 'both'
CASES = [  # 名前, どちらを壊すか, 壊し方, 期待する分類, 見つけるべき項目
    ('NaN（正式な深さ）', BOTH, lambda r: setv(st(r)['official']['weapon_torso'], 'd', math.nan), 'C', 9),
    ('NaN（骨の位置）', BOTH, lambda r: setv(fr(r)['snap']['bones'][3]['p'], 1, math.nan), 'C', None),
    ('無限大（鉈の行列）', BOTH, lambda r: setv(st(r)['gear']['weapon'], 12, math.inf), 'C', None),
    ('必須の値が無い（chestRestY）', BOTH, lambda r: st(r).pop('chestRestY'), 'C', None),
    ('必須の値が空（格子の中身）', BOTH, lambda r: setv(st(r)['grid'], 'dist', None), 'C', None),
    ('必須の値が空（本体の法線）', BOTH, lambda r: setv(st(r)['meshes'][1]['arrays'], 'normal', None), 'C', None),
    ('両方とも部位が欠測', BOTH, lambda r: [o.pop('blade_arms') for o in (st(r)['official'], st(r)['diagCopy'], fr(r)['frame']['mesh'])], 'C', None),
    ('片方だけ部位が欠測', C, lambda r: st(r)['official'].pop('weapon_legs'), 'C', None),
    ('めり込みがあるのに場所が空', BOTH, lambda r: [setv(o['upR_torso'], 'd', .012) for o in (st(r)['official'], st(r)['diagCopy'], fr(r)['frame']['mesh'])], 'C', 9),
    ('めり込みが無いのに点の数がある', BOTH, lambda r: [setv(o['upR_torso'], 'n', 3) for o in (st(r)['official'], st(r)['diagCopy'], fr(r)['frame']['mesh'])], 'C', 9),
    ('配列の長さ（骨が14本）', BOTH, lambda r: fr(r)['snap']['bones'].pop(), 'C', None),
    ('構造（数の所が文字）', BOTH, lambda r: setv(st(r)['hands'], 'hdR', 'x'), 'C', None),
    ('余分な項目', C, lambda r: setv(st(r), 'extra', 1), 'C', None),
    ('経路が欠ける', BOTH, lambda r: r['paths'].pop(Q), 'C', 1),
    ('別の経路の名前（timed-inlet-late）', BOTH, lambda r: setv(r['paths'], 'timed-inlet-late', r['paths'].pop(Q)), 'C', 1),
    ('経路の順番と重複（strict-edge の中身で上書き）', BOTH, lambda r: setv(r['paths'], Q, copy.deepcopy(r['paths']['strict-edge'])), 'C', 1),
    ('点が1つ欠ける', BOTH, lambda r: r['paths'][P].pop(), 'C', 1),
    ('同じ点が2回', BOTH, lambda r: setv(r['paths'][P], -1, copy.deepcopy(r['paths'][P][0])), 'C', 1),
    ('点の順序が逆', BOTH, lambda r: r['paths'][P].reverse(), 'C', 1),
    ('時刻を一定の間隔に直した', BOTH, lambda r: setv(fr(r, -1), 't', fr(r, -1)['t']+1e-6), 'C', 1),
    ('輪郭線が無い', BOTH, lambda r: (st(r)['meshes'].pop(), fr(r)['weapon'].pop()), 'C', None),
    ('輪郭線が2つ', BOTH, dup_outline, 'C', None),
    ('輪郭線が非表示', BOTH, lambda r: setv(st(r)['meshes'][2], 'visible', False), 'C', 4),
    ('輪郭線の形が違う', BOTH, lambda r: setv(st(r)['meshes'][2]['arrays'], 'position', '0'*64), 'C', 4),
    ('輪郭線の縮尺が二重', BOTH, lambda r: setv(st(r)['meshes'][2]['local'], 's', [1.046]*3), 'C', 4),
    ('本体の形が変わった', BOTH, lambda r: setv(st(r)['meshes'][1]['arrays'], 'position', '0'*64), 'C', 4),
    ('輪郭線の設定が無い', 'node', lambda r: setv(r, 'setting', {'nataOutline': False}), 'C', 0),
    ('格子が 6mm', BOTH, lambda r: setv(st(r)['grid'], 'C', .006), 'C', 6),
    ('格子の情報が 6mm の側', BOTH, lambda r: setv(st(r)['officialGrid']['torso'], 'grid', [94, 163, 84]), 'C', 6),
    ('格子の中身が違う', BOTH, lambda r: setv(st(r)['grid'], 'dist', '1'*64), 'C', 6),
    ('分け目が KI-16 の修正前', BOTH, lambda r: setv(st(r), 'chestRestY', -5.784), 'C', 5),
    ('検査の道具の版が違う', BOTH, lambda r: setv(r['sha256'], 'tools/qa/mesh-check.js', '2'*64), 'C', 0),
    ('測定の道具の版が違う', C, lambda r: setv(r['tools'], 'tools/par-arqa-r/parts.js', '3'*64), 'C', 0),
    ('本編の版が違う', C, lambda r: setv(r['sha256'], 'index.html', '4'*64), 'C', 0),
    ('試しの測定', BOTH, lambda r: setv(r, 'trial', True), 'C', 0),
    ('姿勢が保存した値と違う（1e-12）', BOTH, lambda r: setv(fr(r)['snap']['bones'][3]['q'], 0, fr(r)['snap']['bones'][3]['q'][0]+1e-12), 'C', 2),
    ('途中でゲームの時間が進んだ', C, lambda r: setv(fr(r, 5)['after'], 0, 99.), 'C', 0),
    ('検査した頂点の番号が違う', C, lambda r: setv(st(r)['meshes'][2]['points'], 'ids', '5'*64), 'C', 7),
    ('世界の座標のハッシュが違う', C, lambda r: setv(st(r)['meshes'][1]['points']['fields'], 'world', '6'*64), 'C', 7),
    ('足の向きが 0.001 違う（許容の外）', C, lambda r: setv(fr(r)['frame']['feet'][0], 'yaw', fr(r)['frame']['feet'][0]['yaw']+1e-3), 'C', None),
    ('足の向きが 1e-12 違う（最後の桁より大きい）', C, lambda r: setv(fr(r)['frame']['feet'][0], 'yaw', fr(r)['frame']['feet'][0]['yaw']+1e-12), 'C', 11),
    ('腕の検査点の数が 0', BOTH, lambda r: setv(fr(r)['inputs']['arms']['upL'], 'count', 0), 'C', 7),
    ('鞘の検査点の数が 0', BOTH, lambda r: setv(fr(r)['inputs']['sheath'], 'count', 0), 'C', 7),
    ('腕の検査点の番号が途中で変わる', BOTH, lambda r: setv(fr(r, 9)['inputs']['arms']['loL'], 'ids', '7'*64), 'C', 7),
    ('腕の格子の実体が違う', BOTH, lambda r: setv(fr(r)['volumes']['body']['farmL'], 'dist', '8'*64), 'C', 6),
    ('胴の格子の実体が違う', BOTH, lambda r: setv(fr(r)['volumes']['body']['torso'], 'dist', '9'*64), 'C', 6),
    ('骨の世界の行列が違う（1e-9）', BOTH, lambda r: setv(st(r)['bones'][5]['world'], 12, st(r)['bones'][5]['world'][12]+1e-9), 'C', 2),
    ('鉈の世界の行列が違う（1e-9）', BOTH, lambda r: setv(st(r)['gear']['weapon'], 13, st(r)['gear']['weapon'][13]+1e-9), 'C', 3),
    ('手の位置が違う（1e-9）', BOTH, lambda r: setv(st(r)['hands']['hdL'], 0, st(r)['hands']['hdL'][0]+1e-9), 'C', 3),
    ('輪郭線の頂点の番号が違う（両方）', BOTH, lambda r: setv(st(r)['meshes'][2]['points'], 'ids', 'a'*64), 'C', 7),
    ('輪郭線の世界の座標が違う（両方）', BOTH, lambda r: setv(st(r)['meshes'][2]['points']['fields'], 'world', 'b'*64), 'C', 7),
    ('握りの除外の中身が違う（両方）', BOTH, lambda r: setv(st(r)['meshes'][1]['points']['fields'], 'hand', 'c'*64), 'C', 7),
    ('内訳の超えた点の数だけ違う（両方）', BOTH, lambda r: setv(fr(r)['weapon'][1]['blade_arms']['farmL'], 'over', 2), 'C', 8),
    ('足のかかとが 1e-12 違う（向き以外は差 0）', C, lambda r: setv(fr(r)['frame']['feet'][0]['heel'], 0, fr(r)['frame']['feet'][0]['heel'][0]+1e-12), 'C', 11),
    ('握りの除外の数が違う', BOTH, lambda r: setv(st(r)['meshes'][1]['points'], 'inHand', 0), 'C', 7),
    ('片方だけ点の数が違う', C, lambda r: [setv(o['upL_torso'], 'n', o['upL_torso']['n']+1) for o in (st(r)['official'], st(r)['diagCopy'], fr(r)['frame']['mesh'])], 'C', None),
    ('内訳が正式な値と違う', BOTH, lambda r: setv(fr(r)['weapon'][1]['weapon_torso']['torso'], 'n', 7), 'C', 8),
    ('鉈と関係の無い部位が前の記録と違う', BOTH, lambda r: deep(r, .012, 2), 'C', 10),
    ('壊していない', None, lambda r: None, None, None),
]


def run(k):
    name, who, f, want, item = CASES[k]
    n, c = J.gz(sys.argv[1]), J.gz(sys.argv[2])
    for env, r in (('node', n), ('chromium', c)):
        if who in (env, BOTH):
            f(r)
    r = J.judge(n, c, *J.refs())
    items = sorted({p['item'] for p in r['problems']})
    ok = (r['classification'] == want if want else r['classification'] != 'C') and (item is None or item in items)
    return {'name': name, 'broken': who, 'expected': want or 'C 以外', 'got': r['classification'], 'items': items, 'first': r['problems'][0]['what'] if r['problems'] else '', 'ok': ok}


def threshold():
    """1.2cm ちょうど（n が 0 でない）は合格、2.4cm は不合格（B）になるか。前の記録との照合は、比べる相手にも同じ値を入れて切り離す。"""
    out = []
    for d, want in ((.012, 'same'), (.024, 'B')):
        n, c = J.gz(sys.argv[1]), J.gz(sys.argv[2])
        m, pack, before, broken = J.refs()
        base = J.judge(n, c, m, pack, before, broken)['classification']
        for r in (n, c):
            deep(r, d, 5)
        pack['paths'][P]['frames'][0]['node']['mesh']['upR_torso'] = before['paths'][P][0]['mesh']['upR_torso'] = {'d': d, 'n': 5, 'at': [0, 1, 0]}
        got = J.judge(n, c, m, pack, before, broken)['classification']
        out.append({'name': f'深さ {d*100:.1f}cm・5点', 'expected': base if want == 'same' else want, 'got': got, 'ok': got == (base if want == 'same' else want)})
    m, node, ev = J.refs()[0], J.gz(sys.argv[1]), J.gz(sys.argv[4])
    for name, f in (('証拠が正しい', lambda e: None), ('証拠のメッシュが空', lambda e: setv(e[P], 'meshes', [])), ('証拠のメッシュが1つ', lambda e: e[P]['meshes'].pop()), ('証拠の分け目が違う', lambda e: setv(e[P], 'chestRestY', -5.784))):
        x = copy.deepcopy(ev)
        f(x)
        got = all(v['ok'] for v in J.evidence_ok(x, node, m).values())
        out.append({'name': name, 'expected': str(name == '証拠が正しい'), 'got': str(got), 'ok': got == (name == '証拠が正しい')})
    return out


def main():
    with multiprocessing.Pool(4) as pool:
        rows = pool.map(run, range(len(CASES)), chunksize=1)
    rows += threshold()
    for r in rows:
        print('OK ' if r['ok'] else 'NG ', r['name'], '→', r['got'], r.get('items', ''), str(r.get('first', ''))[:90])
    bad = [r for r in rows if not r['ok']]
    Path(sys.argv[3]).write_text(json.dumps({'pass': not bad, 'cases': len(rows), 'rows': rows}, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
    print('合格' if not bad else '不合格', len(rows)-len(bad), '/', len(rows))
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
