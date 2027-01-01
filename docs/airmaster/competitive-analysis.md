<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# AirMaster, pivac and the data platform: competing offerings

Read on 2026-12-31, with prices, software and the patent and name searches added on 2027-01-01. The question is what a high-end installer, or Unico, could buy today that does what these three do.

| Piece | What it does |
|---|---|
| AirMaster | Reads and sets one Unico air handler's control board, measures coil water and air, serves a local page and open interfaces |
| pivac | Collects the whole plant: pipe temperatures, zone calls, heat pump over Modbus, boiler, thermostats, energy, water |
| Data platform | Signal K, InfluxDB and Grafana for history and alerts; Home Assistant for dashboards and automations |

## Findings

1. No product found reads or sets a Unico control board other than Unico's own ECMConfig, a Windows program on a USB cable.
2. No product found reports water ΔT and air ΔT per coil for a hydronic fan coil or a small-duct air handler.
3. Trane, Carrier, Lennox, Daikin and Mitsubishi give their dealers remote diagnostics, each through its own cloud and only on its own communicating equipment. A Unico air handler takes 24 V thermostat calls, so none applies to it.
4. Plant monitoring exists in parts. tekmar and HBX cover their own controls, boiler makers cover their own boilers, and OpenEnergyMonitor covers one heat pump. None found covers a mixed plant in one data model.
5. The data platform has the most substitutes. Home Assistant, Loxone or a building automation system can log and alert. None supplies the air handler or coil data; each needs field sensors and custom work.
6. The makers' services run in the maker's cloud and work only with that maker's equipment. Several charge for remote access, and several have changed their terms after the sale (section 9).
7. This system has no licence and no subscription. Its cost is hardware and the skill to set it up (sections 7 and 8).

## How each fact was checked

| Mark | Meaning |
|---|---|
| A | The maker's page or document was read |
| B | From a search result's summary only |
| C | Not confirmed |

Prices are in section 7. "n/p" means no page published the figure.

## 1. Unico and SpacePak

| Maker | Product | Does | Interface | Mark |
|---|---|---|---|---|
| Unico | S.M.A.R.T. Control Board | Runs the blower from the calls | None published | A |
| Unico | ECMConfig | Sets airflow, shows CFM and speed | Windows PC on USB | A |
| Unico | UnicoSales app | Sales tool | None | B |
| SpacePak | SSIC | Stages chiller and boiler from air handlers | Not confirmed | B |
| SpacePak | Solstice CC32 WiFi | Heat pump module | Cloud, Modbus | B |

1. ECMConfig: bulletin 30-039.008 (© 2025) says the control box comes with ECMConfig and a USB cable for a computer running Windows 7 or 10, and that a Mac can sometimes use a Windows emulator. The same page lists the models that carry the board: blower modules M1218, M2430, M3036, M3642 and M4860, and vertical fan coils V2430, V3036 and V3642.
2. Unico: a search found no Unico WiFi module, monitoring app or dealer diagnostics.
3. SpacePak: its home page lists no app or monitoring for its air handlers.

## 2. Equipment makers' dealer diagnostics

All are cloud services for the maker's own communicating equipment, opened by the homeowner to the dealer. No page found publishes an interface for other software.

| Maker | Product | Dealer gets | Mark |
|---|---|---|---|
| Trane | Diagnostics, Dealer Remote Access | Performance data, alerts | B |
| Carrier | InteliSense | Fault codes, history | A |
| Lennox | LennoxPros dashboard (S40) | Diagnostics, remote setup | B |
| Daikin | One Cloud Services | View or adjust, time-limited | B |
| Mitsubishi | kumo connect | Service requests, alerts | B |
| Bosch | BCC100 app | Homeowner control only | B |

## 3. Monitoring sold to contractors

| Maker | Product | Measures | Status | Mark |
|---|---|---|---|---|
| Resideo | Pro-IQ with ElitePRO | System performance, alerts | Active | B |
| SmartAC.com | Sensor kit | Temperature, pressure, airflow | Active | A |
| Alert Labs (Watsco) | AlertAQ, Sentree | Central A/C health | Sentree unconfirmed | A |
| Copeland | Sensi Predict | Furnace and A/C sensors | Apparently discontinued | B |
| ecobee | Contractor alerts | Thermostat alerts | Active | B |
| measureQuick | App with field probes | Commissioning readings | Active | B |

1. All are cloud subscriptions sold through the contractor.
2. They target refrigerant split systems. None found measures water-side temperatures.
3. measureQuick: it is a technician's tool for a visit, with no permanent sensors of its own found.

## 4. Hydronic and heat pump plant monitoring

