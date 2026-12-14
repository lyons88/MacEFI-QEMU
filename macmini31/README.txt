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
5. python3 tools/bootargs.py nvram/MM31.nvram "-v debug=0x8 serial=3"
   (serial=3: serial output)
6. zsh macmini31/run.sh vm/MM31-Quad.fd 200 --disk YOURDISK.img        (add --window to see the screen, --ram 4 for an installed Yosemite)
7. grep 'ProcessorId\|Started cpu' logs/MM31.com1        (lists the cores that started)

  ca3582a79a5fb94d1c89e5a0b53ee3519ffdf7ca6a1ae84277c2bd25ab05eb09  vm/MM31.fd
  940f369d0eb1a12a8c035cf71809df61f2866fcdde23a4088ebd80691116f971  vm/MM31-Quad.fd

3.6 GHZ (OPTIONAL, EMULATOR ONLY)
python3 tools/mini_oc_patch.py vm/MM31-Quad.fd vm/MM31-Quad-OC36.fd
Adds 3.60, 3.47, 3.20, 2.93 and 2.67 GHz above Apple's five steps (2.53 to 1.60 GHz), which keep their speeds and voltages. Yosemite goes to
3.6 GHz under load and back to 1.6 GHz when idle. QEMU itself does not get faster.
Do not flash it: 3.6 GHz is 42% over the rating, the voltages (1.25 V at the top) are guesses, and the Mini's cooling and power supply
were made for a 25 W dual core.
  3f0b9240d60a9dbda7095ee0b879822581fc1c0a62b318787c98a131983cb4a9  vm/MM31-Quad-OC36.fd

FOR A REAL MAC MINI
Do not flash vm/MM31-Quad.fd: it has no serial number data. Read the Mini's own 4 MB chip twice, check that both dumps are the same, and
give that dump to build.sh. Keep the dump, and have a programmer ready to write it back.
A four-core CPU may also need changes to the CPU's pins. The emulator cannot test pins, voltage, heat or power.

KNOWN GAPS OF THE EMULATED BOARD
- Graphics: see THE GEFORCE 9400M below for what is missing.
- The Mini DisplayPort has nothing connected.
- Two of nine starts on 2026-12-13 went wrong in macOS's graphics: once Nvidia's driver crashed before the login screen, once it did not start
  and the window kept showing boot text. Starting again worked; the cause is not known.
- A few starts hung while the firmware woke the other cores. The cause is not known. Later starts worked.
- Not tested: more than 4 GB of RAM, sleep.

SOUND AND ETHERNET
- Sound: MACEFI_AUDIO=coreaudio zsh macmini31/run.sh ...  (pa or alsa on Linux). The codec is the Mini's Realtek ALC885 with all of its parts, and
  Yosemite's own AppleHDA driver uses it. Output only: nothing is recorded from the inputs, and nothing counts as plugged in.
- Ethernet: the Mini's own Nvidia controller (hw/net/nv_eth.c, 10de:0ab0) with Apple's nvenet driver. It is on by default, through QEMU's user
  network: the Mac reaches the internet, nothing outside reaches the Mac. 10 MB files went both ways three times without damage, at 12 to 38 MB/s.
  Not done: jumbo frames, wake on LAN, statistics. The address is QEMU's (52:54:00:...), as a ROM without board data has none.
  MACEFI_ETHLOG=1 logs the registers. Register names come from Linux's forcedeth driver.

THE GEFORCE 9400M
The emulated chip is the Mini's own (MCP79). Apple's unchanged Nvidia drivers run on it: the one in the firmware and the ones in Yosemite
(NVDAResmanTesla, NVDANV50HalTesla, GeForceTesla). Checked with an installed Yosemite 10.10.5, 4 GB, on an Apple M2: login, desktop, Dock,
a window with its shadow, the mouse pointer. One monitor, 1024x768.
- Shaders of the chip are translated to GLSL and drawn by the host's OpenGL 4.1, so this is not tied to macOS hosts. The Linux way (EGL)
  is written but has never been built or tried.
- Not done: geometry shaders, anti-aliasing, sRGB and depth textures, occlusion queries, clip rectangles, video decoding, a second monitor.
  Games and 3D programs have not been tried.
- The size of the display's read-ahead buffer (register 100b04) is a guess; the real number is not known.
Register and instruction names come from the envytools and nouveau projects and from Nvidia's open-gpu-doc.
