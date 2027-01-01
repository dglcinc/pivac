<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# AirMaster for the homeowner

Cut sheet for homeowners. Draft for review.

![AirMaster in its case](../rev-d/air-handler-pico-revd-case-closed-top.png)

AirMaster shows what each Unico air handler in your house is doing, on your phone. It is a small box at the air handler that your installer plugs in. It uses your home WiFi and needs no account.

## What you see

| On the page | Meaning |
|---|---|
| Heating, cooling or idle | What the thermostat is asking for |
| Airflow | Air the blower is moving, in CFM |
| Supply and return air | Air leaving and entering the unit |
| Coil water | Water entering and leaving the coil |
| ΔT | How much the coil warms or cools the air |
| A tile per air handler | The whole house on one page |

## Why have one

1. You can see that a room's system is running and delivering heat or cooling, without opening the air handler.
2. Your installer can set airflow for comfort and quiet from a phone, and can put the original settings back in one step.
3. When something is wrong, the readings show where: no call from the thermostat, a call with no airflow, or airflow with no heat in the coil.
4. Your data stays in your house. The box serves its own page and sends nothing to a company.
5. You pay no subscription.
6. You add the page to your phone's home screen like an app.

## With Home Assistant

Home Assistant is free home-automation software that runs on a small computer in the house. It finds each AirMaster by itself and adds:

1. History and charts of every reading.
2. Alerts, such as a heat call with no heat in the coil.
3. Automations, such as a ceiling fan that speeds up when the heat comes on.

Other software can read the units through a documented interface, for a custom system that also covers the boiler, heat pump and energy use.

## Specifications

| Item | Value |
|---|---|
| Works with | Unico air handlers with the S.M.A.R.T. Control Board |
| Power | From the air handler, about 0.5 W |
| Connection | Home WiFi, 2.4 GHz |
| Size | 71 × 62 × 22 mm |
| Setup | Scan the label with a phone |
| Updates | Over WiFi |
| Account | None |

## Good to know

1. The box shows live readings. History and alerts need Home Assistant or similar software.
2. Changing a setting needs the password on the unit's label, or one you choose.
3. The page works on your home network. Viewing it away from home needs a secure connection that you or an integrator set up.