| Maker | Product | Covers | Interface | Mark |
|---|---|---|---|---|
| tekmar (Watts) | Gateway 486 | 96 thermostats, boiler, pumps | App, CSV export | A |
| tekmar | 284 boiler control | Boiler plant | BACnet IP, Modbus | B |
| HBX | ThermoLinx, BTU sensor | Controls, flow and ΔT | App, BACnet, Modbus | B |
| Taco | iWorX, 0018e app | Controls, pump data | Not confirmed | B |
| Messana | mBox | Radiant zones, dew point | App | B |
| Harvest | Pod | Heat pump with storage | Cloud | B |
| OpenEnergyMonitor | emonHP bundle | Heat meter, electricity, COP | Open source | A |
| Chiltrix | Modbus RTU port | Heat pump registers | Modbus | A |
| Lochinvar | CON·X·US | Boiler status, alerts | Cloud | B |
| Viessmann | ViCare | Boiler, heat pump | Documented API | B |
| Navien | NaviLink | Boiler, water heater | Cloud | B |
| Caleffi, Belimo | Heat meters | Flow, ΔT, BTU | M-Bus, Modbus, BACnet | B |

1. tekmar 486: the page shows boiler temperatures, firing rate, run times and pump status, a year of logged data, and email or text alerts. It states no API, Modbus or BACnet, and no price. It works on a tekmarNet system.
2. OpenEnergyMonitor: the Level 3 bundle is £499.99 before VAT. It covers one heat pump; zone calls, air handlers and a boiler are outside it.
3. Chiltrix: its page says it does not support Modbus programming or training, and it sells no gateway or monitoring product.
4. Viessmann: Home Assistant has an integration for ViCare.
5. Grundfos and Watts Home were not checked.

## 5. Platforms an installer would build on

| Platform | Ready-made for HVAC | Mark |
|---|---|---|
| Control4, Crestron, Savant | Thermostat drivers | B |
| Loxone | M-Bus and Modbus extensions | B |
| Ignition Maker Edition | Modbus, MQTT; no commercial use | A |
| Home Assistant | Modbus built in; no BACnet | B |
| Niagara, Distech, KNX, others | Not researched | C |

1. None gives airflow, coil ΔT or delivered heat per air handler without field sensors, a heat meter per coil or custom code.
2. None can read a Unico control board.
3. Ignition: the free edition's licence bars revenue work, so an installer needs a paid licence.
4. A third-party Control4 driver for tekmar costs about $300.

## 6. Nearest products to AirMaster

| Maker | Product | Does | Overlap | Mark |
|---|---|---|---|---|
| Airzone | Aidoo Pro HUB Fan coil | Controls a fan coil | Partial | A |
| HMS Intesis | AC gateways | Bridges makers' buses | None for Unico | B |
| CoolAutomation | CoolMasterNet | VRF and split gateway | None | B |
| Hobbyists | ESPHome builds | Air ΔT, run state | Partial | B |

1. Airzone: the page lists a cloud REST API, Modbus, BACnet, mDNS and drivers for Control4, Crestron and Savant, and describes the product as for hotels and buildings with fan coil units. It states no airflow, ΔT or heat reporting. It replaces the fan coil's control, where AirMaster reads the control the air handler already has.

## 7. Prices

Prices were read on 2027-01-01. Initial cost is hardware; no maker publishes an installation or programming charge. Operating cost is a subscription or licence renewal.

### This system

| Product | Consumer initial | Consumer operating | Installer initial | Installer operating |
|---|---|---|---|---|
| AirMaster | About $71 in parts per unit | $0; power about $1 a year | None | None |
| pivac, Signal K, InfluxDB, Grafana | A Raspberry Pi and sensors | $0 | None | None |
| Home Assistant | Green $199 | $0, or $65/yr for remote access | None | None |
| WilhelmSK on iPhone or iPad | $19.99 once | $0 | None | None |

1. AirMaster: $71 is the hand-build parts cost in a batch of five. A product's price would add assembly, approvals and margin.
2. pivac: the installer's cost is labour. Section 8 gives the skill it takes.
3. Home Assistant: the $65 a year buys remote access through Home Assistant's cloud. A house with its own secure path in pays nothing.

### Equipment makers' dealer diagnostics

| Product | Consumer initial | Consumer operating | Installer initial | Installer operating | Mark |
|---|---|---|---|---|---|
| Trane Diagnostics | Trane thermostat, n/p | Free; Trane Home $0 to $9.99/mo | n/p | n/p | A |
| Carrier InteliSense | Infinity control $1,013 | n/p | n/p | n/p | A |
| Lennox S40 | $825 | Free | n/p | n/p | A |
| Daikin One Cloud | Daikin One+ $555 to $1,022 | n/p | n/p | n/p | B |
| Mitsubishi Comfort | Adapter $186 | Free app | n/p | n/p | B |

