#!/bin/bash
# bash run.sh: sheet, model in three levels, checks. Add "fast" to keep the sheet.
cd "$(dirname "$0")"; B="$LOCALAPPDATA/Programs/Blender/4.5.15/blender"; R=$(cd ../../../.. && pwd)
[ "$1" = fast ] || python sheet.py || exit 1
python mkprop.py && "$B" -b --factory-startup --python-exit-code 1 -P build.py 2>&1 | grep -E "REPORT|Error|error|line "
python "$R/.agents/skills/pryors-decor/scripts/check_prop.py" . | grep -v "^OK" & python "$R/.agents/skills/pryors-3d-assets/scripts/detail.py" SM_PlotWall_LOD0.glb & wait
