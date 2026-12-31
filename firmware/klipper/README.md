# Klipper for the modified Sovol SV01

[Klipper3d/klipper](https://github.com/Klipper3d/klipper) is a Git submodule in `upstream/`. The development baseline is [`v0.14.0-20-g57330fa0a`](https://github.com/Klipper3d/klipper/commit/57330fa0a5b9e7d8ea73984a616f0a9f91470476), 20 commits after the v0.14.0 release. This matches the running Raspberry Pi host as verified on 2026-12-30. Keep printer configuration and macros outside the submodule in `firmware/klipper/config/`.

## Get the pinned source

From the parent repository root after cloning or pulling, run

```sh
git submodule update --init --recursive -- firmware/klipper/upstream
git -C firmware/klipper/upstream describe --tags --always --dirty
git rev-parse HEAD:firmware/klipper/upstream
```

Git records an exact commit. A detached HEAD inside the submodule is expected. The Pi tracks the upstream development branch independently. Updating this repository does not update the Pi, and a host update can move ahead of this pin.

## Check alignment before an MCU build

Run these commands in the Pi's SSH session.

```sh
git -C ~/klipper rev-parse HEAD
git -C ~/klipper status --porcelain
git -C ~/klipper describe --tags --always --dirty
grep '^Git version:' ~/printer_data/logs/klippy.log | tail -1
```

Compare the full host SHA with the parent repository's recorded submodule SHA. Check for an empty status and a matching version in the running host's startup log. If they differ, review the intervening changes and reconcile the versions before building. Record the chosen pin and build settings together. Use the same source revision for the host and the SKR 2 build.

## SKR 2 MCU build

The [configuration seed](mcu/skr2-f407.config) targets the [inspected board](../../docs/marlin-diagnostics.md). Use it with the pin above. The [Marlin SKR 2 build](../marlin/v4.4/ini/stm32f4.ini) selects an 8 MHz crystal and a 32 KiB offset. The [Klipper board example](upstream/config/generic-bigtreetech-skr-2.cfg) also specifies that offset. The bootloader itself has not been read back.

| Setting | Selection |
|---|---|
| Processor | STM32F407VGT6, 168 MHz core, 8 MHz external reference |
| Application start | 0x08008000, after 32 KiB |
| Host link | Native USB serial on PA11/PA12, serial generated from chip ID |
| Startup GPIO | Empty. Configure the SKR 2 motor power gate (PC13) in the future printer configuration |

### Rebuild in isolation

Run in a Linux checkout of this repository with GNU Make, Python 3 and the Arm bare-metal GCC toolchain installed. The commands use a fresh directory for both Kconfig and build outputs. On a Pi with a standalone Klipper checkout, use that checkout for `src` and an absolute path to the copied seed for `seed`.

```sh
set -eu
src="$PWD/firmware/klipper/upstream"
seed="$PWD/firmware/klipper/mcu/skr2-f407.config"
test "$(git -C "$src" rev-parse HEAD)" = 57330fa0a5b9e7d8ea73984a616f0a9f91470476
test -z "$(git -C "$src" status --porcelain)"
work=$(mktemp -d)
echo "$work"
cp "$seed" "$work/.config"
make -C "$src" KCONFIG_CONFIG="$work/.config" OUT="$work/out/" olddefconfig
grep '^CONFIG_' "$seed" | while read -r line; do
    grep -Fxq "$line" "$work/.config" || { echo "Missing $line"; exit 1; }
done
make -C "$src" KCONFIG_CONFIG="$work/.config" OUT="$work/out/" -j2
arm-none-eabi-objdump -h "$work/out/klipper.elf" | grep ' \.text '
sha256sum "$work/out/klipper.bin"
```

### Build verification · 31 December 2026

Arm GCC 14.2.1 produced a 46,464-byte test binary. The ELF `.text` load address was `0x08008000`. The generated dictionary reported `stm32f407xx`, 168 MHz, USB on PA11/PA12 and hardware PWM support. SHA-256 for this build only (toolchain changes can affect it):

```text
f4d32148ace1b5ea32c2b9c37a020d1486c3d04eb027351cf05b19e25874b38b
```

The test build has not been flashed. Keep the binary separate from Marlin recovery media. The board example specifies SD-card flashing and warns against `make flash`. Prepare the printer configuration and recovery procedure before installing anything.

## Printer configuration pending

- Start with the SKR 2 board example for pin assignments. Use the actual dedicated BLTouch input and shared Z driver arrangement.
- The [stock SV01 example](upstream/config/printer-sovol-sv01-2020.cfg) targets an ATmega2560. Its pin assignments and build target are incompatible with this SKR 2.
- Use the [printer profile](../../docs/printer-profile.md) and live Marlin reports for travel, calibration and probe settings. Preserve the existing fan output limit until the hardware is verified.
