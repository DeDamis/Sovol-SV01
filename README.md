# Sovol SV01

Firmware, calibration and hardware notes for a modified Sovol SV01 with a BigTreeTech SKR 2, TMC2209 drivers, BLTouch and a 12864 display.

**Current firmware — Marlin v4.4.** This printer runs a custom build of Marlin 2.0.9. The Raspberry Pi can read the board over USB. The Klipper MCU configuration passed a test build. Printer configuration, flashing and hardware commissioning are pending.

## Start here

| Goal | Files |
|---|---|
| Check hardware, travel and probe geometry | [Printer profile](docs/printer-profile.md) |
| Review board identification, stationary tests and fan PWM | [Marlin diagnostics](docs/marlin-diagnostics.md) |
| Recover standalone printing | [Marlin source and binary](firmware/marlin/v4.4/) and [settings and mesh recovery](backups/marlin-v4.4/2026-12-29/README.md) |
| Prepare Klipper | [Pinned source and build notes](firmware/klipper/README.md) |
| Maintain the Raspberry Pi | [Maintenance and backup guide](docs/maintenance.md) |
| Access Mainsail | [Network policy](docs/network.md) and [HTTPS sign-in service](raspberry-pi/session/README.md) |
| Review earlier board builds | [Archived configurations](archive/) |

The [original wiring photo](hardware/images/bltouch-wiring.jpg) is historical. Check the installed board and probe wiring before using any pin assignments. The stock SV01 Klipper example targets a different controller.

## Recovery milestones

- [marlin-v4.4](https://github.com/DeDamis/Sovol-SV01/tree/marlin-v4.4) preserves the original SKR 2 build and directory layout.
- [marlin-v4.4-snapshot](https://github.com/DeDamis/Sovol-SV01/tree/marlin-v4.4-snapshot) adds the active settings and all 100 UBL mesh points. The compiled defaults differ from the captured motion limits, hotend PID and Z offset.

The snapshot is specific to this machine. Check both Z inputs before homing. The recovery commands have not been tested on hardware.

## Development

Clone with the upstream Klipper checkout included.

```sh
git clone --recurse-submodules https://github.com/DeDamis/Sovol-SV01.git
```

Use short-lived branches for changes to either firmware. Keep the v4.4 recovery build intact. A future standalone Marlin port belongs in its own directory under [firmware/marlin](firmware/marlin/).

This repository is public. Keep credentials, raw serial captures, network details, device identifiers, Pi snapshots and personal photos outside Git. Review staged files before publishing. See the [change log](CHANGELOG.md) for milestones.

## Credits

The original Marlin configuration drew on [thr33thirteen](https://github.com/thr33thirteen/SV01-skr-e3-mini-1.2), [prahjister](https://github.com/prahjister/BIGTREETECH-SKR-mini-E3) and [CopterTec](https://github.com/CopterTec/Marlin-Sovol_SV01). See the [project license](LICENSE) and the license in the [upstream Klipper repository](https://github.com/Klipper3d/klipper).
