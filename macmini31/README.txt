MAC MINI 3,1 (2009, Nvidia MCP79) WITH A FOUR-CORE CPU

Only tested in the emulator. Nothing here has been flashed to a real Mac mini.

THE FAULT
Apple's firmware lists two CPUs in its APIC table and DSDT, whatever CPU is fitted. Mac OS X starts only the CPUs in that list.

RESULTS (Yosemite installer, 2 GB RAM, verbose boot, 200 seconds each)
  ROM        CPU      Cores started   Result
  Apple's    2 cores  2               installer starts
  Apple's    4 cores  2               stops after "AppleIntelCPUPowerManagement: ready" (same place both times)
  patched    4 cores  4               installer starts

The first three runs were made with another graphics card in the emulator. The patched ROM was then run again with the 9400M: all 4 cores
start and the installer is on the screen.

An installed Yosemite with 4 GB, in single-user mode: 2.53 GHz, 1064 MHz bus, 4 cores. Four busy loops ran at 97, 97, 94 and 92% CPU.
(An earlier version of this file said the firmware drops the CPU to 2.40 GHz. That was wrong: the firmware handles the half multiplier.)

THE FIX
tools/quad_patch.py adds CPUs 2 and 3 to both tables. It is the only change. The two bugs that the iMac7,1 needs patched (wrong PECI
register, wrong CPU type) are not in this firmware.

BUILD
1. Get Apple's Mac mini EFI Firmware Update 1.2 (link and checksum in firmware/) and take MM31_0081_06B_LOCKED.scap out of the app.
2. python3 tools/mm31_rom.py MM31_0081_06B_LOCKED.scap vm/MM31.fd
3. zsh macmini31/build.sh vm/MM31.fd vm/MM31-Quad.fd
4. zsh macmini31/run.sh vm/MM31-Quad.fd 60        (the first start makes nvram/MM31.nvram)
5. python3 tools/bootargs.py nvram/MM31.nvram "-v debug=0x8 serial=3 nv_disable=1"
   (serial=3: serial output. nv_disable=1: keeps macOS's own Nvidia driver off; without it macOS crashes, see below)
6. zsh macmini31/run.sh vm/MM31-Quad.fd 200 --disk YOURDISK.img        (add --window to see the screen)
7. grep 'ProcessorId\|Started cpu' logs/MM31.com1        (lists the cores that started)

  ca3582a79a5fb94d1c89e5a0b53ee3519ffdf7ca6a1ae84277c2bd25ab05eb09  vm/MM31.fd
  940f369d0eb1a12a8c035cf71809df61f2866fcdde23a4088ebd80691116f971  vm/MM31-Quad.fd

FOR A REAL MAC MINI
Do not flash vm/MM31-Quad.fd: it has no serial number data. Read the Mini's own 4 MB chip twice, check that both dumps are the same, and
give that dump to build.sh. Keep the dump, and have a programmer ready to write it back.
A four-core CPU may also need changes to the CPU's pins. The emulator cannot test pins, voltage, heat or power.

KNOWN GAPS OF THE EMULATED BOARD
- The graphics chip is the Mini's own GeForce 9400M, but only its display part. The firmware's Nvidia driver runs its video BIOS, reads
  the monitor on the mini-DVI port and sets 1280x800, and the Yosemite installer shows on it.
- There is no 2D or 3D engine. macOS's Nvidia driver needs them ("rmStart failed") and crashes, so nv_disable=1 is needed.
  A real Mini does not need it.
- The Mini DisplayPort has nothing connected.
- No Ethernet.
- A few starts hung while the firmware woke the other cores. The cause is not known. Later starts worked.
- An installed Yosemite gets stuck at login with nv_disable=1 (single-user mode works).
- Not tested: more than 4 GB of RAM, sleep.
