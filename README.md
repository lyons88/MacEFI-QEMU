# MacEFI-QEMU

Runs Apple's own iMac7,1 (24", Mid 2007) EFI firmware in a patched QEMU on an Apple silicon Mac, and patches that firmware for CPUs and memory Apple never supported. It also has a Mac mini 3,1 (2009) board.

**Nothing here has been flashed to a real Mac.** Every result comes from the emulator. A bad flash needs an external programmer to undo.

## What works in the emulator

| | |
|---|---|
| **Systems** | Mavericks and Yosemite start from Apple's firmware, with boot picker, NVRAM, sound and network |
| **Graphics** | Emulated Radeon HD 5770 with Apple's own driver, drawn with Metal |
| **8 GB memory** | Fixes the bug that leaves 4 of 8 GB uncached |
| **Core 2 Extreme X9000** | 2.8 GHz on both cores (Apple's firmware holds it at 1.2 GHz) |
| **Core 2 Extreme QX9300** | All 4 cores at 2.4 GHz. A real iMac also needs pin changes: [qx9300/README.txt](qx9300/README.txt) |
| **Mac mini 3,1 with 4 cores** | Apple's Mini firmware starts only 2 of 4 cores. The patched one starts all 4. An installed Yosemite runs to the desktop on the Mini's own GeForce 9400M with Apple's own Nvidia driver; the 3D is drawn by the host's OpenGL: [macmini31/README.txt](macmini31/README.txt) |
| **Apple's firmware updater** | Writes a whole emulated flash chip |

Known gaps: the emulated Mac goes to sleep but crashes when it wakes, and the graphics need a Mac host.

## What you must add yourself

Apple's firmware and software are not in this repository.

| Put it here | What it is |
|---|---|
| `vm/IM71.fd` | The 2 MB iMac7,1 ROM from Apple's iMac EFI Firmware Update 1.3. Link and checksum are in [firmware/](firmware) |
| `vm/MM31.fd` | Only for the Mac mini: the 4 MB ROM, see [macmini31/README.txt](macmini31/README.txt) |
| `osk.txt` | The 64-character Apple SMC key, on one line |
| `gpu/5770-apple.rom` | ROM of an Apple Radeon HD 5770 |
| `nvram/` and `logs/` | Two empty folders |
| `c2e/ucode/06-17-06`, `06-17-0a` | CPU microcode from [Intel's repository](https://github.com/intel/Intel-Linux-Processor-Microcode-Data-Files) (X9000 and QX9300) |
| A disk image | Your own Mac OS X installation |

`vm/IM71.fd` has this SHA-256: `a05447c7e6a3c1c3d9dbf8f22ee70d3c0c47ac7acb2bc3f3fb854ce8defd99b8`

## Build QEMU

The patch is for QEMU commit `e1705a25aff35635c360bbaba4c2731d019a422a` (v11.1.0-rc2).

```bash
git clone https://gitlab.com/qemu-project/qemu.git
cd qemu
git checkout e1705a25aff35635c360bbaba4c2731d019a422a
git apply ../MacEFI-QEMU/qemu/macefi-qemu.patch
./configure --target-list=x86_64-softmmu
zsh ../MacEFI-QEMU/tools/rebuild.sh $PWD
```

## Run

```bash
python3 tools/boot.py IM71 86400 --window --ram 8 --hd YOURDISK.img
```

Add `--option` for the boot picker. `python3 tools/live.py IM71` shows the serial output live.

## Patch a ROM

```bash
zsh x9000/build.sh vm/IM71.fd vm/IM71-X9000-HW-8GB.fd
```

For a real iMac, use a dump of **that iMac's own chip** as the input: it holds the serial number. Read [x9000/README.txt](x9000/README.txt) first.

## Where things are

- `tools/`: start scripts, firmware patchers and analysis tools
- `qemu/`: the QEMU patch
- `c2e/NOTES.txt`: what we found in the firmware, and all test results
- `x9000/`, `qx9300/`: guides and build scripts for the two CPUs
- `macmini31/`: guide and scripts for the Mac mini 3,1
- `gpu/efi/`: a small EFI display driver for Juniper Radeons
- `flash/`, `macos/`: notes on Apple's updater and on macOS

The notes mention files that are left out here because they are Apple's, hold data of one Mac, or are too large.

## Licence

`qemu/macefi-qemu.patch` changes QEMU and is under the GNU GPL version 2, like QEMU. No licence has been chosen for the rest yet.
