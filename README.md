# WiFi Survey (Home Assistant Integration)

> **Status: Early version (`0.2.0`).** Tested in a Home Assistant 2026.12 container against the WiFi Survey app 1.11.0 (example house): setup flow, sensors, button, action, reload and restart. Version 0.2.0 was checked in the same container against app 1.16.0 (setup with and without access key, sensors). Not yet tested on a Supervisor install with the app's internal address. Not yet in the HACS default catalog.

Home Assistant integration for the [WiFi Survey app](https://github.com/unpaved028/ha-wifi-survey).

## What it does

- Connects Home Assistant to the local WiFi Survey app and polls it every 15 minutes (`GET /api/info`, `GET /api/evaluation`, `GET /api/progress`).
- Exposes WiFi coverage and status sensors under a single service device (**WiFi Survey**).
- Provides a button and action to trigger a measurement run.

## Requirement

- The [WiFi Survey app](https://github.com/unpaved028/ha-wifi-survey) must be installed and started.
- Home Assistant `2026.11.0` or newer.

## Installation

### HACS / Marketplace (custom repository)

1. Open **Settings → Marketplace** (or **HACS**) → **⋮ → Custom repositories**.
2. Add `https://github.com/unpaved028/ha-wifi-survey-integration` with category **Integration**.
3. Install **WiFi Survey** and restart Home Assistant.

### Manual

1. Copy `custom_components/wifi_survey` into `<config>/custom_components/wifi_survey` in your Home Assistant configuration directory.
2. Restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & services → Add integration** and search for **WiFi Survey**.
2. Enter the app **URL**. The setup flow checks the app's internal Supervisor addresses via `GET /api/info` and pre-fills the first one that responds:
   - `http://687b7227-wifi-survey:8099` (app installed from `unpaved028/ha-wifi-survey`)
   - `http://local-wifi-survey:8099` (local app in `/addons`)
3. Because communication uses the internal Supervisor network on port `8099`, no direct external app port is needed. Change the suggested URL only if the app runs elsewhere.

If you set an **access key** in the configuration of the app (app 1.16.0 or newer), enter it here too. To change it later, run the setup again.

Only one instance can be configured per Home Assistant.

## Entities

| Platform | Name | Description | Attributes |
|---|---|---|---|
| `sensor` | `{floor} good coverage {band} GHz` | Share of the floor's house area with good signal (`%`, state class `measurement`). Created per evaluated floor and band (`2.4` and `5` GHz). | `sufficient`, `weak` (cumulative: share with at least sufficient / at least weak signal, `%`), `area_m2`, `floor_level` |
| `sensor` | `Last measurement` | Timestamp of the most recent measurement run (device class `timestamp`). | — |
| `sensor` | `Recommendations` | Number of recommendations rated warning or error (state class `measurement`). | `total` |
| `sensor` | `Open setup steps` | Remaining setup steps in the app (entity category `diagnostic`). | `done`, `app_version` |
| `button` | `Start measurement` | Triggers a measurement run (`scan: true`) and refreshes all sensors when finished. | — |

If no floor has been evaluated yet (new project), the coverage sensors remain absent until evaluation data is available.

## Action: `wifi_survey.start_measurement`

Triggers a measurement run (`POST /api/measurements`, takes about a minute, 240 s timeout) and refreshes all sensors afterwards. Supports optional response data.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `scan` | boolean (optional) | `true` | Let Shelly devices scan for access points. |

### Automation example

```yaml
automation:
  - alias: "Weekly WiFi survey measurement"
    trigger:
      - trigger: time
        at: "03:00:00"
    condition:
      - condition: time
        weekday:
          - sun
    action:
      - action: wifi_survey.start_measurement
        data:
          scan: true
```

## Privacy

This integration uses **local polling** only (`iot_class: local_polling`). No cloud service and no external servers are involved; all requests stay on your local network between Home Assistant and your WiFi Survey app.
