#!/bin/bash
# round.sh TAG [ids] : rebuild the characters, render the face close-ups, lay them next to the video crops
cd "$(dirname "$0")/../build"; T=$1; shift; IDS=${@:-friend maiden}
bash run.sh 240 2 build.py $IDS && bash run.sh 240 1 ../boardwalk/faces.py "gpu 96" && python facecmp.py _$T
grep -ah "landmarks\|profile shift" ../wip/build_*.log | tail -4
