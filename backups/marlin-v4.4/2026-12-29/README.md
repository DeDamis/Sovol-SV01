# SV01 Marlin backup · 29 December 2026

Captured via USB at 115200 baud on a Raspberry Pi. [Serial transcript](serial.txt) contains the first six queries. [Mesh export](mesh-export.txt) contains the second session. Lines starting with `>>>` mark requests. Device identifiers, blank lines and trailing whitespace are omitted. No settings were saved, reset or reloaded.

## What changed from the source defaults

The [source and binary](../../../firmware/marlin/v4.4/) at commit `c0c880bf0b2196e33d924472156f5a52edcb8531` are the recovery baseline. The live M115 identity matches Marlin 2.0.9 built Jul 11 2021 at 19:03:47, SOVOL SV01, one extruder, 290 × 250 × 310 mm. This identifies the build without verifying the bytes on the board. The repository firmware.bin SHA-256 is `7d931356dd9fa43797c00d4754e3adfc1d281de1e169657b6281b4b2406b0b78`.

| Setting | Compiled default | Active on printer |
|---|---|---|
| M203 max feedrate X/Y/Z/E (mm/s) | 150 / 150 / 5 / 25 | 300 / 200 / 12 / 120 |
| M201 max acceleration X/Y/Z/E (mm/s²) | 1000 / 1000 / 100 / 10000 | 1000 / 1000 / 500 / 5000 |
| M204 print/retract/travel (mm/s²) | 500 / 500 / 1000 | 1250 / 1250 / 1250 |
| M301 hotend P/I/D | 20.20 / 1.27 / 80.57 | 20.6380 / 1.3062 / 81.5201 |
| M851 probe X/Y/Z (mm) | −33.5 / −3.5 / 0 | −33.5 / −3.5 / **−2.3000** |

Both M503 reports agree. These are active values. EEPROM and previous G-code can both affect them. Their source and persistence across power cycles are unknown. Recalibrate Z and reassess motion limits for Klipper.

The following match the [printer profile](../../../docs/printer-profile.md) and source defaults.

- G21, M149, M200 — millimeters, Celsius, volumetric extrusion off, 1.75 mm filament.
- M92, M205, M206 — 80/80/400/415 steps per mm, 20000 µs minimum segment time, zero minimum feedrates, 0.013 mm junction deviation and zero home offsets.
- M145 — 210/60 °C and 240/85 °C presets, both with fan off.
- M906, M569 — 800 mA and StealthChop on all four drivers.
- M603 — load 0 mm, unload 100 mm.

## Mesh and sensor observations

UBL v1.01 was enabled with a valid 10 × 10 mesh, slot 0 selected and 10 mm fade. The [UBL export routine](../../../firmware/marlin/v4.4/Marlin/src/feature/bedlevel/ubl/ubl_G29.cpp) treats G29 S-1 as a report. The G29 I999 and M421 lines in its response were output only. All 100 unique points agree with both M420 V maps at display precision. Values range from −0.0225 to +0.0583 mm. The reports cannot distinguish measured points from filled or manually edited ones.

M27 reported no SD print. M105 reported nozzle 25.92 °C and bed 25.75 °C, both targets and outputs zero. M119 reported X/Y open and **z_min and z_probe TRIGGERED**. Probe position and switch actuation were unobserved. Verify the wiring and input transitions before homing.

## Recovery on this same machine and firmware

1. Compare fresh M115, M503 and M420 V reports first. Preserve any newer calibration. Use the original build and unchanged hardware only.
2. Review [restore.txt](restore.txt) before sending individual commands from a console. It is an untested recovery aid. It disables leveling, applies the reported settings and assigns all 100 points by index. Stop on any error. Check the first M420 V map before enabling leveling.
3. Compare the final reports with the capture. The commands do not select a storage slot or save EEPROM. Only if intentionally replacing slot 0 after verification, use `G29 S0` to store the mesh there and `M500` to persist settings. Verify again after restart.

This backup covers reported settings and the active mesh to four decimal places. It omits unreported EEPROM contents and other mesh slots. The printer reported capacity for eight slots. No restore was executed.
