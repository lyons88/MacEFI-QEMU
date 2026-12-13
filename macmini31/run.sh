#!/bin/zsh
# run.sh ROM.fd SECONDS [boot.py options] : start the Mac mini 3,1 board with a 2.53 GHz quad-core CPU. CORES=2 gives a dual core.
set -e
[ $# -ge 2 ] || { sed -n 2p $0; exit 1; }
R=${0:A:h:h}; F=${1:A}; T=$2; shift 2
export MACEFI_ROM=$F MACEFI_XE=4 MACEFI_FSB=0 MACEFI_CPU='core2duo,model=23,stepping=10,+sse4.1,-hypervisor,model-id=Intel(R) Core(TM)2 Extreme CPU Q9300  @ 2.53GHz'
python3 $R/tools/boot.py MM31 $T --cores ${CORES-4} --ram 2 "$@"
