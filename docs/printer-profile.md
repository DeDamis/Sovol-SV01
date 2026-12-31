# Sovol SV01 · SKR 2 · v4.4

Use [Marlin v4.4](../firmware/marlin/v4.4/) at [c0c880b](https://github.com/DeDamis/Sovol-SV01/commit/c0c880bf0b2196e33d924472156f5a52edcb8531) as the working baseline. The owner reports **v4.4** on startup. The [boot graphic](../firmware/marlin/v4.4/Marlin/_Bootscreen.h) reads v4.4 and matches the bitmap in the committed binary byte for byte. The live firmware identity and build timestamp match. The two other board directories are archives.

**These are firmware defaults.** Flash-backed EEPROM can override them, and print G-code can change active settings. Keep live observations separate from this baseline.

## Machine and build

| Item | Configuration |
|---|---|
| Firmware | Marlin 2.0.9, custom release v4.4, machine name `SOVOL SV01` |
| Board | BigTreeTech SKR 2 Rev B, `BOARD_BTT_SKR_V2_0_REV_B`, PlatformIO `BIGTREE_SKR_2` |
| Display | RepRapDiscount Full Graphic Smart Controller, 128×64, English, encoder |
| Connections | Serial 1 at 115200 baud and USB serial (`-1`). Onboard SD with card detection disabled in v4.4 |
| Geometry | Cartesian, origin at minimum X/Y. X 0–290, Y 0–250, Z 0–310 mm. Software limits enabled at both ends |
| Toolhead | One extruder, nominal 1.75 mm filament. G26 assumes a 0.4 mm nozzle. Confirm the fitted nozzle before slicing |
| Drivers | TMC2209 UART on X, Y, Z and E0, each 800 mA RMS, 16 microsteps, interpolation and StealthChop enabled. One Z driver, no independent Z alignment |

## Motion defaults

| Axis | Steps/mm (`M92`) | Max mm/s (`M203`) | Max mm/s² (`M201`) | Direction inverted |
|---|---:|---:|---:|---|
| X | 80 | 150 | 1000 | Yes |
| Y | 80 | 150 | 1000 | Yes |
| Z | 400 | 5 | 100 | No |
| E0 | 415 | 25 | 10000 | No |

- `M204` print 500, retract 500, travel 1000 mm/s². S-curve acceleration and 0.013 mm junction deviation. Classic jerk disabled.
- Home XYZ toward minimum at 50, 50 and 4 mm/s respectively. X/Y use physical endstop inputs. Z homes with the BLTouch centered at X145 Y125. Default stepper inactivity timeout is 120 s.
- Use Marlin G-code and slicer-generated extrusion moves for retraction. Firmware retraction and Linear Advance are disabled. The conditional K value of 0.22 is inactive. Arc support and `M600` filament change are enabled. Runout sensing is disabled.

## BLTouch and Unified Bed Leveling

- Dedicated probe input PE4, servo PE5, 5 V mode selected in configuration. The [stationary tests](marlin-diagnostics.md#bltouch-manual-trigger-test) verified deployment and contact detection under Marlin. The electrical output voltage was not measured.
- Default `M851` offset from nozzle to probe is **X −33.5, Y −3.5, Z 0 mm**. Capture the calibrated Z offset before changing firmware. Z babystepping updates the probe offset.
- Three probes per point, fans paused during probing, 10 mm probing margin. XY probing travel 133 mm/s, fast/slow Z 4/2 mm/s.
- UBL uses a **10 × 10** mesh with 1 mm inset and 10 mm fade height. `G28` restores the previous leveling state. If leveling was off, homing leaves it off. Check the active slot and mesh before choosing start G-code.
- **Only 56 of 100 nodes are directly probeable at the defaults.** The mesh spans X1–289 and Y1–249. With nozzle travel, probe offset and margin applied, probe reach is X10–256.5 and Y10–240. That includes 7 columns (X33–225, step 32) and 8 rows. The next column at X257 misses by 0.5 mm. Inspect the remaining 44 points for missing or manually filled values. A complete map alone cannot establish how each point was obtained.

## Heating and cooling

| Setting | Hotend | Bed |
|---|---|---|
| Sensor | Marlin type 1 | Marlin type 1 |
| Control | PID P20.20 / I1.27 / D80.57 | Bang-bang |
| Configured min / max thresholds | 5 / 275 °C | 5 / 130 °C |
| Target ceiling after overshoot allowance | 260 °C | 120 °C |
| LCD PLA preheat | 210 °C | 60 °C |
| LCD PETG preheat | 240 °C | 85 °C |

These are firmware limits and menu presets. The installed hotend, heat break and bed ratings are unverified. Thermal protection is enabled for both heaters. Cold extrusion threshold is 170 °C, with a 200 mm single-extrusion limit. Hotend idle protection has a 180 °C trigger, 10-minute timeout and zero targets for both heaters.

One part-cooling channel on PB7 scales full `M106 S255` to **128/255 PWM**. Keep the slicer's normal 0–100% range to avoid applying the reduction twice. Both preheat presets request zero fan. No dedicated E0 auto-fan pin or controller fan is configured. Verify actual fan wiring before changing these settings.

### Fan measurements under Marlin v4.4

The owner identified both fans as [Noctua NF-A4x20 FLX](https://www.noctua.at/en/products/nf-a4x20-flx/specifications) units rated for 12 V. On 31 December 2026 the owner measured a steady **11.8 V** at the hotend fan feed downstream of FAN4. The part-cooling readings below were taken near the capacitor on the fan side.

| LCD fan request | Approximate PB7 duty from Marlin scaling | Part-cooling meter reading |
|---|---:|---:|
| 10% | 5% | ~8 V |
| 50% | 25% | ~10.5 V |
| 100% | 50% | 11.4 V |

The readings support a stepped-down supply from FAN3 with FAN0 switching the part-cooling return. The [31 December diagnostics and binary analysis](marlin-diagnostics.md) establish **1 kHz hardware PWM** on PB7 in the archived firmware. The precise wiring, peak voltage, live waveform and fan RPM remain unverified. These readings cannot establish a safe higher duty limit.

Under Marlin the part fan started from rest three times out of three at 10%, the lowest request tested, and stopped fully at zero. Buzzing decreased from 10% to 20% and was masked by airflow at 30%. The hotend fan stayed steady during the descending test.

For initial Klipper testing, preserve the 1 ms hardware PWM period, 128/255 ceiling (`max_power: 0.502`) and disabled startup boost (`kick_start_time: 0.0`). Repeat the start, speed and stop checks before printing.

## Live verification record

[29 December 2026 backup and comparison](../backups/marlin-v4.4/2026-12-29/README.md) includes the active settings and all 100 UBL points. The live Z offset was **−2.300 mm**. Feedrate limits, acceleration and hotend PID also differed from defaults. Both Z inputs reported triggered. Verify their behavior before homing.

| Command | What to compare |
|---|---|
| `M115` | Committed binary reports `Marlin 2.0.9 (Jul 11 2021 19:03:47)`, `SOVOL SV01`, one extruder |
| `M503` | Active motion settings, home offsets, probe offset (`M851`), PID, driver currents and leveling settings |
| `M420 V` | UBL map, validity, storage slot, enabled state and fade height |

Capture these before resetting or saving anything. `M502` replaces active settings with defaults and `M500` can also overwrite the selected UBL slot. Separately confirm nozzle diameter, extruder and hotend models, physical travel clearances, fan wiring and slicer start G-code.

## Source references

- [Main configuration](../firmware/marlin/v4.4/Marlin/Configuration.h), [advanced configuration](../firmware/marlin/v4.4/Marlin/Configuration_adv.h), [build environment](../firmware/marlin/v4.4/platformio.ini) and [board pins](../firmware/marlin/v4.4/Marlin/src/pins/stm32f4/pins_BTT_SKR_V2_0_common.h)
- [Probe reach](../firmware/marlin/v4.4/Marlin/src/module/probe.h), [mesh bounds](../firmware/marlin/v4.4/Marlin/src/inc/Conditionals_post.h), [fan scaling](../firmware/marlin/v4.4/Marlin/src/module/planner.cpp) and [settings storage](../firmware/marlin/v4.4/Marlin/src/module/settings.cpp)
- [firmware.bin](../firmware/marlin/v4.4/firmware.bin) SHA-256 `7d931356dd9fa43797c00d4754e3adfc1d281de1e169657b6281b4b2406b0b78`