1. Each service needs the maker's own communicating thermostat and equipment, which is the larger cost.
2. No maker publishes what the dealer pays. Daikin and Lennox limit the service to their own dealer networks.
3. Trane Home: adding a lock, a garage door opener or another Z-Wave device moves the account to the $9.99 a month plan.
4. Carrier: InteliSense names the ecobee for Carrier thermostat as its data path; the price shown is the Infinity System Control at SupplyHouse.
5. Mitsubishi: the older PAC-WHS01WF-E adapter does not work with the Comfort app that replaced kumo cloud.

### Monitoring sold to contractors

| Product | Consumer initial | Consumer operating | Installer initial | Installer operating | Mark |
|---|---|---|---|---|---|
| Resideo Pro-IQ | ElitePRO thermostat $207 | Not stated | n/p | $0 to $5.00/mo per home | A |
| SmartAC.com | n/p | n/p | n/p | $1,000/mo platform fee | A |
| Alert Labs | n/p | n/p | n/p | n/p | B |
| ecobee Pro alerts | Thermostat $230 to $260 | None | Free | None | A |
| measureQuick | None | None | Probe kit $789 | $0, or $49/user/mo | A |

1. Resideo: the tiers are Install (free), Engage ($0.08), Analyze ($0.24) and Predict ($5.00) per home per month.
2. SmartAC.com: the 2020 offer sold kits to homeowners at $99 and $5 a month. The 2025 offer is a contractor platform, with sensor fees by volume on top.
3. measureQuick: the probe kit priced is the Fieldpiece JL3KH6.

### Hydronic and heat pump plant

| Product | Consumer initial | Consumer operating | Mark |
|---|---|---|---|
| tekmar Gateway 486 | $1,186 | None found | A |
| tekmar 284 boiler control | $2,673 | None | A |
| tekmarNet thermostat | $327 to $412 each | None | A |
| HBX ThermoLinx | $243 | Free app | A |
| Messana | By quote | n/p | A |
| OpenEnergyMonitor emonHP | £500 before VAT | Ten years of logging included | A |
| Viessmann Vitoconnect | $224 | Free app; basic API free | A |
| Lochinvar CON·X·US board | $530 | Free app | B |
| Navien NaviLink | $208 | Free app | B |
| Belimo energy meter | $2,180 to $2,409 list, each | None | A |
| Caleffi CONTECA heat meter | $841 | None | A |

1. Installer costs: none is published for any product in this table.
2. tekmar: the gateway works only on a tekmarNet system, so the thermostats and the boiler control are part of its cost.
3. OpenEnergyMonitor: emoncms.org charges £1 per feed per year once the prepaid ten years end.
4. Viessmann: the paid developer tiers are closed to new buyers. Basic is free with a call limit; the rest is by quote.
5. Heat meters: one meter serves one loop. Metering five coils with Belimo meters costs about $5,400 at street prices near $1,080 each (B).

### Nearest device products

| Product | Consumer initial | Consumer operating | Mark |
|---|---|---|---|
| Airzone Aidoo Pro Fancoil | €213 | €48/yr for remote control | A |
| Intesis AC gateway | $328 to $389 | None | A |
| CoolAutomation CoolMaster | €2,310 | n/p | B |

1. Airzone: the cloud plan began on 2026-10-28 in Spain, France, Italy and Portugal. Without it, remote access is view-only and history covers the current day. Local control stays free.

### Platforms

| Platform | Consumer initial | Consumer operating | Installer initial | Installer operating | Mark |
|---|---|---|---|---|---|
| Crestron Home | Processor $2,390, panel $2,530 | n/p | Dealership, training n/p | Monitoring service, n/p | B |
| Control4 | US n/p; CORE 3 €1,570 | $249/yr for remote access | Training $0 to $3,700 | n/p | A |
| Savant | n/p | $75 to $1,100/yr (2021) | n/p | n/p | A |
| Loxone | Miniserver $552 to $918 | $0 | n/p | $0 | A |
| Ignition | $1,200 plus $11,225 | Support 16 to 24 %/yr | Same licences | Same | A |
| Niagara JACE 8000 | $3,100 to $5,300 | Maintenance, n/p | Certification $3,255 to $3,500 | n/p | A |

1. Every figure excludes the dealer's design, programming and installation labour, which no maker publishes and which is the largest part of a Crestron, Control4 or Savant job.
2. Control4: the Connect subscription became optional for new systems on 2025-11-12. The app works in the house without it.
3. Savant: the Essentials subscription carries remote access and notifications.
4. Ignition: the free Maker Edition bars commercial use. The figures are the platform and the Perspective module.

