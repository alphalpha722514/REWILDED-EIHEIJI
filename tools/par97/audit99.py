#!/usr/bin/env python3
"""E・E+ の動作曲線の監査（2026-12-12、QA 専用）。studio97.py の series.json（ゲームの中の ref-stand）を読む。
使い方：python3 tools/par97/audit99.py <フォルダ> [ラベル]
出すもの（JSON 1行）：
- 部位ごとの動き出し・速さの山・止まり（入力からの経過 秒）と速さの山の値：骨盤の位置・骨盤の向き・胸の向き・頭の向き・体の右肩・右手首・刃先（世界）・刃先（画面）
- 入力の1コマ目・2コマ目の手首と刃先の動き（m）＝押した直後の反応
- 体の右足の離地と着地（足裏が地面から 2cm を超えた／戻ったコマ）
- 刃先の速さの並び（m／コマ、ヒットストップのコマは除く）、斬撃（速さが山の 50% 以上）の長さ、決めの保ち（斬撃の後、山の 15% 未満が続く長さ）、復帰の刃先の平均の速さ
- 流線（SLASH）が見えていたコマ（記録した時だけ）と、いちばん新しい点と今の刃先の距離の最大
基本の姿勢（キー）ではなく、描画した後の最終の姿勢（骨の世界座標）で測る。
"""
import json, math, sys
from pathlib import Path
s = json.loads((Path(sys.argv[1]) / 'series.json').read_text()); lab = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1]
T = [m['tau'] for m in s]; stop = [m.get('hitstop', 0) > 0 for m in s]

def prof(get, vec=False):
    v = [0.0]
    for i in range(1, len(s)):
        a, b = get(s[i - 1]), get(s[i])
        if a is None or b is None: v.append(0.0); continue
        v.append(math.dist(a, b) if vec else abs(b - a))
    return v

def onset(v):
    pk = max(v); ip = v.index(pk)
    on = next((T[i] for i in range(len(v)) if v[i] > .3 * pk), None)
    off = next((T[i] for i in range(ip, len(v)) if v[i] < .1 * pk), None)
    return {'on': on, 'peak': T[ip], 'off': off, 'peakPerFrame': round(pk, 4)}

parts = {
    '骨盤の位置': prof(lambda m: m['pelvis'], True), '骨盤の向き': prof(lambda m: m['yawBody']), '胸の向き': prof(lambda m: m['yawChest']),
    '頭の向き': prof(lambda m: m['yawHead']), '体の右肩': prof(lambda m: m['shL'], True), '右手首': prof(lambda m: m['handL'], True),
    '刃先': prof(lambda m: m.get('bladeTip'), True), '刃先（画面）': prof(lambda m: m.get('tipScreen'), True)}
out = {'label': lab, 'parts': {k: onset(v) for k, v in parts.items()}}
out['firstFrames'] = {'wrist': [round(parts['右手首'][i], 4) for i in (1, 2, 3)], 'tip': [round(parts['刃先'][i], 4) for i in (1, 2, 3)]}
lift = [min(m['heelL'][3], m['toeL'][3]) for m in s]  # 体の右足（コードの L）
up = next((i for i in range(len(s)) if lift[i] > .02), None)
down = next((i for i in range(up or 0, len(s)) if up is not None and i > up and lift[i] <= .02), None)
out['rightFoot'] = {'liftOff': T[up] if up is not None else None, 'landing': T[down] if down is not None else None, 'maxLift': round(max(lift), 3)}
tip = [parts['刃先'][i] if not stop[i] else None for i in range(len(s))]
vals = [x for x in tip if x is not None]; pk = max(vals); ip = tip.index(pk)
fast = [i for i, x in enumerate(tip) if x is not None and x >= .5 * pk]
hold = 0; i = max(fast) + 1 if fast else ip
while i < len(s) and (tip[i] is None or tip[i] < .15 * pk): hold += 1; i += 1
rec = [x for x in tip[i:] if x is not None and x > .005]
out['tip'] = {'perFrame': [None if x is None else round(x, 3) for x in tip], 'peakAt': T[ip], 'peak': round(pk, 3),
              'slashFrames': len(fast), 'slashFrom': T[min(fast)] if fast else None, 'slashTo': T[max(fast)] if fast else None,
              'holdFrames': hold, 'holdFrom': T[max(fast) + 1] if fast else None, 'recoveryMeanPerFrame': round(sum(rec) / len(rec), 4) if rec else None}
fx = [(m['tau'], (m.get('slash') or {}).get('vis')) for m in s]
vis = [t for t, v in fx if v]
far = [round(math.dist(m['bladeTip'], m['slash']['newest']), 3) for m in s if (m.get('slash') or {}).get('vis') and m['slash'].get('newest') and m.get('bladeTip')]
out['slash'] = {'visibleFrom': vis[0] if vis else None, 'visibleTo': vis[-1] if vis else None, 'visibleFrames': len(vis), 'newestToTipMax': max(far) if far else None}
mx = {}
for m in s:
    for k, v in (m.get('mesh') or {}).items():
        if isinstance(v, dict) and v.get('d', 0) > mx.get(k, (0, 0))[0]: mx[k] = (v['d'], m['tau'])
out['mesh'] = mx
print(json.dumps(out, ensure_ascii=False))
