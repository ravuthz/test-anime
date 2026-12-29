#!/bin/bash
# run.sh LIMIT_SECONDS JOBS script.py "args" "args" ... : headless Blender jobs, at most JOBS at once, each with a time limit
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; L=$1; J=$2; S=$3; shift 3
export BL L S
printf '%s\n' "$@" | xargs -P "$J" -I{} bash -c 'n=$(echo "{}" | tr " /" "__"); timeout -k 3 $L "$BL" -b --python-exit-code 7 --python "$S" -- {} > "../wip/$(basename $S .py)_$n.log" 2>&1 || { echo "FAILED({}) code $?"; grep -aE "Error|error|line [0-9]+" "../wip/$(basename $S .py)_$n.log" | tail -8; }'
