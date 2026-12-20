# GP2X Caanoo firmware 1.0.6 mods

Patches for the official GPH Caanoo firmware 1.0.6 (rev142):

- **NH** — HOLD (lock) switch disabled: buttons, stick, touchscreen and vibration keep working.
- **NH2** — NH + HOLD reported as a regular joystick button (BTN 0x127) + battery shown as 1–100 in the main menu.

Firmware images are not included (they contain GPH proprietary binaries).
The scripts rebuild them from the official archive `Caanoo_v1.0.6_rev142_Full_20101006_FB.7z`
(OpenHandhelds Caanoo archive, Firmwares).

## Contents

- `tools/patch_kernel.py` — binary patch of `uImage-n35` (5 instructions, HOLD ignored).
- `tools/patch_cramfs.py`, `tools/cramfs.py` — NH: in-place patch of `ad7993.ko` in `cramfs.img` (LZO cramfs).
- `tools/v2/cramfs_tree.py` — cramfs (LZO) reader/rebuilder; reproduces the official image byte-for-byte.
- `tools/v2/patch_ad7993_holdbtn.py` — HOLD as a joystick button.
- `tools/v2/batt.c`, `link.ld`, `table.h`, `patch_menu.py` — battery percent code cave for `gp2xmenu`.
- `tools/v2/icons.py` — generates `battery_101..200.png`; `emu.py` — Unicorn test of the code cave.
- `caanoo-1.0.6-nohold-kernel.patch` — the same HOLD change at source level (GPH GPL kernel sources).

Flash from a small SD card (FAT32, 4 GB worked; a 32 GB card hung the updater): copy files to the card root,
power on holding R, wait for "Complete". Bootloader is untouched, so R-mode recovery always works.
Use at your own risk.