## 8. Software comparison

| Software | API | Server | Installed by | Skill | Mark |
|---|---|---|---|---|---|
| AirMaster | Local, documented | Source published | Anyone | Scan a label | A |
| pivac | Signal K deltas | Source published | Integrator or owner | Linux, Python, wiring | A |
| Signal K | Published specification | Open, Apache-2.0 | Integrator or owner | Linux administration | A |
| InfluxDB 2, Grafana | Documented | Open, MIT and AGPLv3 | Integrator or owner | Queries, dashboards | A |
| Home Assistant | Local, documented | Open, Apache-2.0 | Owner | Web pages; YAML for more | A |
| Loxone | Local, unsupported | Closed, in the house | Partner | Function blocks | A |
| Crestron Home | Local, documented | Closed | Dealer only | Crestron training | A |
| Control4 | Driver kit in Lua | Closed | Dealer only | 50 hours or 5 days | A |
| Savant | None found | Closed | Dealer only | Dealer tools on a Mac | B |
| Ignition | Paid module | Closed | Integrator | SCADA design, scripting | A |
| Niagara | Not read | Closed | Partner | 5-day certification | A |
| Makers' clouds | None, or cloud only | Closed, maker's | Maker's dealer | App setup | B |

1. AirMaster and pivac: the source is public under PolyForm Noncommercial, which allows study and private use and reserves commercial use.
2. Signal K: the specification covers the data model, a REST interface and a WebSocket stream. The server runs on the owner's hardware.
3. Crestron Home: a token made in the setup app opens a REST interface on the processor. Its driver kit needs a Crestron account.
4. Control4: testing a driver needs a licensed copy of the dealer's programming tool.
5. Effort runs in two directions. The open stack costs nothing to license and takes Linux and Python skill that an HVAC installer rarely has. The dealer platforms take paid training and a dealership, and the maker supports the result.
6. AirMaster is the exception in the open group: setup needs no software skill, and Home Assistant finds it unaided.

### Signal K as the collector

pivac's collection is modular. Each source is a separate module and service that sends readings into one data model, so a source is added or retired without touching the others. The house runs 24 such services, from pipe probes to the heat pump's Modbus registers.

Signal K is a marine standard, and that is incidental here. The owner sees Grafana, Home Assistant or an iPad app; the server's marine naming stays out of view. What the project brings is an open server with an active community, read from GitHub and npm on 2027-01-01:

| Measure | Value |
|---|---|
| Licence | Apache-2.0 |
| First commit | 2014 |
| Contributors | 96 |
| Commits in 2026 | 1,257 |
| Stable releases, April to December 2026 | 17 |
| Plugins on npm | 749 |
| Web apps on npm | 287 |

Its community builds for boats. The HVAC modules are pivac's own, and no installer channel supports them. Home Assistant is the larger project, with 93,506 stars against 456.

## 9. Makers' clouds

A maker's cloud ties the readings to that maker's equipment, app and account. The maker gains a customer who stays on its platform. The installer and the owner carry three costs.

1. **One brand per screen.** A house with a Unico air handler, a Chiltrix heat pump and an NTI boiler would need three services, and two of the three makers offer none.
2. **Fees.** Remote access costs $249 a year on Control4, €48 a year on Airzone and $75 to $1,100 a year on Savant. An owner who runs no software at home has no other route to the data.
3. **Terms that change after the sale.** The maker can end the service, start charging or close its interface.

| Service | Date | What changed | Mark |
|---|---|---|---|
| Nexia (Trane) | 2012 | Monthly fee for the expanded system | A |
| Wink | 2020-07 | "No monthly fees" became $5/mo | A |
| Insteon | 2022-04 | Servers shut down without notice | A |
| Chamberlain MyQ | 2023-11 | Third-party access cut off | A |
| Mitsubishi kumo cloud | 2025 | Replaced; old adapters and integrations stopped | B |
| Airzone Cloud | 2026-10 | Remote control moved to a paid plan | A |

A unit that serves its own page and interface from inside the house has none of these exposures. The cost is that remote access becomes the owner's or the installer's job.

## 10. What the owner sees: iPad, Crestron and the rest

The owner of a high-end house expects one touch screen for everything, and often it is an iPad.

