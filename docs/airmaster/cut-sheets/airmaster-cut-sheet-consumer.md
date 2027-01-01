<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# Your Unico air handlers, on your phone

> Finally, an easy way to see and tune your Unico air handlers from your phone, with options to join your other systems, up to full house automation.

Cut sheet for homeowners. Draft for review.

![AirMaster Rev D.1 in its black case](airmaster-d1-black.png)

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

| Feature | Benefit |
|---|---|
| Live page for each air handler | Know that a room's system is running and delivering, without opening the air handler. |
| Readings at every step | See where a problem starts: no call from the thermostat, a call with no airflow, or airflow with no heat in the coil. |
| Return air temperature | Find problems with your room's air flow. Return air far warmer than the thermostat reading means heat is collecting at the ceiling. |
| Airflow set from a phone | Your installer tunes each room for comfort and quiet, and can put the original settings back in one step. |
| Served from the box | Your data stays in your house. The box sends nothing to a company. |
| No account | You pay no subscription, and the page goes on your phone's home screen like an app. |

## Who watches it

You choose who monitors the system.

| Choice | What you get |
|---|---|
| Your installer | Your installer watches the readings and calls you when something looks wrong. You do nothing. |
| You | You open the page, or Home Assistant, whenever you like. Nothing leaves the house. |
| Both | You and your installer see the same readings, so a service call starts from the facts. |

Installer monitoring runs over a secure connection into your network that you approve and can end.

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
3. The page works on your home network. Viewing it away from home, by you or your installer, needs a secure connection that you or an integrator set up.
