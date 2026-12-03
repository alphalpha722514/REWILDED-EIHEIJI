#!/bin/bash
# 検証の環境を作り直す（コンテナが再起動したあとも同じ手順で）。ゲーム本体の動作環境とは別。
# 使い方：source tools/qa/setup.sh   （.qa-cache/ に依存物を置き、環境変数を出す）
set -u
QA_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
QA_CACHE="${QA_CACHE:-$QA_ROOT/.qa-cache}"
mkdir -p "$QA_CACHE"
need_install=0
[ -f "$QA_CACHE/node_modules/three/build/three.min.js" ] || need_install=1
[ -d "$QA_CACHE/node_modules/linkedom" ] || need_install=1
if [ "$need_install" = 1 ]; then
  echo "[qa] 依存物を入れる：three@0.128.0（本編と同じ r128）・linkedom@0.18.15"
  (cd "$QA_CACHE" && [ -f package.json ] || echo '{"name":"qa-cache","private":true}' > "$QA_CACHE/package.json"; cd "$QA_CACHE" && npm install --no-audit --no-fund --silent three@0.128.0 linkedom@0.18.15) || { echo "[qa] npm install に失敗"; return 1 2>/dev/null || exit 1; }
fi
PW_NODE="${PW_NODE:-/opt/node-tools/node_modules}"
[ -d "$PW_NODE/playwright" ] || echo "[qa] 注意：Node の Playwright が $PW_NODE に無い"
[ -d /opt/pw-browsers ] || echo "[qa] 注意：Chromium（/opt/pw-browsers）が無い"
export NODE_PATH="$PW_NODE:$QA_CACHE/node_modules"
export THREE_JS="$QA_CACHE/node_modules/three/build/three.min.js"
export PYTHONPATH="$QA_ROOT/tools/qa/pwshim${PYTHONPATH:+:$PYTHONPATH}"
export SHOP_CHROMIUM_SANDBOX=0
grep -q "REVISION=\"128\"\|REVISION = '128'\|\"128\"" "$THREE_JS" && echo "[qa] three.js r128：$THREE_JS" || echo "[qa] 注意：three.js が r128 でない"
echo "[qa] NODE_PATH・THREE_JS・PYTHONPATH（中継）・SHOP_CHROMIUM_SANDBOX=0 を設定した"