| Screen | Works on iPad | Covers | Mark |
|---|---|---|---|
| AirMaster page | Yes, in the browser | Air handlers | A |
| Home Assistant | Yes, free app | HVAC and most home devices | A |
| WilhelmSK | Yes, $19.99 | Anything in Signal K | A |
| Grafana | Yes, in the browser | Charts and history | A |
| Crestron Home | Yes, free app | AV, lighting, shades, security, locks, climate | A |
| Control4 | Yes | AV, lighting, intercom, climate | B |
| Savant | Yes, free app | AV, lighting, shades, locks, security, energy, pool | A |

1. AirMaster: the page installs on the home screen like an app.
2. Home Assistant: the Lookout dashboard runs in the app. Its iPad layout is untested in this house.
3. Crestron, Control4 and Savant bring televisions, audio, security, lighting and shades onto one screen, which this system does not attempt. Their climate pages show a thermostat: setpoint, mode and temperature. No source found showed HVAC history, charts or fault alerts on any of the three.
4. The two fit together. Crestron Home and Control4 both accept third-party drivers, and AirMaster's interface is local and documented, so a driver could put each air handler's call, airflow and ΔT on the client's Crestron screen. No such driver exists yet.
5. Dedicated wall panels cost about $2,530 for Crestron's 10-inch model. A wall-mounted iPad does the same job for Home Assistant.

## 11. Patent search

This is a preliminary keyword search of Google Patents made on 2027-01-01. It is no legal opinion and no clearance to sell. It ran no classification search, and applications filed in about the last 18 months are unpublished.

The control board's protocol belongs to Unico and is outside the candidates. The search covered what the unit does with the data.

| Topic | Prior art found | Blocking claim found |
|---|---|---|
| Module on a blower control's service port | Around it | None |
| Delivered heat from the blower's own CFM | Each element | None |
| Coil heat with no call | In the literature | None |
| Ceiling fan from return air and thermostat | Nearby | None |
| Save found settings, restore in one step | Crowded | None |
| Unico's own patents | Mechanical only | None |

1. Service-port module: Regal Beloit holds live claims on wireless inside the motor (US10006462, US10844861) and on a wirelessly configured interface module that controls a motor (US20240093897). Carrier's phone-configuration applications are abandoned. Emerson's retrofit monitors read control lines and write nothing (US9551504, US10670293). No document found claims a module on a maker's PC service port that reads status and writes stored airflow.
2. US20240093897 is the one to read with an attorney. Its module controls the motor itself. AirMaster writes settings to Unico's board, which controls the motor.
3. Delivered heat: 1.08 × CFM × ΔT is trade practice, and airflow from motor data is patented many times (Lennox US8880224 among them). No claim found multiplies the motor's own reported CFM by measured air ΔT. Novelty is low because each element is known.
4. Coil heat with no call: NIST's air handler fault rules (NISTIR 6964) list a leaking coil valve, and a 2025 paper calls coil temperature difference the traditional test. Belimo's patent on the same four sensors (US10465925) covers lack of airflow. Published literature makes a broad claim unobtainable for anyone.
5. Ceiling fan: Delta T, the maker of Big Ass Fans, holds live claims to 2030 on a sensor near the ceiling and one near the floor setting fan speed (US11598344, US12006945). Lutron describes a thermostat passing HVAC mode to a fan (US10379208). No document found uses an air handler's return air against the room thermostat as the signal.
6. Restore: backup and restore of HVAC settings is well covered (Lennox US8762666, expired; Resideo US11156375; KMC US10006654). Capturing the found settings before the first write is common software practice.
7. Unico: its patents found cover outlets, a blower restrictor and a packaged unit, all expired. Its one controls application, a ventilation damper (US20150204571), is abandoned. Nothing found covers the control board or its PC tool. A second company named Unico makes motor drives, and the applicant's address on that application was not confirmed.

## 12. What is patentable and how to protect it

The search found nothing that blocks the design. It also found little that a patent would protect broadly, for three reasons: the protocol is Unico's, each method's elements are published, and the design has been public since October 2026.

| Candidate | First public | Prospect |
|---|---|---|
| Fan speed from return air minus thermostat | 2026-12-19 | Best of the five; narrow |
| Service-port module as a combination | 2026-10-18 to 2026-12-02 | Possible; narrow |
| Delivered heat from the blower's CFM | 2026-11-01 | Weak |
| Coil heat with no call | 2026-11 | None |
| Save and restore | 2026-12-02 | None |

1. Fan speed: the claim would be a method that infers stratification from the air handler's return air and the thermostat, with no added room sensor, and sets a fan from it. It must stay clear of Delta T's ceiling and floor sensors. The measured result, 16 to 18 % more coil output, supports its usefulness.
2. Module: the claim would be the combination of a host on the maker's service port, power from the 24 VAC, passive reading, and guarded writing with limits and a saved original. An examiner may find the combination obvious.
3. Dates: the first public commits are in the public repositories. United States law gives the inventor one year from their own disclosure, so the earliest deadline is 2027-10-18. Most other countries give none, so foreign rights to what is published are gone.

