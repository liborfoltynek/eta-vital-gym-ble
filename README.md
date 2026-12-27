# ETA Vital Gym BLE for Home Assistant

Experimental local Bluetooth LE integration for ETA Vital Gym 7779 90000 (BLE name `ETA777990000`).
No cloud, vendor account or mobile app required. This is an independent community project, not affiliated with ETA.

**Status: 0.5.0-beta.4 — development preview.** Manual setup, automatic discovery, measurement reception and restoration after an update/restart were verified on one physical scale. Impedance data can occasionally be missing. Compatibility with other models is unverified.

## Features

- Completed weight, pulse, weight change and last weigh-in.
- Optional calculated BMI and body composition estimates from an experimental interpretation of impedance.
- Local persistence of the latest completed measurement.
- Per-device Bluetooth address, configurable adult profile, Czech and English translations.
- Passive Bluetooth advertisement reception, including via supported Bluetooth proxies.

The scale may stop advertising measurements while connected to ETA Body Balance. Close that app (or temporarily disable phone Bluetooth) during weigh-ins if updates are missing. A weight-only measurement updates weight, BMI and weight change without replacing the last valid composition estimates. The Last body composition measurement sensor gives their actual measurement time. With no valid composition measurement yet, estimates remain unknown. The estimates use the MIT-licensed Eufy P3 algorithm; they are not ETA's official values or medical measurements. Only kg mode and one profile per scale are supported. Any person using the scale can update its sensors.

## Installation (development preview)

1. Copy the directory `custom_components/eta_vital_gym` to the corresponding directory in your Home Assistant configuration.
2. Restart Home Assistant.
3. Wake the scale. Add ETA Vital Gym BLE from Devices & Services when discovered, or add it manually using its BLE MAC address. Discovery matches the advertised model name or an observed manufacturer-data format; other units are unverified.
4. Enable body composition only if desired and enter the correct profile. Use the integration's options to change it later. The raw diagnostic entities are disabled by default. For migrated installations, disable any previously enabled RAW sensors in Settings → Devices & services → Entities; the disabled-by-default setting does not override existing entity preferences.
5. Weigh yourself and compare the completed weight and pulse with the scale display.

A Bluetooth integration with a working adapter in range is required. The initial target is HA 2026.8 and later; the minimum supported version has not yet been verified.

To install a public release, use HACS → Custom repositories → Integration and enter its repository URL. The project is not yet listed in the default HACS catalog.

## Updating from the original private YAML prototype

Back up the configuration and old component first. Remove only the `- platform: eta_vital_gym` item from the existing `sensor:` section, then install this component and restart. Add the scale through Devices & Services with the same address. Sensor unique IDs are preserved for that address where possible; check the entity registry and dashboard after migration. The old version used restored sensor state and this version uses integration storage, so current values may be unknown until a new measurement. Historical Recorder data for existing IDs should remain. Rollback: remove the new entry, restore the old files and YAML, then restart.

## Development

Run `python -m unittest discover -s tests -v` from the repository root. Tests exercise the parser with synthetic samples, including duplicates, incomplete phases, mismatched data and restoration. GitHub Actions also run HACS validation and Hassfest; their results are available under GitHub Actions. Manual configuration, automatic discovery and reception have been verified on one scale. Late impedance handling has automated tests; live testing remains outstanding.

Before submission to the default HACS catalog, set the project's GitHub links and code owner, verify both workflows, add branding as required and publish a GitHub release. See the [HACS publication checklist](https://www.hacs.xyz/docs/publish/include/).

## Credits and privacy

Composition algorithm adapted from [Skriipt/eufy-smart-scale-ble](https://github.com/Skriipt/eufy-smart-scale-ble) under MIT license (see LICENSE-EUFY.txt and the original notice at the top of body_composition.py).
The local integration never sends health measurements to the cloud. Profile settings and the latest measurement are stored by Home Assistant locally. Do not publish real Bluetooth traces, addresses or health data in issue reports. Synthetic test data are included only.

## Česky

Neoficiální integrace pro váhu ETA Vital Gym 7779 90000. Váhu probuďte a v Nastavení → Zařízení a služby vyhledejte ETA Vital Gym BLE; případně zadejte MAC adresu ručně. Pokud používáte mobilní aplikaci ETA, může během připojení rušit příjem veřejných Bluetooth paketů. Tělesné složení je experimentální odhad z předpokládané impedance a profilu, bez cloudu. Tato verze je vývojová. Ruční konfigurace, automatické rozpoznání a příjem měření byly ověřeny na jedné váze. Pokud chybí paket s impedancí, zachovají se poslední platné odhady a jejich čas, bez přepočtu podle nové hmotnosti. Před prvním platným měřením zůstanou odhady neznámé. Toto chování je otestované automaticky.
