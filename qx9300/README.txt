QUAD-CORE iMac7,1 (24", Mid 2007, board 820-2110): CORE 2 EXTREME QX9300 (SLB5J, CPUID 1067A)

STATUS: THE FIRMWARE WORKS IN QEMU. NOTHING HERE HAS BEEN TRIED ON A REAL iMac. The pin list comes from comparing Intel's datasheet (320390-002)
with Apple's schematic 051-7229 rev 33, marked "Preliminary". QEMU has no pins, so it says nothing about them. You can lose the CPU or the board.
Our guess, not a measurement: about 60-65% that all four cores run on the iMac. The same changes are proven on the ThinkPad T61.

BOARD AND CPU CHANGES (pins marked "insulate" can also be cut off: permanent, but that is what the T61 repo does. Insulated pins get too thick
for the socket, and its holes then have to be drilled out to 1 mm with the socket's top taken off; one user damaged the socket or CPU by drilling with it on.)
  AA7                  board: CPU core power.  Insulate the CPU pin. The most important one: power would go into a signal pin (BR1#).
  AA8 AC8 D8 AE8       board: ground.          Insulate.
  F8                   board: ground.          LEAVE IT ALONE. The T61 guides do not touch it and theirs run.
  B23 (BSEL1)          Insulate it, OR remove R3086 (0 ohm). One of the two. R3084 then sets the 800 MHz bus. Without it the chip asks for 1066.
  D22 (GTLREF_2)       board: test point only. Needs 0.67 V (0.653-0.70): 1.00k 1% to the 1.05 V CPU supply, 1.78k 1% to ground.
                       Wrong or missing: expect only 2 cores, or no start.
  R7116                13.7k on 2.0-2.4 GHz boards (cut-off 65.2 A). Change to 15.8k as on Apple's 2.8 GHz board (75.2 A). The chip can draw 64 A.
  The pin map is mirrored when you look at the pins from below. Check every pin with a meter before power.

FIRMWARE (vm/IM71-QX9300-HW-8GB.fd; build.sh makes it)
  2.4 GHz top (12 x 200) at the chip's own rated voltage; 4 CPUs in the ACPI tables; Intel microcode A0B; Apple's 12-bit CPUID bug in the microcode
  loader fixed; a chip that reports 1066 is read as 800; CPU type bug ("333 MHz") fixed; 8 GB memory fix.
  DO NOT flash vm/IM71-Quad-8GB.fd: that one is for QEMU (3.2 GHz at a guessed 1.25 V).
  Read your chip twice, compare, keep the dump, and run build.sh on THAT dump: it holds your serial number. Our ROM file has none.
  Two patches are in the boot block: a bad write needs an external programmer. Flash and test with the OLD CPU first (T7700 works in QEMU).

TEST IN QEMU (from the MacEFI-QEMU folder)
  MACEFI_ROM=$PWD/vm/IM71-QX9300-HW-8GB.fd MACEFI_XE=4 MACEFI_FSB=0 \
  MACEFI_CPU='core2duo,model=23,stepping=10,+sse4.1,-hypervisor,model-id=Intel(R) Core(TM)2 Extreme CPU Q9300  @ 2.53GHz' \
  python3 tools/boot.py IM71 86400 --window --ram 8 --cores 4 --hd DISK
  Result 13 Dec 2026, Yosemite 10.10.5: 4 cores, all took microcode A0B, 800 MHz bus, 2.4 GHz under full load. logs/IM71.post shows UCODE and SPEED lines.

UNKNOWN UNTIL SOMEONE TRIES
  Does the 965 chipset accept a CPU made of two dies? YES, on a ThinkPad T61 (same chipset family):
    https://thinkpad-forum.de/threads/172581/ (German, el-sahef, 2014): Q9000, all 4 cores, stable. Posts 130 and 142: QX9300 too.
    https://codeberg.org/beef_water4789/T61-quadcore : short English guide by someone who did it with a QX9300.
    Same five pins as our list (D8 AA7 AA8 AC8 AE8). D22 is wired to AD26 there (1k + 2k = 0.70 V), and that works; our 0.67 V divider is optional.
    Differences: they keep a 1066 bus and fool the chipset; we keep 800 by cutting off BSEL1 (B23). That part is NOT proven by them.
    Some T61 boards have no through-hole under D22 and then the mod cannot be done that way. Apple's schematic names a test point (TP_CPU_RSVD7),
    but whether there is something to solder to must be checked on the board, on the underside below the socket.
    Their cores 3 and 4 stayed at the slowest speed, as the BIOS set up speed control for two cores only. In QEMU Yosemite switches speed control on for all 4 cores itself (MSR 1A0h bit 16, 13 Dec), so macOS should not have this problem. Windows or Linux may.
  A second-hand report about a Core 2 Quad in a Mac mini 3,1 / MacBook 5,x (Nvidia chipset): it posted and began to start Mac OS X but never finished, and
  probably only 2 cores worked. It had Apple's unmodified firmware, so no tables for 4 cores. Our tables start Yosemite with 4 cores in QEMU.
  One QX9300 in an iMac8,1 (another board) did not start; we know of no pin changes there.
  Also: cooling, regulator under 4-core load, whether the real chip takes the microcode, wake from sleep.
FIRST POWER-ON: minimum RAM, no disk. 2 cores only = look at D22. No start = power off at once, recheck the insulation, put the old CPU back.

SHARING: the tools and this text are ours. Apple's ROM and schematic are not: share the tools, and let people patch their own dump.
More detail: c2e/NOTES.txt sections 7-10.
