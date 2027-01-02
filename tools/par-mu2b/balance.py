#!/usr/bin/env python3
"""MU-2B：stems.cjs で別々に録った効果音・環境音・今の曲と、曲のファイルから、場面ごとの釣り合いを測る。使い方：balance.py 録音のフォルダ [足す大きさ dB（曲ごとの mix の代わりに試す）]
大きさは K 特性（ITU-R BS.1770）の LUFS。効果音は、0.4秒ごとの大きさの上から1割の所（鳴っている時）で見る。高さごと（3分の1オクターブを3つずつ）に、効果音・曲・環境音も比べる"""
import json, sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True; import judge as J
SR = 48000; D = Path(sys.argv[1]); TRY = float(sys.argv[2]) if len(sys.argv) > 2 else None
def raw(n): x = np.fromfile(D/f'{n}.raw', '<i2'); return x[:len(x)//2*2].reshape(-1, 2)/32768.0, json.loads((D/f'{n}.json').read_text())
B1, A1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585]; B2, A2 = [1, -2, 1], [1, -1.99004745483398, .99007225036621]
def kw(x):  # K 特性を、周波数の上で掛ける
    n = len(x); z = np.exp(-2j*np.pi*np.fft.rfftfreq(n)); P = lambda c: c[0]+c[1]*z+c[2]*z*z; return np.fft.irfft(np.fft.rfft(x, axis=0)*(P(B1)/P(A1)*P(B2)/P(A2))[:, None], n, axis=0)
def mom(x): y = (kw(x)**2).sum(1); n = 19200; h = 4800; c = np.concatenate([[0], np.cumsum(y)]); i = np.arange(0, max(1, len(y)-n), h); return -.691+10*np.log10((c[np.minimum(i+n, len(y))]-c[i])/n+1e-12)
def integ(x):
    m = mom(x); p = 10**((m+.691)/10); a = m > -75
    if not a.any(): return -99.0
    r = -.691+10*np.log10(p[a].mean())-10; return round(float(-.691+10*np.log10(p[a & (m > r)].mean())), 1)
