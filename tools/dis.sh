#!/bin/zsh
# dis.sh <name> <addr> <count> : disassemble flash as 32-bit code after it has entered protected mode
Q=/opt/homebrew/opt/qemu/bin/qemu-system-x86_64; R=${0:A:h:h}; S=$R/logs/dis.sock; rm -f $S
$Q -accel tcg -machine q35 -cpu Penryn -m 512 -bios $R/vm/$1.fd -display none -net none -monitor unix:$S,server,nowait & sleep 2
shift; { while [ $# -gt 0 ]; do echo "x/$2i $1"; shift 2; done; echo quit; } | nc -U -w 3 $S | tr -d '\r' | grep -E '^0x'; wait
