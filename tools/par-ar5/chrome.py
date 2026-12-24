#!/usr/bin/env python3
"""AR-5（AR-4 の写し）：Node の記録の全部の点を、AR-2 の run-chromium.py で測り直し、台帳へ書く。使い方：python3 -B tools/par-ar5/chrome.py 元.json.gz 出力.json.gz"""
import datetime, gzip, json, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; now = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')
e = {'tool': 'chrome', 'note': Path(sys.argv[1]).name, 'environment': 'chromium', 'start': now()}; p = subprocess.run([sys.executable, '-B', str(R/'tools/par-ar2/run-chromium.py'), *sys.argv[1:3]], cwd=R)
try: n = len(json.loads(gzip.decompress(Path(sys.argv[2]).read_bytes()))['rows'])+2  # 起動の時の検査（別の場所での照合を含む）を2回として足す
except Exception: n = None
e.update(end=now(), exit=p.returncode, officialPoints=n); (R/'docs/par/ar5/ledger.jsonl').open('a').write(json.dumps(e)+'\n'); sys.exit(p.returncode)
