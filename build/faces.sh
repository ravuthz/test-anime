#!/bin/bash
# previews of the heads: one GPU queue and one CPU queue side by side
rm -f ../wip/*_f[0-3].png
bash run.sh 50 1 t_face.py "hero gpu" "friend gpu" "madam gpu" & bash run.sh 55 1 t_face.py "maiden cpu" "elder cpu" & wait
python mont.py ../wip/faces.jpg 5 330 $(for c in hero maiden friend elder madam; do echo ../wip/ref_$c.png ../wip/${c}_f0.png ../wip/${c}_f1.png ../wip/${c}_f2.png ../wip/${c}_f3.png; done)
grep -ahE "^LOG.*(hair|done)" ../wip/t_face_*pu.log
