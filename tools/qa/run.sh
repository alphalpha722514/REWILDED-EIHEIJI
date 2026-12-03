#!/bin/bash
# テストを1本ずつ流し、開始・終了・終了コード・所要時間・ok/FAIL の数をログに残す。
# 使い方：tools/qa/run.sh <ログのフォルダ> <テスト名…>   （tests/<名>.py か tests/<名>.cjs）
# 前に：source tools/qa/setup.sh
set -u
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; L="$1"; shift; mkdir -p "$L"
SUM="$L/summary.log"; echo "[qa] $(date -u +%FT%TZ) 開始 commit=$(git -C "$ROOT" rev-parse --short HEAD) tests=$*" | tee -a "$SUM"
for n in "$@"; do
  s=$(date +%s); f="$ROOT/tests/$n.py"; [ -f "$f" ] || f="$ROOT/tests/$n.cjs"
  [ -f "$f" ] || { echo "[qa] $n 見つからない" | tee -a "$SUM"; continue; }
  echo "[qa] $(date -u +%FT%TZ) START $n" | tee -a "$SUM"
  if [ "${f##*.}" = py ]; then (cd "$ROOT" && env -u GH_TOKEN -u GITHUB_TOKEN timeout "${QA_TIMEOUT:-2400}" python3 "$f") > "$L/$n.log" 2>&1
  else (cd "$ROOT" && env -u GH_TOKEN -u GITHUB_TOKEN timeout "${QA_TIMEOUT:-2400}" node "$f") > "$L/$n.log" 2>&1; fi
  e=$?
  ok=$(grep -c '^ok' "$L/$n.log"); fl=$(grep -c '^FAIL' "$L/$n.log"); pl=$(grep -c -E '^(合格|PASS)' "$L/$n.log")
  # 合格は「終了コード0・FAIL 0件・確かめた行（ok か 合格/PASS）が1件以上」のときだけ。それ以外は未完了か失敗。
  if [ "$e" = 0 ] && [ "$fl" = 0 ] && [ $((ok+pl)) -gt 0 ]; then st=合格
  elif [ "$e" = 124 ]; then st=未完了（時間切れ）
  elif [ "$e" = 0 ] && [ "$fl" = 0 ]; then st=未完了（確かめた行が0件）
  else st=失敗; fi
  echo "[qa] $(date -u +%FT%TZ) END $n $st exit=$e $(( $(date +%s)-s ))s ok=$ok fail=$fl pass_lines=$pl" | tee -a "$SUM"
  grep -E '^FAIL|Traceback|Error:' "$L/$n.log" | head -3 | cut -c1-200 | tee -a "$SUM"
done
rm -rf "$ROOT/tests/__pycache__" "$ROOT/tools/__pycache__"
echo "[qa] $(date -u +%FT%TZ) 終了" | tee -a "$SUM"
