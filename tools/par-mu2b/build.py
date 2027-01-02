#!/usr/bin/env python3
"""MU-2B：回帰テスト用に、CF-1-H-S の回帰用の index.html（tools/par-cf1hs/build.py）へ、曲の部品（再生・選曲・読み取り）を足す。研究版の画面（panel.js）の代わりに、0.2秒ごとに場面を読み、選曲し、今の曲の出口に戸を挟むだけの短い動かし方を付ける。
曲のファイルは取りに行かない（届かない物として扱わせる。部品は理由を記録して続ける）。リポジトリの index.html・previews には書かない。使い方：python3 tools/par-mu2b/build.py 出力.html [--default0]"""
import json, re, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent; R = H.parents[1]; sys.path.insert(0, str(H)); sys.dont_write_bytecode = True; import tracks as T; out = Path(sys.argv[1]).resolve(); assert R not in out.parents, 'リポジトリの中には書かない'
subprocess.run([sys.executable, '-B', str(R/'tools/par-cf1hs/build.py'), str(out), *sys.argv[2:]], check=True); s = out.read_text(encoding='utf-8'); js = lambda f: re.sub(r"\nif\(typeof module!=='undefined'\).*\n?$", '\n', (H/f).read_text(encoding='utf-8'))
RUN = """(function mu2bReg(){ const M={}, D=mu2bDirector(); let E=null, gate=null, cur; window.__mu2bReg={n:0,err:null,cats:{}}; setInterval(()=>{ try{ if(!AC||!AU.ok) return; if(!gate){ gate=AC.createGain(); for(const k in AU.scenes){ const g=AU.scenes[k].g; g.disconnect(); g.connect(gate); } gate.connect(AU.bgm); E=mu2bEngine({ctx:AC,out:AU.bgm,tracks:MU2B_DATA.tracks,base:'',fetchImpl:()=>Promise.reject(new TypeError('なし'))}); E.volume(1); } const r=D.update(mu2bFacts(M),performance.now()/1000); if(r.song!==cur){ cur=r.song; E.request(r.song,{...r.sw,why:r.why}); } E.tick(); __mu2bReg.n++; __mu2bReg.cats[r.cat]=(__mu2bReg.cats[r.cat]||0)+1; }catch(e){ __mu2bReg.err=String(e.stack||e); } },200); })();
"""
ADD = '\nconst MU2B_DATA='+json.dumps(dict(tracks=T.tracks()), ensure_ascii=False, separators=(',', ':'))+';\n'+''.join(js(f) for f in ('engine.js', 'director.js', 'facts.js'))+RUN
k = '__cf1h.set(true,__HS.new);\n'; assert s.count(k) == 1; i = s.index(k)+len(k); s = s[:i]+ADD+s[i:]; out.write_text(s, encoding='utf-8'); print(out, len(s))
