# Marlin diagnostics · 31 December 2026

## Installed hardware

| Component | Evidence and limits |
|---|---|
| BIGTREETECH SKR 2 | The MCU reads `STM32F407VGT6`. The HY1904 marking on the driver protection MOSFET Q1 supports the Rev B identification in Marlin. See the [board schematic](https://github.com/bigtreetech/SKR-2/blob/master/Hardware/BIGTREETECH%20SKR%202-SCH.pdf) and [revision guide](https://3dwork.io/en/skr-2-failure-rev-a/). |
| Board connections | USB Type B, power jumper on VDD, microSD extension and both display ribbons fitted. |
| Motion | Four BTT TMC2209 V1.2 modules in X, Y, Z and E0. Both Z motor sockets share one driver. E1 is empty. |
| Probe | Dedicated BLTouch connections populated. Marlin uses PE5 for control and PE4 for sensing. The Z-STOP socket is empty. |
| Heating | TB and TH0 populated, TH1 empty. The external bed switch matches a FYSETC MiniMOS. Neither heater was energized during diagnostics. |
| Cooling | FAN0, FAN3 and FAN4 populated. FAN1 and FAN2 empty. See the [fan measurements and wiring assumptions](printer-profile.md#fan-measurements-under-marlin-v44). |

## Initial USB checks

The initial 115200 baud session queried status only. The raw capture stays local. `M122 S0` requested one driver report with periodic reporting off. Subsequent stationary tests operated the probe and part fan without homing or saving settings.

- `M115`, `M503` and `M119` matched the [29 December transcript](../backups/marlin-v4.4/2026-12-29/serial.txt) after identifier removal and whitespace normalization. Mesh slot 0 was active. Mesh contents were not reread.
- No SD print was active. Nozzle and bed readings were 25.47–25.80 °C and 25.74–25.88 °C respectively, with zero targets and outputs.
- X, Y, Z and E0 all passed UART tests while disabled. Each reported 800 mA configured, 795 mA RMS from driver settings, 16 microsteps, interpolation and StealthChop enabled. No thermal warnings. This tests communication at idle, not operation under load.
- X/Y were open. Both Z inputs reported triggered. The tests below distinguish the active probe input from the unused Z-STOP.

## X and Y manual switch test

On 31 December 2026, two manual press-and-release cycles per axis produced the expected independent transitions in `M119`. The table shows the second run. Each row was observed in at least two consecutive replies.

| Action | X_MIN (PC1) | Y_MIN (PC3) |
|---|---|---|
| Both released | open | open |
| Press X | TRIGGERED | open |
| Release X | open | open |
| Press Y | open | TRIGGERED |
| Release Y | open | open |

Both inputs passed under Marlin. This stationary check did not test carriage contact, motor direction or homing. Repeat with `QUERY_ENDSTOPS` after installing Klipper and before homing.

## BLTouch deployment and stow

The owner reported a retracted pin and steady red LED before the test. With heaters off and axes stationary, `M119` reported `z_probe: TRIGGERED` initially, `open` twice after `M280 P0 S10`, and `TRIGGERED` after `M280 P0 S90`. The owner confirmed full extension with the red LED off and retraction with the LED steady red.

## BLTouch manual trigger test

With the nozzle at 25.77 °C, the bed at 25.57 °C and both heater targets at zero, Marlin accepted deploy (`M280 P0 S10`) and touch-switch mode (`M280 P0 S60`). The probe input initially read `open`. After the manual trigger prompt, the first `TRIGGERED` reading arrived 41.2 seconds into monitoring. A second reading confirmed it before the stow command. Marlin accepted `M280 P0 S90` and the input remained triggered. X/Y stayed open and the unused Z-STOP remained triggered in these readings.

The owner confirmed that touching the pin caused it to retract and the LED returned to steady red without flashing. This stationary test verified the probe signal transition. No axis moved. Z motion stopping and homing remain untested.

## Part-cooling fan response

The percentages below are requested speeds. The output column is the Marlin planner value passed to `analogWrite`, calculated as `floor((S - 1) × 128 / 254)` for positive S. It is not a measurement of voltage, RPM or airflow.

| Request | M106 S | Output / 255 |
|---|---:|---:|
| 100% | 255 | 128 |
| 50% | 128 | 64 |
| 40% | 102 | 50 |
| 30% | 77 | 38 |
| 20% | 51 | 25 |
| 15% | 38 | 18 |
| 10% | 26 | 12 |

During the descending test (100%, 50%, 10%, seven seconds each), the owner observed the part fan slowing down and still spinning at 10% with a slight electrical buzz. It stopped fully after `M107 P0`. The hotend fan stayed steady throughout.

The fan started on separate five-second commands at 10%, 15% and 20%, with eight seconds off between commands. Buzzing was audible at all three settings and progressively quieter toward 20%. The source of the noise was not isolated.

Two more starts from rest at 10% succeeded (three of three overall). This was the lowest request tested. During a subsequent 30% → 40% → 50% ramp, airflow and fan noise masked the buzz at 30%. The owner confirmed a full stop at the end. Marlin acknowledged the final `M107 P0` and both heater targets remained zero.

Repeat the three 10% starts and zero-speed stop under Klipper before choosing a cutoff or startup boost. The audible transition at 30% is subjective and does not establish a minimum usable speed.

## FAN0 frequency

The [archived v4.4 binary](../firmware/marlin/v4.4/firmware.bin) requests **1,000 Hz** on PB7. This is a firmware finding, not a scope measurement. The live build identity matches, but the installed flash was not read back.

The [planner](../firmware/marlin/v4.4/Marlin/src/module/planner.cpp#L1260) scales nonzero commands from 1–255 to 0–128 and calls `analogWrite`. The [board variant](../firmware/marlin/v4.4/buildroot/share/PlatformIO/variants/MARLIN_F4x7Vx/PeripheralPins.c#L155) maps PB7 to TIM4 channel 2.

Reproduction notes for the SHA-256 recorded in the [printer profile](printer-profile.md), using Thumb disassembly and file offsets relative to flash address `0x08008000`:

1. At `0x26890–0x268A8` the planner scales to 128 and passes pin 23 (PB7) to `0x39CC`. The PWM map entry at `0x34A24` selects TIM4.
2. At `0x3A7E–0x3A8C` the PWM path loads the frequency from RAM address `0x2000019C` and branches to `0x8EC0`. Startup copies initialized data from `0x08042178` to `0x20000000`, so file offset `0x3A314` holds that initial value, little-endian `E8 03 00 00` (1000).
3. At `0x8F2C` the timer setup receives this value in frequency mode. At `0x1758` it divides the timer clock by that value before setting the prescaler and reload.

For initial Klipper testing, use PB7 with hardware PWM and a 1 ms period. The [pinned STM32F4 driver](../firmware/klipper/upstream/src/stm32/hard_pwm.c#L161) supports PB7. Reserve TIM4 for compatible PWM periods. Preserve the existing fan limit and test actual fan response before printing.

```ini
[fan]
pin: PB7
hardware_pwm: True
cycle_time: 0.001
max_power: 0.502
kick_start_time: 0.0
```
