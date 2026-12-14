#!/usr/bin/env python3
"""tools/qa/n1-check.py の N1C_RICH=1 の記録を集計する（2026-12-14、PA-R Phase 1-A。QA 専用）。
使い方：python3 tools/par101/probe-summary.py <n1-check の JSON> [比べる JSON …]   → 場面ごとに1行の JSON
数（どれも画面のない Chromium の記録から。見た目の良し悪しは決めない）：
- 入った時：押した時に地面に着いている足（R＝体の右＝コードの feet[0]／L）・PA-R の歩きの足（step の i と進み u）・走りの重みと位相
- 動き始め：押してから、鉈の手首（体の右）が押した時の位置から 2cm 以上動くまでの時間（主人公に対する位置。目安）
- 部位の速さの山：骨盤・胸・肩・肘・手首・刃先（主人公に対する速さ。主人公の移動を除く）の山の時刻と大きさ、山の順番（体の中心から先へ順に来るか）
- 肘の角度：3次元と、通常カメラの画面に映した角度の最小・最大（R＝鉈の腕・L＝空いた腕）。画面の角度 150°未満のコマ数（暫定の目安で、自然さの条件ではない）
- 重なり：画面の中で敵の囲みが主人公の囲みに重なる割合の最大と、半分以上重なるコマ数
- 命中の手掛かり：ダメージの数字が出ていたコマ数・最初のコマの時刻、体力の帯が出ていたコマ数
- 貫通：表示の面の貫通の最大（mesh-check。部位ごと）、接地：両足が浮いたコマ・足裏の最低・接地中のずれ（n1-check の集計をそのまま）
"""
import json, math, sys

PARTS = ['pel', 'chest', 'shR', 'elR', 'wrR', 'tip', 'shL', 'elL', 'wrL', 'head']


def summarize(raw, summ):
    out = {}
    for key, rows in raw.items():
        hz = int(key.split(':')[0]); dt = 1 / hz
        pre = rows[0]; R = [r for r in rows if r.get('rich')]
        if not R or not pre.get('rich'):
            continue
        feet = ['R' if i == 0 else 'L' for i, s in enumerate(pre['soles']) if s and min(s[2], s[5]) < 0.02]
        w0 = pre['rich']['pos']['wrR']; start = None
        for i, r in enumerate(rows[1:], 1):
            w = r['rich']['pos']['wrR']
            if math.dist(w, w0) > 0.02:
                start = round(i * dt, 4); break
        peaks = {}
        for p in PARTS:
            best = (0, None)
            for i in range(1, len(rows)):
                a, b = rows[i - 1]['rich']['pos'].get(p), rows[i]['rich']['pos'].get(p)
                if a is None or b is None: continue
                v = math.dist(a, b) / dt
                if v > best[0]: best = (v, round(i * dt, 4))
            peaks[p] = [round(best[0], 2), best[1]]
        order = [p for p, _ in sorted(((p, v[1]) for p, v in peaks.items() if v[1] is not None and p in ('pel', 'chest', 'shR', 'elR', 'wrR', 'tip')), key=lambda x: x[1])]
        el = {k: [min(r['rich']['elb'][k] for r in rows), max(r['rich']['elb'][k] for r in rows)] for k in ('R3', 'L3', 'R2', 'L2')}
        lt150 = {k: sum(1 for r in rows if r['rich']['elb'][k] < 150) for k in ('R2', 'L2')}
        ov = [r['rich']['box']['ovl'] for r in rows if r['rich'].get('box')]
        dmg = [i for i, r in enumerate(rows) if r['rich']['lab']['dmg']]
        hp = sum(1 for r in rows if r['rich']['lab']['hp'])
        s = summ.get(key, {})
        out[key] = {'feet_at_press': feet, 'par_step': pre['rich']['sup'], 'start_s': start,
                    'peak_speed_mps_at_s': peaks, 'peak_order': order, 'elbow_deg_min_max': el, 'screen_elbow_lt150_frames': lt150,
                    'overlap_max': max(ov) if ov else None, 'overlap_ge50_frames': sum(1 for v in ov if v >= 0.5),
                    'dmg_frames': len(dmg), 'dmg_first_s': round(dmg[0] * dt, 4) if dmg else None, 'hp_frames': hp,
                    'mesh_max': s.get('mesh_max'), 'both_feet_air_frames': s.get('both_feet_air_frames'), 'sole_min_m': s.get('sole_min_m'),
                    'support_slip_m_per_frame': s.get('support_slip_m_per_frame'), 'hands': s.get('hands'), 'frames': len(rows)}
    return out


if __name__ == '__main__':
    for f in sys.argv[1:]:
        d = json.load(open(f, encoding='utf-8'))
        res = summarize(d['raw'], d['summary'])
        print('==', f)
        for k, v in res.items():
            print(k, json.dumps(v, ensure_ascii=False))
