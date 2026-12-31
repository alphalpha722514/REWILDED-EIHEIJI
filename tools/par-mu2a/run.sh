#!/bin/bash
# MU-2A の検査を、まとめて並べて回す。使い方：run.sh 記録のフォルダ [並べる数]   （調べる版は MU2A_DIR で替えられる）
H=$(cd "$(dirname "$0")" && pwd); O=$1; J=${2:-3}; mkdir -p "$O"
node "$H/director.test.cjs" > "$O/director.log"
printf '%s\n' identity story race fail fail2 offline control blocked back breath modes switch words kind oldnew seamA seamB seamC | xargs -P "$J" -I{} sh -c "node '$H/check.cjs' {} > '$O/{}.log' 2>&1"
node "$H/layout.cjs" > "$O/layout.log" 2>&1
tail -qn1 "$O"/{director,identity,story,race,fail,fail2,offline,control,blocked,back,breath,modes,switch,words,kind,oldnew,seamA,seamB,seamC,layout}.log; echo "全部終わり"
