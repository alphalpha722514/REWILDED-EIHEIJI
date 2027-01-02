"""CF-1-H-S の試験台：CF-1-H の試験台・判定（tools/par-cf1h。1文字も変えない）に、緩急の2案の表を足して使う。版の名前：old＝CF-1-F、new＝CF-1-H（基準版）、newA・newB＝今回の案（+ が付くと KI-20R も入れる）"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; ARGV = sys.argv; sys.argv = ['x', 'x', 'x', *[a for a in ARGV if a == '--mesh=1']]; sys.path.insert(0, str(HERE.parent/'par-cf1h'))
import judge as C, lab as L; sys.argv = ARGV
ev = L.ev; SHARP = (HERE/'table.js').read_text(encoding='utf-8').rstrip().rstrip(';')
SET0 = L.SET; TAB = {'new': 'H', 'newA': 'A', 'newB': 'B'}
def parts(sharp=SHARP, mesh=False, heavy=None): return L.parts(heavy or L.HEAVY, L.TABLE, mesh=mesh)+f";window.__HS={{H:{L.TABLE.rstrip().rstrip(';')}}};Object.assign(__HS,({sharp})(__HS.H));0"
def SET(m):
    b = m.rstrip('+'); return f"__ki20.set('{'B' if m.endswith('+') else 'off'}');__cf1h.set(true,__HS.{TAB[b]});0" if b in TAB else SET0(m)
L.SET = SET
# 試験の時計（ミリ秒）は 2^20 から始まり、1回の試験で約 33,000 進む。2^21・2^22 をまたぐと丸めが変わり、ちょうど 0.5秒で終わる技などが1コマずれる。2^26 から始めて、またがないようにする
POSE0 = L.K.pose
def pose(): s = POSE0(); a = 't=1048576;'; assert s.count(a) == 1; return s.replace(a, 't=67108864;')
L.K.pose = pose
# 試験の終わりの時刻が、コマの境目ちょうどだと、時計の丸めでコマの数が1つ前後する（時計が大きくなって桁が変わる時に、頁ごとに1回）。終わりを 4.3ミリ秒ずらす
def run(jobs, *a, **k): return L.run({n: {**v, 'secs': v.get('secs', 1.6)+.0043} for n, v in jobs.items()}, *a, **k)
