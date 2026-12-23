#!/usr/bin/env python3
"""AR-QA-F：Node（修正前・修正後）と Chromium を、検査の全段階について丸めずに比べる。
使い方：python3 -B tools/par-arqa-f/compare.py <node-before.json.gz> <node-after.json.gz> <chromium.json.gz> <出力.json>
期待値は書き込まない。比べる相手は Chromium の実測と、前の記録（docs/par/arqa・arqa-d）。1つでも違えば終了コード1。"""
import base64, gzip, hashlib, json, math, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
B, A, C = (json.loads(gzip.decompress(Path(p).read_bytes())) for p in sys.argv[1:4])
rec = lambda p: json.loads((ROOT/p).read_text(encoding='utf-8'))
arr = lambda s, t: struct.unpack('<%d%s' % (len(b := base64.b64decode(s))//struct.calcsize(t), t), b)
sha = lambda s: hashlib.sha256(base64.b64decode(s)).hexdigest()[:16]
rows = []


def check(item, what, ok, detail=''):
    rows.append({'item': item, 'what': what, 'ok': bool(ok), 'detail': detail})


def flat(x):
    if isinstance(x, dict):
        return [z for k in sorted(x) for z in flat(x[k])]
    if isinstance(x, list):
        return [z for y in x for z in flat(y)]
    return [x]


def gap(x, y):
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if num(x) and num(y):
        return abs(x-y) if math.isfinite(x) and math.isfinite(y) else math.inf  # NaN・無限大は、両方が同じでも不一致にする
    return 0 if x == y and x is not None else math.inf  # 両方とも空の比較を一致に数えない


def diff(a, b):
    """数は差の最大、それ以外は一致。形が違えば無限大。"""
    a, b = flat(a), flat(b)
    if len(a) != len(b):
        return math.inf
    return max([0]+[gap(x, y) for x, y in zip(a, b)])


def d0(item, what, a, b):
    d = diff(a, b)
    check(item, what, d == 0, f'差の最大 {d}')


FIELD = {6: ('頂点の局所座標', 0, 3), 6.5: ('頂点の世界座標', 3, 6), 8: ('握りの除外', 6, 7), 9: ('胸・腰への逆変換', 7, 13), 10: ('分け目（胸・腰）', 13, 14), 11: ('格子の番号', 14, 17), 12: ('深さ', 17, 18)}


def seen(o):
    """正式な検査の結果。場所（at）が空なのは、めり込みが無い（深さ 0・0点）部位だけ。それ以外の空は不一致のまま残す。"""
    return {k: ({**v, 'at': 'なし'} if isinstance(v, dict) and v['at'] is None and v['d'] == 0 and v['n'] == 0 else v) for k, v in o.items()}


def points(m):
    s = arr(m['points']['stages'], 'd')
    n = m['points']['fields']
    return arr(m['points']['ids'], 'I'), [s[i:i+n] for i in range(0, len(s), n)]


def part(m):
    ids, p = points(m)
    out = [q for q in p if not q[6]]
    w = max(q[17] for q in out)
    return {'sampled': len(p), 'inHand': len(p)-len(out), 'afterHand': len(out), 'over': sum(q[17] > .01 for q in out), 'maxCm': round(w*100, 1),
            'maxVertex': next(i for i, q in zip(ids, p) if not q[6] and q[17] == w)}


# 条件（1つでも違えば比べる意味がない）
for k in ('indexSHA256', 'meshCheckSHA256', 'replaySHA256'):
    check(0, k, A[k] == B[k] == C[k], A[k][:16])
for p in sorted(set(A['tools']) & set(C['tools'])):
    check(0, f'同じ道具で測った：{p}', A['tools'][p] == B['tools'][p] == C['tools'][p] == hashlib.sha256((ROOT/p).read_bytes()).hexdigest(), A['tools'][p][:16])
check(0, 'Node の前後の違いは輪郭線の切り替えだけ（道具は同じ）', A['tools'] == B['tools'])
check(0, '測ったのは2ケースだけ', list(A['cases']) == list(B['cases']) == list(C['cases']) == ['D-early', 'D-normal'])
check(0, 'Chromium の読み込みエラーなし', not C['errors'])
official = (ROOT/'tools/qa/mesh-check.js').read_text(encoding='utf-8').splitlines()
diag = (ROOT/'tools/par-arqa-d/mesh-check-diag.js').read_text(encoding='utf-8').splitlines()
check(0, '診断の写しは、見出しと内部を出す1行を除き正式な道具と同じ', [x for x in diag[1:] if 'window.__mcDiag=' not in x] == official and len(diag) == len(official)+2)

table = {}
first = {}
for case in A['cases']:
    n, b, c = (X['cases'][case]['stage'] for X in (A, B, C))
    t = lambda s: f'{case}：{s}'
    d0(1, t('15本の骨（Node と Chromium、局所・世界）'), n['bones'], c['bones'])
    saved = A['cases'][case]['pose']['bones']
    for name, s in (('Node', n), ('Chromium', c)):
        d0(1, t(f'{name} の骨と保存した姿勢'), [[x[k] for k in 'pqs'] for x in s['bones']], [[x[k] for k in 'pqs'] for x in saved])
    check(1, t('骨は15本'), len(n['bones']) == 15)
    clock = rec('docs/par/ar1/summary.json')['entries'][case[2:]]['display']['clock']
    check(1, t('保存した姿勢の時刻（AR-1 の記録。最後に表示した D）'), clock['id'] == 'N2' and round(clock['t'], 4) == {'D-early': .15, 'D-normal': .2}[case], f"{clock['id']} {clock['t']}")
    d0(2, t('主人公・肌の行列'), n['hero'], c['hero'])
    d0(2, t('装備の行列と親（鉈の軸・鉈・武器の台・鞘）'), n['gear'], c['gear'])
    d0(2, t('両手の位置'), n['hands'], c['hands'])
    keep = ('k', 'parent', 'children', 'visible', 'visibleChain', 'isOutline', 'parLook', 'side')
    d0(3, t('メッシュの親子・可視・輪郭線・面'), [{k: m[k] for k in keep} for m in n['meshes']], [{k: m[k] for k in keep} for m in c['meshes']])
    ink = [m for m in n['meshes'] if m['isOutline']]
    check(3, t('輪郭線は1つだけ・見える写しの子・非表示の元には無い'), len(ink) == 1 and n['meshes'][ink[0]['parent']]['parLook'] and n['meshes'][ink[0]['parent']]['visible']
          and not any(m['children'] for m in n['meshes'] if not m['visible']))
    check(3, t('輪郭線の局所の変換は何もしない（縮尺の二重適用なし）'), ink[0]['local'] == {'p': [0, 0, 0], 'q': [0, 0, 0, 1], 's': [1, 1, 1]} and ink[0]['world'] == n['meshes'][ink[0]['parent']]['world'])
    check(4, t('描く範囲は全部'), all(m['drawRange'] == [0, None] for s in (n, c) for m in s['meshes']))
    keep = ('vertices', 'indices', 'step', 'local', 'world')
    d0(4, t('頂点・番号の数、間引き、行列'), [{k: m[k] for k in keep} for m in n['meshes']], [{k: m[k] for k in keep} for m in c['meshes']])
    if n['meshes'][0].get('arrays'):
        for mn, mc in zip(n['meshes'], c['meshes']):
            kind = '輪郭線' if mn['isOutline'] else '本体の写し' if mn['parLook'] else '元（非表示）'
            for k, label in (('position', '全頂点の座標'), ('normal', '全頂点の法線'), ('index', '三角形の番号')):
                x, y = mn['arrays'][k], mc['arrays'][k]
                if mn['isOutline'] and k == 'normal':
                    check(5, '輪郭線は法線を持たない（本編の inkGeo は座標と番号だけを作る）', x is None and y is None)
                    continue
                check(5, f'{kind}の{label}（{mn["vertices"]}頂点、ビットまで）', x == y and x is not None, f'SHA-256 {sha(x)}')
        body = next(m for m in b['meshes'] if m['visible'])
        same = next(m for m in n['meshes'] if m['parLook'])
        check(5, '修正の前後で本体の写しの座標・番号が同じ', all(body['arrays'][k] == same['arrays'][k] for k in ('position', 'index')))
        p, q = (arr(m['arrays']['position'], 'f') for m in (same, ink[0]))
        off = [math.dist(p[i:i+3], q[i:i+3]) for i in range(0, len(p), 3)]
        first['outlineOffsetLocal'] = [min(off), max(off)]
    for mn, mc in zip((m for m in n['meshes'] if m['visible']), (m for m in c['meshes'] if m['visible'])):
        kind = '輪郭線' if mn['isOutline'] else '本体'
        (ia, pa), (ic, pc) = points(mn), points(mc)
        check(7, t(f'{kind}：検査した頂点の番号'), ia == ic, f'{len(ia)}点')
        for item, (label, lo, hi) in FIELD.items():
            d = max(gap(x, y) for u, w in zip(pa, pc) for x, y in zip(u[lo:hi], w[lo:hi]))
            check(int(item), t(f'{kind}：{label}（全{len(ia)}点）'), d == 0, f'差の最大 {d}')
        table[f'{case}/{kind}'] = {'node': part(mn), 'chromium': part(mc)}
        d0(12, t(f'{kind}：部品別の点の数と最大'), part(mn), part(mc))
    mb = next(m for m in b['meshes'] if m['visible'])
    mn = next(m for m in n['meshes'] if m['parLook'])
    check(12, t('本体の全段階が修正の前後で同じ'), mb['points'] == mn['points'])
    table[f'{case}/本体']['nodeBefore'] = part(mb)
    d0(10, t('分け目 chestRestY'), n['chestRestY'], c['chestRestY'])
    d0(11, t('胴の格子（原点・目の数・三角形・中身）'), n['grid'], c['grid'])
    # 正式な道具。鉈だけでなく全部位
    d0(13, t('正式な検査の全部位（深さ・点の数・場所）'), seen(n['official']), seen(c['official']))
    d0(13, t('正式な検査と診断の写しの結果（Node・Chromium）'), [seen(n['official']), seen(c['official'])], [seen(n['diagCopy']), seen(c['diagCopy'])])
    d0(13, t('正式な検査（1.2cm の側）の格子の情報'), n['officialGrid'], c['officialGrid'])
    check(13, t('正式な検査の胴の格子は診断と同じ 1.2cm の格子'), n['officialGrid']['torso']['grid'] == n['grid']['dims'] and n['grid']['C'] == .012)
    parts = {k: v for k, v in n['official'].items() if isinstance(v, dict)}
    weapon = [table[f'{case}/{k}']['node'] for k in ('本体', '輪郭線')]
    check(13, t('正式な値＝部品別の点の合計・最大'), n['official']['weapon_torso']['n'] == sum(w['over'] for w in weapon) and round(n['official']['weapon_torso']['d']*100, 1) == max(w['maxCm'] for w in weapon))
    # 前の記録との照合
    slim = lambda o: {k: {'d': v['d'], 'n': v['n']} for k, v in o.items() if isinstance(v, dict)}
    d0(13, t('今回の Chromium と AR-QA の記録（全部位）'), slim(c['official']), rec('docs/par/arqa/chromium-new.json')['cases'][case]['parts'])
    d0(13, t('修正前の Node と AR-QA の記録（全部位）'), slim(b['official']), rec('docs/par/arqa/node-new.json')['cases'][case]['parts'])
    old = {('輪郭線' if m['isOutline'] else '本体'): m for m in rec('docs/par/arqa-d/chromium.json')['cases'][case]['diag']['meshes'] if m['used']}
    for kind, m in old.items():
        w = table[f'{case}/{kind}']['node']
        check(12, t(f'{kind}：修正後の Node と AR-QA-D の Chromium の記録'), (w['over'], w['maxCm'], w['inHand'], w['maxVertex']) == (m['torsoN'], round(m['torsoMax']*100, 1), m['inHand'], m['maxVertex']))
    changed = {k: [slim(b['official'])[k], v] for k, v in slim(n['official']).items() if slim(b['official'])[k] != v}
    table[f'{case}/正式'] = {'nodeBefore': slim(b['official']), 'node': slim(n['official']), 'chromium': slim(c['official']), 'changedByFix': changed}

bad = [r for r in rows if not r['ok']]
Path(sys.argv[4]).write_text(json.dumps({'pass': not bad, 'checks': len(rows), 'failed': bad, 'outline': first, 'table': table, 'rows': rows}, ensure_ascii=False, indent=1)+'\n', encoding='utf-8')
for i in range(14):
    r = [x for x in rows if x['item'] == i]
    print(f'項目{i}：{sum(x["ok"] for x in r)}/{len(r)}')
for r in bad:
    print('不一致', r)
print('輪郭線のずれ（局所）', first)
for k, v in table.items():
    print(k, json.dumps(v if '正式' not in k else v['changedByFix'], ensure_ascii=False))
print('合格' if not bad else '不合格', len(rows)-len(bad), '/', len(rows))
sys.exit(bool(bad))
