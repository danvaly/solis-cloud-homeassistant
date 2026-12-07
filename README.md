# Solis Cloud Integration for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub release](https://img.shields.io/github/release/danvaly/solis-cloud-homeassistant.svg)](https://github.com/danvaly/solis-cloud-homeassistant/releases)
[![License](https://img.shields.io/github/license/danvaly/solis-cloud-homeassistant.svg)](LICENSE)

This integration allows you to monitor your Solis solar inverters through the Solis Cloud API in Home Assistant.

## Features

- Real-time monitoring of your Solis inverter
- Energy production tracking (today, month, year, total)
- Current power output and production
- Battery monitoring (SOC, charge/discharge state)
- Grid consumption tracking
- Backup load monitoring
- Inverter temperature monitoring
- Inverter status monitoring
- Automatic data updates every 5 minutes
- Battery / storage control (reserve SOC, grid charging, storage mode) for automations
- Pre-configured dashboard widgets

## Inverter control

If your SolisCloud API key has **Device Control API** access, the integration also creates
these entities (they stay unavailable when the key can only read data):

| Entity | Type | SolisCloud setting |
| --- | --- | --- |
| Battery Reserve SOC | number | Batt Reserved SOC (cid 157) |
| Overdischarge SOC | number | Overdischarge SOC (cid 158) |
| Force Charge SOC | number | Force Charge SOC (cid 160) |
| Allow Grid Charge | switch | Allow Grid Charge (cid 636, bit 5) |
| Battery Reserve | switch | Battery Reserve Switch (cid 636, bit 4) |
| Time Of Use | switch | Time of use / charge-discharge slots (cid 636, bit 1) |
| Storage Mode | select | Self Use / Feed In Priority (cid 636) |
| Refresh Data | button | Polls Solis Cloud now instead of waiting 5 minutes |

The storage mode flags are written read-modify-write, so changing one flag never changes the
others. After the first install, compare the values with *Inverter Control* in SolisCloud
before you rely on them in automations: command ids can differ between inverter models.

### Emergency charge blueprint

`blueprints/automation/solis_cloud/emergency_charge.yaml` charges the battery from the grid
before a planned power cut. Import it (Settings → Automations → Blueprints → Import, using the
file's GitHub URL), create an `input_boolean` helper such as *Incarcare urgenta*, and pick the
Solis entities. Turning the helper on sets Battery Reserve on, Reserve SOC to 100% and enables
grid charging; turning it off restores the daily SOC (20% by default) and disables grid charging.

## Installation

### HACS (Recommended)

1. Make sure you have [HACS](https://hacs.xyz/) installed
2. Add this repository as a custom repository in HACS:
   - Click on HACS in the sidebar
   - Click on "Integrations"
   - Click the three dots in the top right corner
   - Select "Custom repositories"
   - Add `https://github.com/danvaly/solis-cloud-homeassistant` as repository
   - Select "Integration" as category
3. Click "Install"
4. Restart Home Assistant

### Manual Installation

1. Copy the `custom_components/solis_cloud` directory to your Home Assistant's `custom_components` directory
2. Restart Home Assistant

## Configuration

1. Go to Settings > Devices & Services
2. Click "+ Add Integration"
3. Search for "Solis Cloud"
4. Enter your Solis Cloud API credentials:
   - **API Key ID**: Your Solis Cloud API Key ID
   - **API Secret**: Your Solis Cloud API Secret
   - **Username**: Your Solis Cloud username

### Getting API Credentials

To obtain your API credentials:

1. Log in to [Solis Cloud](https://www.soliscloud.com)
2. Go to the API management section
3. Create a new API key
4. Copy the Key ID and Secret for use in this integration

## Sensors

The integration creates the following sensors for each inverter:

### Power & Production
- **Current Production** - Current solar power production in watts
- **Today Production** - Energy produced today in kWh
- **Energy This Month** - Energy produced this month in kWh
- **Energy This Year** - Energy produced this year in kWh
- **Energy Total** - Total lifetime energy produced in kWh

### Battery
- **Battery SOC** - Battery state of charge (%)
- **Battery State** - Battery power in watts with charge/discharge status

### Grid & Load
- **Grid Consumption** - Current grid power consumption in watts
- **Backup Load** - Current backup/house load in watts

### System Status
- **Current State** - Inverter state (Online/Offline/Alarm)
- **Inverter Temperature** - Temperature in Celsius

## Dashboard Widgets

The integration includes pre-configured dashboard cards. See [lovelace-card-example.yaml](lovelace-card-example.yaml) for:

- **Power Flow Card** - Visual representation of energy flow
- **Status Overview** - Complete system status at a glance
- **Power Gauges** - Real-time power and battery gauges
- **Battery Details** - Detailed battery information
- **Energy History** - Production history graphs
- **Compact Mobile Cards** - Optimized for mobile devices

### Quick Setup

1. Copy the desired card configuration from `lovelace-card-example.yaml`
2. Go to your Home Assistant dashboard
3. Click the three dots menu → "Edit Dashboard"
4. Click "+ Add Card" → "Manual" (at the bottom)
5. Paste the configuration
6. Replace entity IDs with your inverter's serial number

**Note:** Some cards require additional HACS frontend components:
- `power-flow-card-plus` - Enhanced power flow visualization
- `apexcharts-card` - Advanced charting
- `mini-graph-card` - Compact graphs
- `button-card` - Customizable buttons
- `mushroom-cards` - Modern card design

## Support

If you encounter any issues or have suggestions, please [open an issue](https://github.com/danvaly/solis-cloud-homeassistant/issues) on GitHub.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Disclaimer

This integration is not officially associated with or endorsed by Solis or Ginlong Technologies.
