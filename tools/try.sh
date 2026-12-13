#!/bin/zsh
# usage: try.sh <name> [cpu] [secs]
Q=${MACEFI_QEMU:-${0:A:h:h}/qemu/qemu-system-x86_64}; export MACEFI_POST=1; setopt nonomatch; R=${0:A:h:h}; n=$1; c=${2:-Penryn}; t=${3:-15}
rm -f $R/logs/$n.*
$Q -accel tcg -machine q35 -cpu $c -m 2048 -bios $R/vm/$n.fd -display none -vga std -net none -no-reboot \
 -serial file:$R/logs/$n.serial -monitor unix:$R/logs/$n.mon,server,nowait -d int,cpu_reset,guest_errors,unimp -D $R/logs/$n.int \
 -trace 'pci_cfg_*' > $R/logs/$n.out 2>&1 &
P=$!; sleep $t
print -l "info registers" "x/12i \$eip" "screendump $R/logs/$n.ppm" "quit" | nc -U -w 3 $R/logs/$n.mon | tr -d '\r' | grep -E 'EIP|RIP|EAX|RAX|^0x|CR0|CS ' 
wait $P; echo "exit $?"; wc -c $R/logs/$n.*; tail -5 $R/logs/$n.out