BAND = [(63, 125), (125, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000)]
def bands(x): y = x.mean(1); n = 4096; w = np.hanning(n); q = np.stack([y[i:i+n]*w for i in range(0, len(y)-n, n//2)]); P = (np.abs(np.fft.rfft(q))**2).mean(0)*2/(SR*(w**2).sum()); f = np.fft.rfftfreq(n, 1/SR); return [round(float(10*np.log10(P[(f >= a) & (f < b)].sum()*(f[1]-f[0])+1e-14)), 0) for a, b in BAND]
se, ms = raw('se'); amb, ma = raw('amb'); old, mo = raw('old'); LATE = .085; cut = lambda x, M, k: x[int((dict(M['marks'])[k]+LATE)*SR):int((dict(M['marks'])[k+'〆']+LATE)*SR)]
def song(i, db): r = np.asarray(J.ref(i), np.float64); return r*10**((J.T[i]['db']+db)/20)*.4
print('場所｜効果音 大きい所(上1割)・環境音・今の曲 LUFS')
S = {}
for k in ('town', 'field', 'river', 'mountain', 'normal', 'fight'):
    a, b, c = cut(se, ms, k), cut(amb, ma, k), cut(old, mo, k); m = mom(a); S[k] = (float(np.percentile(m, 90)), integ(b), integ(c)); print(f'{k:9s}', round(S[k][0], 1), '最大', round(float(m.max()), 1), '｜環境', S[k][1], '｜今の曲', S[k][2])
print('高さの帯', BAND); print('効果音（戦い）', bands(cut(se, ms, 'fight'))); print('効果音（歩き）', bands(cut(se, ms, 'normal'))); print('環境音（探索）', bands(cut(amb, ma, 'normal'))); print('環境音（川）', bands(cut(amb, ma, 'river'))); print('今の曲', bands(old[SR*10:SR*55]))
print('曲｜全体・3秒ごとの静かな所(下1割)／大きい所(上1割) LUFS'); W = dict(A4R='normal', B3='field', Rr='river', C4r='mountain', D2='normal', E='fight', F3='town', N='normal')
for i, k in W.items():
    x = song(i, TRY if TRY is not None else J.T[i]['mix']); m = mom(x); q = np.convolve(10**(m/10), np.ones(27)/27, 'valid'); q = 10*np.log10(q); print(f'{i:4s}', integ(x), '静', round(float(np.percentile(q, 10)), 1), '大', round(float(np.percentile(q, 90)), 1), f'｜{k}：効果音との差', round(integ(x)-S[k][0], 1), '環境との差', round(integ(x)-S[k][1], 1), '今の曲との差', round(integ(x)-S[k][2], 1), bands(x), '山', round(20*np.log10(np.abs(x).max()), 1))
mix = [np.abs(a).max() for a in (se, amb, old)]; print('山 dBFS 効果音・環境音・今の曲', [round(20*np.log10(v), 1) for v in mix])
# ---- 聞き取れる割合：短い時間×高さの升目ごとに、目当ての音が「ほかの音の合計＋3dB」を超えている割合（目当ての音が鳴っている升目だけ。Cooke の glimpse の考え方）
ED = np.geomspace(80, 8000, 25)
def tiles(x): y = x.mean(1); n = 2048; h = 960; w = np.hanning(n); q = np.stack([y[i:i+n]*w for i in range(0, len(y)-n, h)]); P = np.abs(np.fft.rfft(q))**2/(w**2).sum()/n; f = np.fft.rfftfreq(n, 1/SR); return np.stack([P[:, (f >= a) & (f < b)].sum(1) for a, b in zip(ED, ED[1:])], 1)+1e-13
def heard(t, others, floor=1e-8, rng=30): lim = np.maximum(floor, t.max()*10**(-rng/10)); on = t > lim; return round(100*float((t[on] > 2*sum(others)[on]).mean()), 1)
def fit(x, n): return np.resize(x, (n, x.shape[1])) if len(x) < n else x[:n]
print('\n効果音が聞き取れる割合 %（戦い。環境音込み）'); s0 = cut(se, ms, 'fight'); n = min(len(s0), len(cut(amb, ma, 'fight')), len(cut(old, mo, 'fight'))); A = tiles(fit(cut(amb, ma, 'fight'), n)); TS = tiles(fit(s0, n))
print('  曲なし', heard(TS, [A]), ' 今の曲', heard(TS, [A, tiles(fit(cut(old, mo, 'fight'), n))]), ' E', {g: heard(TS, [A, tiles(fit(song('E', g)[SR*a:], n))]) for g in (-16, -15, -14, -13, -12, -11, -10) for a in (8,)})
print('曲が聞き取れる割合 %（環境音の中。歩いている場所）')
for i, k in W.items():
    if k == 'fight': continue
    a = tiles(cut(amb, ma, k)); X = {}
    for g in (-15, -12, -9, -6): t = [tiles(song(i, g)[int(q*SR):int(q*SR)+len(cut(amb, ma, k))]) for q in (0, 10, 20, 30, 40, 50, 60, 70)]; X[g] = round(float(np.mean([heard(z[:len(a)], [a[:len(z)]], rng=25) for z in t])), 0)
    o = tiles(cut(old, mo, k)); m = min(len(o), len(a)); print(f'  {i} {k}', X, '今の曲', heard(o[:m], [a[:m]], rng=25))
# ---- 小さなスピーカー（低い音が出ない）を想定：ある高さから下を、1オクターブ 24dB で落とした時の大きさ
def small(x, fc): n = len(x); f = np.fft.rfftfreq(n, 1/SR); H = (f/fc)**4/np.sqrt(1+(f/fc)**8); return np.fft.irfft(np.fft.rfft(x, axis=0)*H[:, None], n, axis=0)
print('\n小さなスピーカーの想定（LUFS）：そのまま → 200Hz・300Hz・450Hz より下が出ない時'); o = old[SR*10:SR*62]
for nm, x in [('今の曲', o), ('効果音（戦い）', cut(se, ms, 'fight')), ('環境音（拠点）', cut(amb, ma, 'town')), *[(i, song(i, J.T[i]['mix'])) for i in W], ('F2r', song('F2r', J.T['F2r']['mix'])), ('C2c', song('C2c', J.T['C2c']['mix']))]: print(f'  {nm}', integ(x), '→', *[integ(small(x, c)) for c in (200, 300, 450)])
