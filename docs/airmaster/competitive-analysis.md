<!-- SPDX-License-Identifier: CC-BY-NC-4.0 -->
<!-- Copyright David Lewis -->

# AirMaster, pivac and the data platform: competing offerings

Read on 2026-12-31. The question is what a high-end installer, or Unico, could buy today that does what these three do.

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

## How each fact was checked

| Mark | Meaning |
|---|---|
| A | The maker's page or document was read |
| B | From a search result's summary only |
| C | Not confirmed |

Prices are given where a page published one. Most contractor-channel products publish none.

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

## What this means

**AirMaster.** It has no direct competitor, and it gives Unico what Trane, Carrier, Lennox and Daikin already give their dealers. Its exposure is its dependence on a control board protocol that Unico has not published: Unico could change the protocol or ship its own module.

**pivac.** Its parts have substitutes and its whole has none found. An installer who standardises on tekmar or HBX controls gets that maker's monitoring for the boiler side. The closest in kind is OpenEnergyMonitor, which is open and measures heat and electricity for one heat pump. Chiltrix leaves Modbus integration to the customer, which pivac's reader does.

**The data platform.** An installer would more plausibly use Home Assistant or MQTT as the hub than Signal K, which is a marine server. pivac already feeds Home Assistant, and AirMaster needs neither.

**What a high-end installer would choose today.** For the plant, tekmar with the 486 gateway or HBX with its BTU sensors, because both come through wholesale with support. For radiant with an air-to-water heat pump, Messana. For the client's screens, Control4, Crestron or Savant with thermostat drivers. For measured heat, a Belimo or Caleffi meter on each loop into a building automation system. For the Unico air handlers, nothing: the installer sets airflow once with ECMConfig and has no data afterwards.

**For the cut sheets.** "Open integrations for Home Assistant and custom software" is a fair description and is uncommon: of the products above, only Airzone, Viessmann and OpenEnergyMonitor document an interface. The custom-system claim should rest on AirMaster's interface and name Home Assistant, since pivac and Signal K are one installation's software with no installer support behind them.

## Not done

1. Prices for the contractor products, heat meters and gateways.
2. Niagara, Distech, Automated Logic, 75F, Prolon, KNX, openHAB, ThingsBoard, Grundfos and Watts Home.
3. A patent search and a name search on "AirMaster".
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