Recommendations, in order of value:

1. **Treat the licences and Unico's agreement as the main protection.** The firmware, board and case are copyrighted and published under terms that reserve commercial use. A maker or competitor needs a licence to sell them. The protocol is Unico's, so a product needs Unico's consent whatever is patented.
2. **Take one consultation with a patent attorney before July 2027** on candidates 1 and 2, with this section and US20240093897 in hand. If the attorney sees a claim, file one provisional application covering both before 2027-10-18. A provisional holds the date for a year at a low filing fee; the attorney's drafting is the larger cost.
3. **Keep new inventions out of the public repositories until that decision.** A push publishes the idea that day and starts its own one-year clock. The candidates above are already public; this applies to what comes next.
4. **Count the public record as protection.** The dated commits are prior art against anyone who later tries to patent the same methods, Unico included. They secure the freedom to keep using the design.
5. **Register the firmware's copyright** before licensing talks. Registration is inexpensive and is needed to sue in the United States.
6. **Skip a design patent on the case** unless the case becomes the product's look. The same one-year limit runs from 2026-11-16.
7. **Protect a new name as a trademark** once one is chosen (section 13).

## 13. Name search

"AirMaster" is crowded in HVAC and the risk is high. Records were read on the USPTO's status pages and on Justia on 2027-01-01.

| Mark | Owner | Goods | Status |
|---|---|---|---|
| AIRMASTER | Airmaster Fan Company | Fans, air moving equipment | Live, reg. 923452 |
| AIRMASTER | Airmaster Fan Company | Roof, duct and ceiling fans | Live, reg. 5227447 |
| AIRMASTER | Airmaster Fan Company | Space heaters | Live, reg. 5082228 |
| AIRMASTER, word and logo | Airmaster Fan Company | HVAC units, air handlers | Allowed 2026-11-03 |
| AIR MASTER | Airmaster Fan Company | Air moving equipment | Allowed 2026-11-03 |
| AIRMASTER ULTRA | Aquion (RainSoft) | Duct air purifiers | Live, reg. 4113763 |
| AIRMASTER | M.D. Manufacturing | Central vacuums | Live, reg. 4639780 |
| AIRMASTER | Thales | Airborne radar | Live, reg. 5881834 |
| AIR MASTERS | Air Masters Corporation | HVAC contracting | Registered |

1. Airmaster Fan Company owns 35 of the 91 AIRMASTER records on Justia. Its 2026 applications, serials 99914580 and 99914620, name "HVAC units; Air handlers; Air handling units".
2. A WiFi module for an air handler would register in Class 9, where the only live AIRMASTER found is the radar. That helps little: related goods conflict across classes, and a module that plugs into an air handler is closely related to air handlers.
3. Others use the name unregistered or abroad: Airmaster A/S in Denmark (ventilation units), Airmaster Equipments Emirates (grilles and dampers) and Airmaster in Australia (HVAC service).
4. No one was found using the name for a thermostat, an HVAC controller or a monitoring module.
5. Unico's marks are UNICO SYSTEM, UNICHILLER and TWIST FIT. None resembles AirMaster.
6. airmaster.com has been registered since 1997 and shows no site.
7. The USPTO's own search, state registers and foreign registers were not run.

**Recommendation.** Choose another name before any money goes into the brand, and have a trademark attorney clear it. The unit, its firmware, the Home Assistant integration and the cut sheets all carry "AirMaster" today as a working name, which a private installation may keep.

## What this means

**AirMaster.** It has no direct competitor, and it gives Unico what Trane, Carrier, Lennox and Daikin already give their dealers. Its exposure is its dependence on a control board protocol that Unico owns and has not published: Unico could change the protocol or ship its own module. A patent would change that little (section 12), and the name needs replacing before it becomes a product (section 13).

**pivac.** Its parts have substitutes and its whole has none found. An installer who standardises on tekmar or HBX controls gets that maker's monitoring for the boiler side. The closest in kind is OpenEnergyMonitor, which is open and measures heat and electricity for one heat pump. Chiltrix leaves Modbus integration to the customer, which pivac's reader does.

**The data platform.** Its strengths are modular collection, open interfaces at every layer and no fee. Signal K's marine origin stays out of the owner's view. Its weakness for an installer is skill: it takes Linux and Python, and no trade channel supports it. Home Assistant is the part an installer can adopt today, and pivac already feeds it.

