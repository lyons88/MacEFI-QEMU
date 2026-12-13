#!/bin/zsh
# stall.sh <name> [secs]: run, then show registers, code at EIP and stack
R=${0:A:h:h}; Q=${MACEFI_QEMU:-$R/qemu/qemu-system-x86_64}; export MACEFI_POST=1; S=$R/logs/stall.sock; rm -f $S
$Q -L /opt/homebrew/opt/qemu/share/qemu -accel tcg -machine q35 -cpu Penryn -m 2048 -bios $R/vm/$1.fd -display none -vga std -net none -monitor unix:$S,server,nowait -d guest_errors,unimp -D $R/logs/stall.log > $R/logs/stall.out 2>&1 &
sleep ${2:-6}
print -l stop "info registers" "x/24i \$eip-24" "x/24i \$eip" "x/64wx \$esp" "x/40wx \$ebp" cont stop "info registers" quit | nc -U -w 4 $S | tr -d '\r' | grep -vE '^(XMM|FPR|YMM|\(qemu\) *$|DR|FCW|[DEFG]S|LDT|TR|EFER)'
wait; sort $R/logs/stall.out | uniq -c | head; tail -5 $R/logs/stall.log
