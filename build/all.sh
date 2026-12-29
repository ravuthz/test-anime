#!/bin/bash
# all.sh SAMPLES SCALE VIEWS [ids]: rebuild and preview. Builds run together; each sheet starts as soon as its build is saved.
IDS=${4:-"hero friend maiden elder madam"}; rm -f ../wip/ok_*; for c in $IDS; do rm -f ../wip/${c}_s[$3].png; done
(for c in $IDS; do (bash run.sh 58 1 build.py $c; touch ../wip/ok_$c) & done; wait) &
lane() { d=$1; shift; for c in "$@"; do until [ -f ../wip/ok_$c ]; do sleep .3; done; bash run.sh 50 1 sheet.py "$c $d $S $K $V"; done; }
S=$1; K=$2; V=$3; G=(); C=(); i=0; for c in $IDS; do if [ $((i++ % 5)) -lt 3 ]; then G+=($c); else C+=($c); fi; done
lane gpu "${G[@]}" & lane cpu "${C[@]}" & wait; python compose.py; grep -ahE "saved|sheet done|Error" $(for c in $IDS; do ls ../wip/build_$c.log ../wip/sheet_${c}_*; done) | grep -v HIP
