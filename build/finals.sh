#!/bin/bash
# finals.sh SAMPLES : full-quality sheets for all five, one GPU lane and one CPU lane
mkdir -p ../sheets; N=$1
(bash run.sh 900 1 final.py "maiden gpu $N" "madam gpu $N" "hero gpu $N") & (bash run.sh 900 1 final.py "elder cpu $N" "friend cpu $N"; bash run.sh 900 1 lineup.py "cpu $N 1") & wait
python sheets.py; python - <<'P'
from PIL import Image
Image.open('../wip/lineup.png').convert('RGB').save('../sheets/lineup.png')
P
