#!/usr/bin/env python3
"""共通の安全検査（V3.0 の層2）。Claude Code・Codex・委任の道具が同じものを呼ぶ。
使い方：python3 tools/qa/guard-check.py [比べる元のコミット（既定 origin/develop/p3-integrated）]
文字列の一致だけでなく、元との差分の中身を見る。正当なテストや文書の変更は止めない。"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = sys.argv[1] if len(sys.argv) > 1 else 'origin/develop/p3-integrated'
problems, notes = [], []


def git(*a):
    return subprocess.run(['git', '-C', str(ROOT), *a], capture_output=True, text=True).stdout


html = (ROOT / 'index.html').read_bytes()
text = html.decode('utf-8')
# 1. 末尾は </body></html> で改行なし
if not html.endswith(b'</body></html>'):
    problems.append('index.html の末尾が </body></html>（改行なし）でない')
# 2. SAVE_KEY と v:1
if text.count("const SAVE_KEY='eiheiji_vs_beasts_v010';") != 1:
    problems.append("SAVE_KEY='eiheiji_vs_beasts_v010' の定義が1か所でない")
# セーブ形式 v:1：保存する所（saveGame）と読む所の版の値が 1 のまま
for pat, why in [(r"function saveGame\(\)[\s\S]{0,4000}?v:1", 'saveGame が v:1 を書く')]:
    if not re.search(pat, text):
        problems.append(f'{why}ことを確かめられない')
base_html = git('show', f'{BASE}:index.html')
if base_html:
    if base_html.count('v:1') != text.count('v:1'):
        notes.append(f"'v:1' の数が元と違う（{base_html.count('v:1')}→{text.count('v:1')}）。保存形式の変更でないか確かめる")
# 3. three.js r128 の読み込み
if 'three.js/r128/three.min.js' not in text and 'three@0.128.0' not in text:
    problems.append('three.js r128 の読み込みが見つからない')
if re.search(r'three@0\.(1[3-9]\d|[2-9]\d\d)', text) or re.search(r'three\.js/r(1[3-9]\d)', text):
    problems.append('r128 以外の three.js を読み込んでいる')
# 4. 差分の中の秘密情報と、委任の道具の伏せ字の混入
diff = git('diff', BASE, '--', '.', ':(exclude).qa-cache') + git('diff')
added = '\n'.join(l for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++'))
for pat, why in [(r'sk-[A-Za-z0-9]{20,}', 'API キー'), (r'gh[pousr]_[A-Za-z0-9]{20,}', 'GitHub トークン'),
                 (r'-----BEGIN [A-Z ]*PRIVATE KEY', '秘密鍵'), (r'eyJ[A-Za-z0-9_-]{30,}\.[A-Za-z0-9_-]{20,}', 'JWT'),
                 (r'auth\.json', '認証ファイル名')]:
    if re.search(pat, added):
        problems.append(f'差分に{why}らしい文字列がある')
for f in git('diff', '--name-only', BASE).split():
    p = ROOT / f
    if p.is_file() and p.suffix in ('.html', '.js', '.cjs', '.py', '.md') and '[redacted]' in p.read_text(encoding='utf-8', errors='ignore'):
        # 伏せ字を作る道具そのもの（codex-delegate.py は秘密を「[redacted]」に置き換える）は除く。生成物の伏せ字の検出は弱めない（2026-12-06）
        if 'guard-check' not in f and f != 'tools/codex-delegate.py' and not f.startswith('docs/'):
            problems.append(f'{f} に [redacted] が入っている（生成物は作り方の道具で作り直す）')
# 5. 新しい音などの素材は台帳に記録する
for f in git('diff', '--name-only', '--diff-filter=A', BASE).split():
    if re.search(r'\.(wav|ogg|mp3|m4a|opus|flac)$', f):
        reg = (ROOT / 'docs/asset-registry.md').read_text(encoding='utf-8')
        if Path(f).name not in reg:
            problems.append(f'{f} が docs/asset-registry.md に記録されていない（出典・ライセンス）')
for n in notes:
    print('注意 ' + n)
if problems:
    for p in problems:
        print('NG ' + p)
    sys.exit(1)
print(f'OK 安全検査（元 {BASE}）：末尾・SAVE_KEY・保存形式 v:1・three r128・秘密情報・伏せ字・素材の台帳（セーブ互換は tests/chapter2-save.cjs で確かめる）')
