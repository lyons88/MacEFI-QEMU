#!/bin/sh
cd "$(dirname "$0")" && xcrun clang -target x86_64-unknown-windows -O2 -ffreestanding -fshort-wchar -mno-red-zone -fno-stack-protector -mno-implicit-float -fno-asynchronous-unwind-tables -Wall -Wno-unused-parameter -c juniperfb.c -o juniperfb.obj &&
python3 mkrom.py juniperfb.obj ../rdn-visiontek6770.rom ../juniper-efi.rom
