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

## Before building

- Start with the [SKR 2 board example](upstream/config/generic-bigtreetech-skr-2.cfg) for pin assignments. Verify board revision, MCU marking (STM32F407 or STM32F429) and wiring on the actual printer.
- The [stock SV01 example](upstream/config/printer-sovol-sv01-2020.cfg) targets an ATmega2560. Its pin assignments and build target are incompatible with this SKR 2.
- Use the [printer profile](../../docs/printer-profile.md) and live Marlin reports for travel, calibration and probe settings. Preserve the existing fan output limit until the hardware is verified.

This checkout contains upstream source and examples only. A working SV01 configuration and a verified firmware build are still pending.
