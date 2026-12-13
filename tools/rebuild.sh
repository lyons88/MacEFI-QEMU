#!/bin/zsh
# rebuild.sh QEMU_SOURCE : build the patched QEMU and put it in qemu/
set -e
R=${0:A:h:h}; cd "$1/build"; ninja qemu-system-x86_64; cp qemu-system-x86_64 $R/qemu/.new; mv -f $R/qemu/.new $R/qemu/qemu-system-x86_64
