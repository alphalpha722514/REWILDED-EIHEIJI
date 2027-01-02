"""MU-2B：曲ごとの設定。音源は加工しない。数字は再生のしかただけを決める。
新しい6曲（A4R・B3・Rr・C4r・F3・N）：曲の終わりに次の頭が焼き込んである。1本の音源を loopStart→loopEnd でくり返す（native）。はじめは0秒から。
前からの曲と F2r：MU-2A で検証した「重ねてつなぐ」設定を、tools/par-mu2a/tracks.py からそのまま引き継ぐ（F2r は F2 と同じ）。
cues：戦いなどから戻る時に使う区切り（秒）。新しい曲は、0.4秒ごとの大きさがまわり6秒より 3〜19dB 静かな所のすぐ後（tools の外で実測。docs/par/mu2b.md §4）。A4R は 70秒まで A4 と同じ波形なので、A4 の区切りを使う"""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.dont_write_bytecode = True
import importlib.util; _s = importlib.util.spec_from_file_location('mu2a_tracks', H.parent/'par-mu2a'/'tracks.py'); A = importlib.util.module_from_spec(_s); _s.loader.exec_module(A)
NEW = {'A4R': [0, 30.4, 51.8, 65.0], 'B3': [0, 14.3, 28.6, 65.3], 'Rr': [0, 11.7, 25.4, 52.3], 'C4r': [0, 17.2, 32.2, 54.9], 'F3': [0, 13.7, 32.9, 56.5], 'N': [0, 12.9, 29.7, 49.2, 67.0]}
AUTO = ['A4R', 'B3', 'Rr', 'C4r', 'D2', 'E', 'F3', 'N']; HAND = ['F2r', 'C2c', 'A3', 'G']; OLDER = ['A4', 'B2c', 'C3', 'F2']
# ゲームの中での大きさ（dB）。曲を -24.6 LUFS にそろえる db に足す。この後に本編の曲の音量 0.4（-8.0dB）が掛かる。数は実測から（docs/par/mu2b.md §6）
MIX = {'*': -12.0, 'Rr': -10.0, 'F3': -11.0, 'B3': -11.0}
def tracks(man=None):
    M = json.loads((man or H/'manifest.json').read_text(encoding='utf-8'))['tracks']; out = {}
    for k in AUTO+HAND+OLDER:
        t = M[k]; d = dict(id=k, title=t['title'].split('（')[0], file=t['asset'].split('/')[-1], sha=t['mp3_sha256'], bytes=t['mp3_bytes'], db=t.get('recommended_audition_gain_db', t.get('initial_relative_gain_db')), kind='auto' if k in AUTO else 'hand' if k in HAND else 'older')
        if k in NEW: d.update(native=True, ls=float(t['loop_start']), le=float(t['loop_end']), end=float(t['loop_end']), cues=NEW[k])
        else: q = 'F2' if k == 'F2r' else k; p = A.PLAY[q]; d.update(native=False, ls=0.0, end=A.END[q], **{x: p[x] for x in ('le', 'out', 'inn', 'from', 'cues')}, **({'pre': p['pre']} if 'pre' in p else {}))
        assert d['db'] is not None; d['mix'] = MIX.get(k, MIX['*']); out[k] = d
    return out
if __name__ == '__main__': print(json.dumps(tracks(), ensure_ascii=False, indent=1))
