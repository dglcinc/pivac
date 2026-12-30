<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# Great room ceiling fan and the air handler

The Haiku ceiling fan raises the great room coil's output 16 to 18 % per running hour, cuts the zone's night heat demand about 6 %, and cuts `W1` duty by 0.165. The saving does not depend on outdoor temperature across 29 to 48 °F. Humidity matters only by day, as a marker of cloud.

The record runs from 2026-11-23 to 2026-12-29: 27 days without the fan and 10 days with it, of which 9 nights are usable. `docs/data/great-room-fan/fan-analysis.py` pulls the data and prints every figure here.

## 1. Results

### 1.1 Steady heating calls

A steady interval is five whole minutes of `W1` that follow five whole minutes of `W1`, at the stored 400 CFM, with no `W2`.

| | No fan | Held at 2 | Automated |
|---|---|---|---|
| Intervals, chiller water | 2,169 | 163 | 368 |
| Intervals, boiler water | 898 | 73 | 124 |
| Return minus thermostat, chiller | 7.8 °F | 5.1 °F | 3.3 °F |
| Return minus thermostat, boiler | 11.4 °F | 9.1 °F | 4.6 °F |
| Coil effectiveness | 0.85–0.86 | 0.85–0.86 | 0.86–0.87 |
| Output per °F, chiller | 294 BTU/h | 319 BTU/h | 340 BTU/h |
| Output per °F, boiler | 291 BTU/h | 314 BTU/h | 344 BTU/h |
| Output, chiller water | 11.3 kBTU/h | 12.1 kBTU/h | 13.2 kBTU/h |
| Coil water ΔT, chiller | 6.1 °F | 6.5 °F | 6.9 °F |
| Mean fan speed, chiller | | 2.0 | 2.8 |
| Mean fan speed, boiler | | 2.0 | 3.2 |

1. Return minus thermostat is the return air bead, at the peak of the vault, less the thermostat on the wall. It measures stratification.
2. Output per °F is air-side heat divided by coil supply water minus the thermostat. It compares periods whose water temperatures differ.
3. The coil is unchanged: effectiveness holds at 0.86. The gain comes from cooler air reaching the return.
4. The water pair confirms the gain. Coil water ΔT rose 12 % on chiller water with the supply 0.5 °F lower.
5. Held at 2 covers 2026-12-24 12:00 to 12-27 10:00, when the automation's return-air entity was unavailable and the fan sat at speed 2. Automated is the rest of the fan period.
6. Chiller water is coil supply at or below 118 °F; boiler water is above it.

### 1.2 Fan speed

| Water | Speed | Intervals | Return minus thermostat |
|---|---|---|---|
| Chiller | 2 | 221 | 4.7 °F |
| Chiller | 3 | 310 | 3.2 °F |
| Boiler | 2 | 73 | 9.1 °F |
| Boiler | 3 | 104 | 4.6 °F |
| Boiler | 4 | 20 | 5.0 °F |

Speed 2 is enough on chiller water. On boiler water speed 2 leaves most of the stratification in place and speed 3 removes it. Speed 4 shows no further gain on 20 intervals. The fan chooses its speed from the stratification, so these averages carry that bias.

### 1.3 Night heat demand and duty

Each night is 22:00 to 07:00. Heat is regressed on the thermostat minus the outdoor temperature. Nights with a setback recovery or a difference under 20 °F are left out, which leaves 32.

| Model | Term | Value |
|---|---|---|
| Heat, all nights | per °F | 416 ± 22 BTU/h |
| Heat, all nights | fan | −810 ± 260 BTU/h |
| Heat, split | automated | −620 ± 300 BTU/h |
| Heat, split | held at 2 | −1,175 ± 390 BTU/h |
| Heat, chiller nights | fan | −1,100 ± 300 BTU/h |
| Heat, boiler nights | fan | −200 ± 1,000 BTU/h |
| Duty, split | automated | −0.165 ± 0.023 |
| Duty, split | held at 2 | −0.164 ± 0.030 |
| Duty | per °F | 0.036 ± 0.002 |
| Duty | boiler water | −0.35 ± 0.04 |

