"""曲ごとの設定（ループ点・つなぎ方・戻る時の区切り）。根拠は docs/par/mu2a.md §4。
音源そのものは加工しない。ここにある数字は、再生のしかただけを決める。
  le  : 次の頭を鳴らし始める位置（秒）。小節の並びがそろう曲は「小節の長さ×整数−頭の一打の遅れ」、そろわない曲は、曲の終わりが静まった所
  out : つなぐ時に、前の終わりを消す長さ（秒）  inn : 次の頭の入りの長さ  from : 次の頭の入りの始まりの大きさ（1＝そのまま）
  pre : 消し始めを、つなぎ目より何秒早めるか  end : 解いた後の曲の長さ（秒。ffmpeg で実測）
  cues: 戦いなどから戻る時に使う、曲の区切り（秒）"""
import json
END = {'A4': 84.0, 'C2c': 37.085, 'B2c': 28.135, 'C3': 84.0, 'D2': 72.0, 'E': 54.0, 'F2': 72.0, 'A3': 72.0, 'G': 83.45}
LATE = {'D2': 0.030, 'E': 0.038, 'F2': 0.042, 'G': 0.040}   # 曲の頭の一打が、ほかの小節の一打より遅れて入る長さ（秒）。beat.py で実測
BAR = lambda bpm, n: round(60 / bpm * 4 * n, 3)
END_BAR = lambda i, bpm, n: round(60 / bpm * 4 * n - LATE[i], 3)       # 次の頭の一打が、小節線の並びに乗る位置
CUE = lambda bpm, *n: [0.0] + [round(60 / bpm * 4 * k - 0.05, 3) for k in n]  # 小節の頭の打音を欠かないよう、0.05秒前から
PLAY = {
    'A4': dict(le=83.0, out=1.0, inn=1.2, **{'from': 0.35}, bar=0, cues=[0, 30.4, 51.8, 65.0], basis='拍の並びは一定でない。終わりは -43dB まで静まる。頭との差が約23dBあるので、入りだけ緩める', quiet=[[30.0, 30.4], [50.4, 51.8], [64.0, 65.0]]),
    'C2c': dict(le=36.3, out=0.7, inn=0.02, **{'from': 1}, bar=0, cues=[0, 19.6, 26.9], basis='拍の並びは一定でない。終わりは 36.3秒で -42dB まで静まる', quiet=[[19.2, 19.6], [26.5, 26.9], [36.6, 37.0]]),
    'B2c': dict(le=27.551, out=0.55, inn=0.02, **{'from': 1}, bar=BAR(98, 1), cues=[0, 10.2, 20.0], basis='98BPM の45拍目。終わりの音が -25dB から下がり始める所', quiet=[[9.7, 10.2], [19.5, 20.0]]),
    'C3': dict(le=BAR(78, 27), out=0.9, inn=0.01, **{'from': 1}, bar=BAR(78, 1), cues=CUE(78, 6, 10, 16, 20), basis='78BPM の27小節。ファイルは28小節目の途中で切れている', quiet=[]),
    'D2': dict(le=END_BAR('D2', 76, 22), pre=0.07, out=0.08, inn=0.01, **{'from': 1}, bar=BAR(76, 1), cues=CUE(76, 3, 6, 12, 18), basis='76BPM の22小節。23小節目の頭の打音が二重にならないよう、小節線で短く入れ替える', quiet=[]),
    'E': dict(le=END_BAR('E', 112, 24), out=2.0, inn=0.01, **{'from': 1}, bar=BAR(112, 1), cues=CUE(112, 8, 16), basis='112BPM の24小節。その後ろの約2秒は、ほぼ無音', quiet=[[51.9, 54.0]]),
    'F2': dict(le=END_BAR('F2', 86, 25), out=2.2, inn=0.01, **{'from': 1}, bar=BAR(86, 1), cues=CUE(86, 4, 10, 15, 20), basis='86BPM の25小節。終わりは -37dB まで静まる', quiet=[]),
    'A3': dict(le=71.55, out=0.45, inn=0.02, **{'from': 1}, bar=0, cues=[0], basis='拍の並びは一定でない。終わりは 71.5秒で -38dB まで静まる', quiet=[[71.7, 72.0]]),
    'G': dict(le=END_BAR('G', 74, 25), out=1.2, inn=0.01, **{'from': 1}, bar=BAR(74, 1), cues=CUE(74, 8, 16), basis='74BPM の25小節。音がほぼ同じ大きさで続く', quiet=[]),
}
def tracks(manifest):
    m = json.load(open(manifest, encoding='utf-8'))
    out = {}
    for t in m['tracks']:
        p = PLAY[t['id']]
        out[t['id']] = dict(id=t['id'], title=t['title'], role=t['proposed_role'], file=t['path'].split('/')[-1], sha=t['sha256'], bytes=t['bytes'],
                            db=t['initial_relative_gain_db'], lufs=t['integrated_lufs'], tp=t['true_peak_dbtp'], dur=t['mp3_container_seconds'], end=END[t['id']], **p)
    return out
