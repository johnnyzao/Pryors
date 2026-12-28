#!/bin/bash
# builds and checks the pieces named, or all
cd "$(dirname "$0")"; A="$*"; A=${A:-SnackBar Popcorn FilmCan FilmCanRust SpeakerPost TicketBooth MovieScreen MarqueeSign PlasticChair PlasticChairRed PlasticTable}
python pieces.py >/dev/null
one(){ bash blender.sh -b --factory-startup --python-exit-code 1 -P $1/build.py > $1/build.log 2>&1 || { echo "$1 FAIL"; grep -E "Error|line [0-9]+" $1/build.log | tail -4; return; }
 echo "== $1 $(python -c "import json;r=json.load(open('$1/report.json'));print([r[f'LOD{i}']['total'] for i in range(3)])") $(python ../../../../.agents/skills/pryors-decor/scripts/check_prop.py $1 2>/dev/null | grep -v '^OK' | cut -c1-250)"; }
export -f one; printf '%s\n' $A | xargs -P3 -I{} bash -c 'one {}'
