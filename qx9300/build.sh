#!/bin/zsh
# build.sh IN.fd OUT.fd : iMac7,1 ROM (Apple's, or a 2 MB dump of your own chip) -> ROM for a Core 2 Extreme QX9300. IN.fd is never changed.
set -e
[ $# -eq 2 ] || { sed -n 2p $0; exit 1; }
R=${0:A:h:h}; W=$(mktemp -d); T=$R/tools
python3 $T/c2e_patch.py --half --x9000 12:own $1 $W/1
python3 $T/cpuid_patch.py $W/1 $W/2
python3 $T/quad_patch.py $W/2 $W/3
python3 $T/quad_hw_patch.py $W/3 $W/4 $R/c2e/ucode/06-17-0a
python3 $T/ram8_patch.py $W/4 $2
rm -r $W; shasum -a 256 $2
