# bash pecas.sh        light pieces of both sheets, at the same time
BL=/c/Users/local/.cache/rybo-tools/blender-4.5.9-windows-x64/blender.exe; cd "$(dirname "$0")"
for p in ${*:-viver trabalho}; do (cd $p; "$BL" -b --factory-startup --python-exit-code 1 -P build.py 2>&1 | grep -E "PIECE|TOTAL|rror|line ") & done; wait
