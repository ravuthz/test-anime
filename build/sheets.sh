#!/bin/bash
# sheets.sh SAMPLES SCALE VIEWS: preview sheets of all characters, GPU and CPU queues side by side
rm -f ../wip/*_s[0-3].png
bash run.sh 55 1 sheet.py "hero gpu $1 $2 $3" "friend gpu $1 $2 $3" "maiden gpu $1 $2 $3" & bash run.sh 58 1 sheet.py "elder cpu $1 $2 $3" "madam cpu $1 $2 $3" & wait
python compose.py
