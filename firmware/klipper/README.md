# Klipper for the modified Sovol SV01

[Klipper3d/klipper](https://github.com/Klipper3d/klipper) is a Git submodule in `upstream/`. The initial pin is [v0.14.0](https://github.com/Klipper3d/klipper/tree/v0.14.0) at `c9559fa04ec6b11fb1a9a1610903546319fcf310`. Use the same checkout for the Linux host and the SKR 2 firmware build. Keep our future printer configuration and macros outside the submodule in `firmware/klipper/config/`.

## Get the pinned source

From the parent repository root after cloning or pulling, run

```sh
git submodule update --init --recursive -- firmware/klipper/upstream
git -C firmware/klipper/upstream describe --tags --always
```

Git records an exact commit. A detached HEAD inside the submodule is expected. To upgrade, review the upstream release notes, check out the chosen tag inside the submodule, then stage the changed submodule pointer in the parent repository.

## Before building

- Start with the [SKR 2 board example](upstream/config/generic-bigtreetech-skr-2.cfg) for pin assignments. Verify board revision, MCU marking (STM32F407 or STM32F429) and wiring on the actual printer.
- The [stock SV01 example](upstream/config/printer-sovol-sv01-2020.cfg) targets an ATmega2560. Its pin assignments and build target are incompatible with this SKR 2.
- Use the [printer profile](../../docs/printer-profile.md) and live Marlin reports for travel, calibration and probe settings. Preserve the existing fan output limit until the hardware is verified.

This checkout contains upstream source and examples only. A working SV01 configuration and a verified firmware build are still pending.
