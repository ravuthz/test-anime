#!/bin/bash
rm -f ../wip/*_w[0-3].png; bash run.sh 55 1 t_wear.py "hero gpu" "friend gpu" "maiden gpu" & bash run.sh 58 1 t_wear.py "elder cpu" "madam cpu" & wait
python mont.py ../wip/wear.jpg 8 520 $(for c in hero maiden friend elder madam; do echo ../wip/${c}_w0.png ../wip/${c}_w1.png ../wip/${c}_w2.png ../wip/${c}_w3.png; done); grep -ahE "^LOG.*(dress|done|J )" ../wip/t_wear_*pu.log
