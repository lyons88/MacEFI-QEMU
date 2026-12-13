#!/bin/zsh
# build.sh IN.fd OUT.fd : Mac mini 3,1 ROM (from tools/mm31_rom.py, or a 4 MB dump of your own chip) -> ROM that reports 4 cores. IN.fd is never changed.
set -e
[ $# -eq 2 ] || { sed -n 2p $0; exit 1; }
python3 ${0:A:h:h}/tools/quad_patch.py $1 $2; shasum -a 256 $2
