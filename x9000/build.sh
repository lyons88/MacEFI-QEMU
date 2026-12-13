#!/bin/zsh
# build.sh IN.fd OUT.fd : iMac7,1 ROM (Apple's, or a 2 MB dump of your own chip) -> ROM for a Core 2 Extreme X9000 at its normal 2.8 GHz. IN.fd is never changed.
set -e
[ $# -eq 2 ] || { sed -n 2p $0; exit 1; }
R=${0:A:h:h}; W=$(mktemp -d); T=$R/tools
python3 $T/c2e_patch.py --only-fix $1 $W/1
python3 $T/cpuid_patch.py $W/1 $W/2
python3 $T/quad_hw_patch.py $W/2 $W/3 $R/c2e/ucode/06-17-06 10676
python3 $T/ram8_patch.py $W/3 $2
rm -r $W; shasum -a 256 $2
