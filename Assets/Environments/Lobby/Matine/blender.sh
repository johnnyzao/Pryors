#!/bin/bash
# finds the Blender the other studies use
for b in "/c/Program Files/Blender Foundation/"*/blender.exe "$HOME"/*/blender*/blender.exe; do [ -x "$b" ] && B="$b"; done
exec "${B:-blender}" "$@"
