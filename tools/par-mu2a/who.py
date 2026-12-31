#!/usr/bin/env python3
"""録音の中で、実際にどの曲の、どこが、どの大きさで鳴っているかを、波形の一致から判定する（画面の表示は使わない）。
使い方：who.py 録音.raw 音源フォルダ [出力.json]   （録音は S16_LE・2ch・48kHz）"""
import json, os, subprocess, sys, tempfile
import numpy as np
SR = 48000; R = 6000; N = 1 << 19; WIN = 1.0; HOP = 0.25

def down(x):
    n = len(x); m = n * R // SR; f = np.fft.rfft(x); k = min(len(f), int(2600 * n / SR)); g = np.zeros(m // 2 + 1, complex); g[:k] = f[:k]
    return np.fft.irfft(g, m) * m / n

class Who:
    def __init__(self, folder, ids=None):
        self.ref = {}; self.F = {}; self.C = {}; self.step = {}; self.raw = {}; self.mm = {}; here = os.path.dirname(os.path.abspath(__file__))
        for t in json.load(open(os.path.join(here, 'manifest.json'), encoding='utf-8'))['tracks']:
            if ids and t['id'] not in ids: continue
            cache = os.path.join(tempfile.gettempdir(), 'mu2a-ref2-' + t['sha256'][:16] + '.npz')
            if not os.path.exists(cache):
                raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(folder, t['path'].split('/')[-1]), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], stdout=subprocess.PIPE, check=True).stdout
                x = np.frombuffer(raw, np.float32).reshape(-1, 2); d = np.abs(np.diff(x, axis=0)).max(1); d = d[:len(d) // 480 * 480].reshape(-1, 480).max(1); tmp = cache + '.%d.npz' % os.getpid(); np.savez(tmp, x=down(x.mean(1).astype(np.float64)), d=d); os.replace(tmp, cache)
            z = np.load(cache); self._add(t['id'], z['x'], z['d']); self.raw[t['id']] = (os.path.join(folder, t['path'].split('/')[-1]), os.path.join(tempfile.gettempdir(), 'mu2a-full-' + t['sha256'][:16] + '.f32'))
        for f in sorted(os.listdir(os.path.join(here, 'old'))):   # 本編を実際に動かして録った旧BGM（20dB 上げて保存）
            x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(here, 'old', f), '-f', 'f32le', '-'], stdout=subprocess.PIPE, check=True).stdout, np.float32).astype(np.float64); self._add('旧:' + f[:-5], x, np.full(len(x) // 60 + 2, 0.02))
        self.last = []
    def _add(self, i, x, d):
        self.ref[i] = x; self.F[i] = np.conj(np.fft.rfft(x.astype(np.float32), N)); self.C[i] = np.concatenate([[0], np.cumsum(x ** 2)]); self.step[i] = d
    def _search(self, w):
        L = len(w); W = np.fft.rfft(w.astype(np.float32), N); nw = np.sqrt((w ** 2).sum()) + 1e-12; best = (0, None, 0, 0)
        for i, F in self.F.items():
            r = np.fft.irfft(W * F, N); r = np.concatenate([r[:1], r[:0:-1]])[:len(self.ref[i]) - L]   # ずれ＝曲の中の位置
            c = self.C[i]; e = c[L:L + len(r)] - c[:len(r)]; q = r / (np.sqrt(np.maximum(e, 0)) * nw + 1e-9); q[e < 1e-3] = 0; k = int(q.argmax())
            if q[k] > best[0]: best = (float(q[k]), i, k, float(r[k] / e[k]))
        return best
    def _at(self, w, i, k):
        x = self.ref[i]; L = len(w)
        if k < 0 or k + L > len(x): return (0, i, k, 0)
        b = (0, i, k, 0)
        for d in range(-3, 4):
            if k + d < 0 or k + d + L > len(x): continue
            s = x[k + d:k + d + L]; e = (s ** 2).sum(); 
            if e < 1e-3: continue
            r = (w * s).sum(); q = r / (np.sqrt(e) * (np.sqrt((w ** 2).sum()) + 1e-12))
            if q > b[0]: b = (float(q), i, k + d, float(r / e))
        return b
    def _full(self, i):
        if i not in self.mm:
            src, c = self.raw[i]
            if not os.path.exists(c):
                tmp = c + '.%d' % os.getpid(); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-f', 'f32le', '-ac', '2', '-ar', str(SR), tmp], check=True); os.replace(tmp, c)
            self.mm[i] = np.memmap(c, np.float32, 'r').reshape(-1, 2)
        return self.mm[i]
    def _same(self, x, t, w):
        """1曲だけが同じ大きさで鳴っている所で、元の曲と、左右別・全部の高さで引き算する。返す物：左右の大きさ、左右の残り（力の割合）"""
        f = self._full(w['id']); a = int(t * SR); n = SR // 2; y = x[a:a + n]; k = int(w['pos'] * SR)
        if k < 40 or k + n + 40 > len(f) or len(y) < n: return None
        m = y.mean(1); g = f[k - 40:k + n + 40].astype(np.float64); gm = g.mean(1); q = np.correlate(gm, m, 'valid'); j = int(q.argmax())
        if j < 1 or j > 79: return None
        d = q[j - 1] - 2 * q[j] + q[j + 1]; e = float(np.clip(0.5 * (q[j - 1] - q[j + 1]) / d, -0.5, 0.5)) if d < 0 else 0.0
        F = np.fft.rfft(g[j:j + n], axis=0); s = np.fft.irfft(F * np.exp(2j * np.pi * np.fft.rfftfreq(n) * e)[:, None], n, axis=0); c = slice(400, n - 400); out = []
        for h in (0, 1):
            u, v = s[c, h], y[c, h]; b = (u * v).sum() / ((u ** 2).sum() + 1e-12); out.append((round(float(b), 4), round(float(((v - b * u) ** 2).sum() / ((v ** 2).sum() + 1e-9)), 5), float((v ** 2).mean())))
        return [out[0][0], out[1][0], out[0][1], out[1][1], round(10 * np.log10(min(out[0][2], out[1][2]) + 1e-12), 1)]
    def _seg(self, w, b):
        # 標本の間のずれを、前後の一致から求めて合わせる（合わせないと、引いた残りに同じ曲が残る）
        x = self.ref[b[1]]; k = b[2]; L = len(w); g = lambda j: x[j:j + L] if 0 <= j and j + L <= len(x) else None; s = g(k); a, c = g(k - 1), g(k + 1)
        if a is None or c is None: return s
        ya, y0, yc = (w * a).sum(), (w * s).sum(), (w * c).sum(); q = ya - 2 * y0 + yc
        if q >= 0: return s
        d = float(np.clip(0.5 * (ya - yc) / q, -0.6, 0.6)); return s + d * 0.5 * (c - a) + d * d * 0.5 * (c - 2 * s + a)
    def run(self, x, hop=HOP, win=WIN):
        dd = np.abs(np.diff(x, axis=0)).max(1); y = down(x.mean(1)); L = int(win * R); H = int(hop * R); out = []; self.last = []
        for a in range(0, len(y) - L, H):
            fdb = round(float(10 * np.log10((x[a * 8:(a + L) * 8] ** 2).mean(0).max() + 1e-12)), 1); w = y[a:a + L].copy(); db = 10 * np.log10((w ** 2).mean() + 1e-12); found = []
            if db > -75:
                e0 = (w ** 2).sum(); res = w; cand = [(i, k + H) for i, k in self.last]
                for _ in range(3):
                    if found and (res ** 2).sum() / e0 < 0.02: break   # ほぼ説明がついた
                    b = max((self._at(res, i, k) for i, k in cand if not any(f[1] == i and abs(f[2] - k) < 600 for f in found)), default=(0, None, 0, 0))
                    left = (res ** 2).sum() / e0
                    if b[0] < (0.9 if not found else 0.8): 
                        c = self._search(res); b = c if c[0] > b[0] + 0.05 else b
                    if b[1] is None or b[0] < (0.45 if not found else 0.4) or left < 0.02: break
                    found.append(b); s = self._seg(res, b); res = res - (res * s).sum() / ((s ** 2).sum() + 1e-12) * s
                # 2つ以上なら、大きさを同時に解き直す
                if len(found) > 1:
                    A = np.stack([self._seg(w, f) for f in found], 1); g = np.linalg.lstsq(A, w, rcond=None)[0]; found = [(f[0], f[1], f[2], float(v)) for f, v in zip(found, g)]; res = w - A @ g
                self.last = [(f[1], f[2]) for f in found]; rest = float((res ** 2).sum() / e0)
            else: rest = 0; self.last = [(i, k + H) for i, k in self.last]
            st = float(dd[a * 8:(a + L) * 8].max())
            out.append(dict(t=round(a / R, 3), over=st, full=fdb, db=round(float(db), 1), rest=round(rest, 3), who=[dict(id=f[1], pos=round(f[2] / R, 3), gain=round(f[3], 3), fit=round(f[0], 3)) for f in found]))
        # 実際の段差から、鳴っている曲が元々持つ段差を引く。曲が入り始める窓ではまだ言い当てられないので、前後1秒の窓で分かった曲（続けて2回以上、同じ位置の流れ）も数える
        for n, r in enumerate(out):
            z = {}
            for m in range(max(0, n - 4), min(len(out), n + 5)):
                for w in out[m]['who']:
                    if w['fit'] < 0.6: continue
                    c = (w['id'], round((w['pos'] - (out[m]['t'] - r['t'])) * 10)); z.setdefault(c, []).append(abs(w['gain']))
            for w in r['who']: z.setdefault((w['id'], round(w['pos'] * 10)), []).extend([abs(w['gain'])] * 2)
            ex = 0
            for (i, p), g in z.items():
                if len(g) < 2 or (i, p - 1) in z and len(z[(i, p - 1)]) >= len(g): continue
                k = p * 10; ex += max(g) * float(self.step[i][max(0, k - 13):max(0, k + int(win * 100) + 14)].max(initial=0))
            r['over'] = round(r['over'] - ex * 1.15, 4)
            if 0 < n < len(out) - 1 and len(r['who']) == 1 and r['who'][0]['id'] in self.raw and r['who'][0]['fit'] > 0.95 and r['db'] > -50:
                w = r['who'][0]; nb = [o['who'][0] for o in (out[n - 1], out[n + 1]) if len(o['who']) == 1 and o['who'][0]['id'] == w['id']]
                if len(nb) == 2 and all(abs(o['gain'] / w['gain'] - 1) < 0.012 for o in nb) and all(abs((o['who'][0]['pos'] - o['t']) - (w['pos'] - r['t'])) < 0.0006 for o in (out[n - 1], out[n + 1])): r['same'] = self._same(x, r['t'], w)
        return out

def load(p):
    b = np.fromfile(p, '<i2'); return b[:len(b) // 2 * 2].reshape(-1, 2) / 32768.0

def spans(rows, fit=0.6, least=2):
    """同じ曲が続けて聞こえる区間にまとめる"""
    s = []
    for r in rows:
        for w in r['who']:
            if w['fit'] < fit or w['gain'] < 0.004: continue
            for q in s[::-1]:
                if q['id'] == w['id'] and r['t'] - q['t1'] < 0.8 and abs((w['pos'] - q['p1']) - (r['t'] - q['t1'])) < 0.02: q.update(t1=r['t'], p1=w['pos'], n=q['n'] + 1, gmax=max(q['gmax'], w['gain'])); break
            else: s.append(dict(id=w['id'], t0=r['t'], p0=w['pos'], t1=r['t'], p1=w['pos'], n=1, gmax=w['gain']))
    return [q for q in s if q['n'] >= least]

def report(x, rows):
    pk = float(np.abs(x).max()) if len(x) else 0; d = np.abs(np.diff(x, axis=0)).max(1) if len(x) > 1 else np.zeros(1)
    return dict(sec=round(len(x) / SR, 2), peak=round(20 * np.log10(pk + 1e-9), 2), step=round(float(d.max()), 4), over=max([r['over'] for r in rows], default=0), rows=rows, spans=spans(rows))

if __name__ == '__main__':
    W = Who(sys.argv[2]); x = load(sys.argv[1]); rows = W.run(x)
    if len(sys.argv) > 3: json.dump(report(x, rows), open(sys.argv[3], 'w'))
    else:
        for q in spans(rows): print(q)