**Cost.** Five air handlers cost about $355 in AirMaster parts and nothing to run. The nearest measured alternative, a heat meter per coil, costs about $5,400 in meters alone and reports no airflow or calls. A Crestron or Control4 system costs several thousand dollars in hardware before labour and shows a thermostat.

**What a high-end installer would choose today.** For the plant, tekmar with the 486 gateway or HBX with its BTU sensors, because both come through wholesale with support. For radiant with an air-to-water heat pump, Messana. For the client's screens, Control4, Crestron or Savant with thermostat drivers. For measured heat, a Belimo or Caleffi meter on each loop into a building automation system. For the Unico air handlers, nothing: the installer sets airflow once with ECMConfig and has no data afterwards.

**For the cut sheets.** "Open integrations for Home Assistant and custom software" is a fair description and is uncommon: of the HVAC products above, only Airzone, Viessmann and OpenEnergyMonitor document an interface. Three further claims stand on this analysis: no subscription, no maker's cloud, and a documented interface that a Crestron or Control4 dealer can build on.

## Before it is a product

1. Safety and radio approval of the assembly. The radio module carries its own FCC grant; the assembly has none.
2. Unico's review of the control board protocol as the unit speaks it, and of which settings the page may change.
3. Validation on each Unico model and control board firmware. Five units have run since November 2026.
4. A new name (section 13).
5. A production build. The units in service are hand built, at about $71 in parts and case in a batch of five.

## Not done

1. Dealer-side prices: no maker publishes its dealer fees, training charges or programming labour.
2. Distech, Automated Logic, 75F, Prolon, KNX, ThingsBoard, Grundfos and Watts Home.
3. Whether Crestron, Control4, Savant or Loxone log and chart HVAC history. No source confirmed it.
4. Every row marked B or C needs its page read before the claim goes in front of Unico.

## Sources

