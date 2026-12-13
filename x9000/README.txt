CORE 2 EXTREME X9000 (CPUID 10676, 2.8 GHz, 800 MHz bus) IN THE iMac7,1 (24", Mid 2007, board 820-2110)

STATUS: tested in QEMU only. NOTHING HERE HAS BEEN FLASHED TO A REAL MAC.
The chip needs NO pin or board changes. Optional: R7116 13.7k -> 15.8k, the value Apple fits with its own 2.8 GHz CPU (regulator cut-off 65.2 -> 75.2 A).

WHAT build.sh CHANGES IN APPLE'S ROM (vm/IM71-X9000-HW-8GB.fd is the result on Apple's plain ROM)
  1. Apple's firmware forces every 1067x chip to 6x = 1.2 GHz. Removed. Speeds and voltages are then the chip's own: top 14 x 200 = 2.8 GHz.
  2. CPU type bug: "333 MHz" and no bus speed in macOS. Fixed.
  3. Intel microcode 06-17-06 rev 60F added; Apple's loader compared only 12 bits of the CPUID, fixed as Apple did in the MacBook3,1 (boot block).
  4. 8 GB memory fix (boot block).
  5. A 1066 bus report is read as 800. Not needed for an X9000, harmless.
  The 3.2 GHz ROM (vm/IM71-C2E-8GB.fd) uses a guessed 1.25 V. Try it only after this one runs well on the real iMac.

ORDER FOR A REAL iMac
  1. Read the flash chip twice with the programmer, compare the two files, keep them in two places. The dump holds the serial number.
  2. zsh x9000/build.sh YOURDUMP.bin PATCHED.bin      never write the .fd from here: it has no serial number
  3. Write PATCHED.bin, read it back, compare.
  4. Start the iMac with the OLD CPU. Only when that works, swap the CPU.
  5. If it does not start: write the original dump back.
  macOS speed steps also need c2e/iMac7_1.plist (c2e/NOTES.txt section 5); without it macOS stays at the speed the firmware sets.
NOT COVERED BY QEMU: heat, the regulator, the real chip taking the microcode, waking all the way to the desktop (the firmware's part of waking works:
both cores get their microcode and full speed back).