1. Mean night heat is 10,100 BTU/h, so the automated nights save 6 % and all fan nights together 8 %.
2. The held-at-2 nights are three. Their saving differs from the automated nights' by 560 ± 450 BTU/h, which three nights cannot separate from chance. One of them, 12-24, was mild at 48 °F outside.
3. Six boiler nights, three of them with the fan, resolve nothing about demand on boiler water.

Night duty on chiller water, by thermostat minus outdoor temperature:

| Difference | No fan | Fan |
|---|---|---|
| 25 to 30 °F | 0.67 | 0.53 |
| 30 to 35 °F | 0.87 | 0.70 |
| 35 to 40 °F | 0.99 | 0.76 |

Without the fan the room reached full duty on chiller water near 36 °F outside. The fan's duty line reaches 1.0 near 31 °F outside. That figure is an extrapolation: the coldest chiller-only fan hours were near 35 °F.

### 1.4 Call length

Calls on chiller water, median minutes, from 5-minute means:

| Outdoor | No fan | Fan |
|---|---|---|
| 35 to 40 °F | 60 | 20 |
| 40 to 45 °F | 30 | 15 |
| 45 to 55 °F | 15 | 10 |

The gaps between calls keep their median of 10 to 15 minutes. The blower starts about twice as often.

### 1.5 Outdoor temperature and humidity

1. **Outdoor temperature.** The fan's saving changes by 52 ± 47 BTU/h per °F of indoor minus outdoor difference, indistinguishable from zero.
2. **Outdoor humidity at night.** It adds 23 ± 14 BTU/h per point of relative humidity, not significant.
3. **Outdoor humidity by day.** From 09:00 to 16:00 it adds 136 ± 37 BTU/h per point. A day at 100 % needs about 4,000 BTU/h more than a day at 70 %. Damp days are overcast, so this is sun through the glass.
4. **The fan by day.** Daytime scatter is 2,600 BTU/h and the fan term is 40 ± 1,050 BTU/h, so the daytime effect cannot be measured.
5. **Indoor humidity.** It ranged 24 to 53 % and rises in mild weather, so its night coefficient is confounded with the temperature difference. A dry heating coil gives it no path to the result.

## 2. Method

1. **Data.** Fourteen InfluxDB measurements at 5-minute means from 2026-11-23, fetched one at a time: the air handler's four temperatures, `call.w1`, `call.w2` and `fan.airflow`; the fan's speed; the great room thermostat's temperature, heat setpoint and humidity; the outdoor temperature and humidity from RedLink; and `BLR`. Temperatures are stored in kelvin, the heat setpoint in °F.
2. **Heat.** Air-side heat is 1.08 × CFM × (supply air − return air), counted only while `W1` is on. CFM is the SCB's reported airflow.
3. **Periods.** No fan is 11-23 to 12-19 21:45, when the fan's record starts. Supply water rose about 14 °F on 12-16, so every comparison of output is per °F of water above the room.
4. **Heat source.** A night counts as a chiller night with `BLR` on under 10 % of it and a boiler night over 70 %.
5. **Regressions.** Ordinary least squares on the nightly or daily means, with the standard error after each coefficient.

## 3. Limits

1. Nine fan nights, six of them automated.
2. The balance point moved from 40 to 35 °F on 2026-12-24, which changed the mix of chiller and boiler water. The duty model carries a `BLR` term for it.
3. The setpoint was 74 °F for most of the no-fan period and 73 °F throughout the fan period. The temperature difference uses the thermostat reading, which follows the setpoint.
4. The figures cover the great room air handler. Heat that moved to or from the kitchen zone is unseen.
5. The return bead reads true only while the blower runs, so every figure that uses it comes from a call.
6. Fan power and blower power are unmeasured.

## 4. Next

1. More boiler nights with the automation working, to settle the demand saving on boiler water and whether speed 4 adds anything to speed 3.
2. Chiller-only nights at 31 to 35 °F outside, to test the extrapolated limit.
3. Starting the fan at speed 3 when `BLR` is on is the one automation change the speed table suggests. It waits on item 1.

Run the script again with a later end date to extend every table:

```bash
cd ~/github/pivac
d=$(mktemp -d)
python3 docs/data/great-room-fan/fan-analysis.py pull "$d" --host pi@10.0.0.82
uv run --no-project --with pandas python docs/data/great-room-fan/fan-analysis.py report "$d"
```