1. Unico bulletin 30-039.008: https://unicosystem.com/wp-content/uploads/2026/02/Bulletin-30-039.pdf
2. Unico sales app: https://www.achrnews.com/articles/154232-unico-sales-app
3. SpacePak: https://www.spacepak.com/ and https://thegranitegroup.com/Product/SPA45ACSSIC
4. Trane: https://www.trane.com/residential/en/resources/smart-home-app/diagnostics/
5. Carrier: https://www.carrier.com/residential/en/us/innovation/intelisense/
6. Lennox: https://www.lennox.com/dA/b278a11a61/ehb_s40_2604.pdf
7. Daikin: https://daikinac.com/products/cloud-services-apps/cloud-services
8. Mitsubishi: https://www.mitsubishicomfort.com/press-releases/kumo-connect
9. Bosch: https://bosch-homecomfort.com/us/en/ocs/residential/bcc100-1098980-p
10. Resideo: https://www.achrnews.com/articles/166975-resideo-unveils-ai-tool-for-hvac-diagnostics-and-maintenance
11. SmartAC.com: https://smartac.com/
12. Alert Labs: https://alertlabs.com/hvac/smart-hvac-monitoring
13. Sensi Predict: https://www.dkhardware.com/sensi-predict-rs100-104--product-3931425.html
14. ecobee: https://www.ecobee.com/pro
15. tekmar 486: https://www.watts.com/products/hvac-hot-water-solutions/controls/control-accessories/486
16. tekmar Control4 driver: https://drivercentral.io/platforms/control4-drivers/climate-fan-fireplace/tekmar-hvac-driver/
17. HBX: https://cdn.shopify.com/s/files/1/0010/8458/8093/files/BTU-Manual-DataSheet.pdf
18. Taco: https://www.pmmag.com/articles/104733-taco-comfort-solutions-air-to-water-heat-pump-system
19. Messana: https://radiantcooling.com/
20. Harvest: https://docs.harvest-thermal.com/open/installer/installation-manual/start-up/thermal-battery-system-start-up/
21. OpenEnergyMonitor: https://shop.openenergymonitor.com/level-3-heat-pump-monitoring-bundle-emonhp/
22. Chiltrix: https://www.chiltrix.com/modbus-rtu/ and https://www.chiltrix.com/wifi-options/
23. Lochinvar: https://www.lochinvar.com/news-article/lochinvar-expands-conxus-remote-connectivity-platform/
24. Viessmann: https://developer.viessmann-climatesolutions.com/ and https://www.home-assistant.io/integrations/vicare
25. Navien: https://www.navieninc.com/accessories/navilink
26. Belimo and Caleffi: https://www.belimo.com/belimo-master/en_GB/products-eu/sensors/product-documentation/thermal-energy-meter
27. Loxone: https://www.loxone.com/enen/kb/m-bus-extension/
28. Ignition: https://inductiveautomation.com/ignition/maker-edition
29. Home Assistant Modbus: https://www.home-assistant.io/integrations/modbus/
30. Airzone: https://www.airzonecontrol.com/na/en/control-solutions/aidoo/pro/fancoil/
31. Intesis: https://www.home-assistant.io/integrations/intesis_modbus
32. Trane Home plans: https://support.tranehome.com/hc/en-us/articles/360045808732
33. Carrier Infinity control: https://www.supplyhouse.com/Carrier-SYSTXCCITC01-C-Infinity-System-Control
34. Lennox S40: https://www.supplyhouse.com/Lennox-22V24-iComfort-S40-Ultra-Smart-Programmable-Thermostat
35. Resideo Pro-IQ: https://www.resideo.com/us/en/pro/proiq
36. SmartAC.com platform fee: https://www.pmmag.com/articles/106835-smartaccom-launches-hvac-industry-all-in-one-membership-retention-and-growth-platform
37. measureQuick: https://measurequick.com/pricing/ and https://trutechtools.com/JL3KH6
38. tekmar prices: https://www.supplyhouse.com/Tekmar-486-TekmarNet-Gateway-Cloud-Connectivity-w-Web-Mobile-App
39. HBX ThermoLinx: https://tanklesswaterheaters.com/products/thermolinx-wi-fi-module
40. emoncms.org: https://emoncms.org/site/pricing
41. Viessmann API pricing: https://developer.viessmann-climatesolutions.com/start/pricing.html
42. Belimo meters: https://www.belimo.com/us/shop/en_US/Sensors-Meters/Meters-(Water)/c/17706-40647
43. Caleffi CONTECA: https://www.supplyhouse.com/Caleffi-750450A-3-4-MNPT-CONTECA-Heat-Energy-Meter-Kit-0-25-to-10-0-GPM
44. Airzone price and cloud plan: https://www.domadoo.fr/en/controle-chauffage-clim/6190-airzone-wi-fi-fan-coil-controller-aidoo-pro-8445409060248.html and https://consumerrights.wiki/w/Airzone_Cloud_moves_to_a_subscription-based_model
45. Intesis prices: https://www.controlsdepot.com/building-automation/intesis.html
46. Crestron Home interface and app: https://sdkcon78221.crestron.com/sdk/Crestron-Home-API/Content/Topics/Quick-Start/Overview.htm and https://apps.apple.com/us/app/crestron-home/id1466827669
47. Crestron prices: https://creationnetworks.net/products/crestron-cp4-r and https://www.fullcompass.com/prod/649584-crestron-tsw-1070r-w-10-1-in-wall-mount-touch-screen-crestron-home-os-version-white
48. Control4: https://news.snapav.com/post/connect-is-now-optional-for-new-x4-systems and https://github.com/snap-one/docs-driverworks
49. Savant: https://savant.com/host and https://www.cepro.com/wp-content/uploads/2021/12/Savant-Essentials-One-Page-Dealer-Sales-Sheet-.pdf
50. Loxone: https://shop.loxone.com/enus/product/100335-miniserver and https://www.loxone.com/enen/kb/api/
51. Home Assistant: https://www.home-assistant.io/green/ and https://www.home-assistant.io/cloud/
52. Signal K: https://github.com/SignalK/signalk-server and https://signalk.org/specification/1.7.0/doc/
53. WilhelmSK: https://apps.apple.com/us/app/wilhelmsk/id1150499484
54. Grafana and InfluxDB licences: https://grafana.com/licensing/ and https://github.com/influxdata/influxdb
55. Ignition prices: https://inductiveautomation.com/pricing/list
56. Niagara: https://www.building-controls.com/products/vyk-j8025 and https://www.lynxspring.com/training/n4tcp-niagara-4-technical-certification-course/
57. Insteon: https://www.theregister.com/2022/04/19/insteon_cloud_shutdown/
58. Wink: https://www.consumerreports.org/smart-home/wink-tells-users-pay-up-or-we-will-disable-smart-home-hub/
59. MyQ: https://www.home-assistant.io/blog/2023/11/06/removal-of-myq-integration/
60. Nexia: https://www.contractingbusiness.com/hvacrdb/trane-comfortlink-ii-now-includes-remote-climate-management-nexia-home-intelligence
61. Patents: https://patents.google.com/patent/US20240093897A1/en, and the same address with each number cited in section 11
62. NIST air handler fault rules: https://nvlpubs.nist.gov/nistpubs/Legacy/IR/nistir6964.pdf
63. Trademark records: https://trademarks.justia.com/search?q=airmaster and the USPTO status page for each serial, https://tsdr.uspto.gov/
64. Unico's marks: https://trademarks.justia.com/owners/unico-inc-2460716
