# bash tudo.sh <views,...>     sheets, pieces and drafts, one after the other; the two sheets at the same time
cd "$(dirname "$0")"; BL=/c/Users/local/.cache/rybo-tools/blender-4.5.9-windows-x64/blender.exe
[ -n "$2" ] || { (cd viver; python sheet.py 2>&1 | tail -n 1) & (cd trabalho; python sheet.py 2>&1 | tail -n 1) & wait; }
bash pecas.sh | grep -E "TOTAL|rror"; "$BL" -b -P vista.py -- novo $1 draft 2>&1 | grep -E "rror|line "
