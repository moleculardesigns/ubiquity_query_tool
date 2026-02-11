# UniFi Network Inventory Exporter

A Python CLI tool that queries UniFi APIs and exports a complete device inventory (switches, APs, gateways) into structured JSON files. Supports both the UniFi Cloud API and direct local controller connections.

## Quick Start

```bash
# 1. Run the setup script (creates venv, installs dependencies, creates .env)
bash setup.sh

# 2. Edit .env and add your credentials
nano .env

# 3. Run the exporter
bash run.sh
```

That's it. The exported data will be in the `exports/` directory.

## Requirements

- **Linux or WSL** (Windows Subsystem for Linux)
- **Python 3.10+**

If Python isn't installed:

```bash
sudo apt update
sudo apt install python3 python3-venv
```

## Setup (Step by Step)

### 1. Run the setup script

```bash
bash setup.sh
```

This will:
- Verify you have Python 3.10+
- Create a Python virtual environment (`.venv/`)
- Install all required packages
- Create a `.env` file from the template

### 2. Configure credentials

Open `.env` in a text editor:

```bash
nano .env
```

You need **at least one** of the following:

#### Option A: Local Controller (recommended)

This connects directly to the UniFi controller and gives the richest data — full device details including switch model, firmware version, port tables, PoE status, uptime, and more.

```
UNIFI_CONTROLLER_URL=https://your-controller-address:8443
UNIFI_USERNAME=your_admin_username
UNIFI_PASSWORD=your_admin_password
```

- The URL is the address of your UniFi Network Application (usually port 8443)
- Use a local admin account on the controller
- The tool uses **read-only** API calls — it will not modify anything

#### Option B: Cloud API

This connects to unifi.ui.com. Provides host and site information. Device details are only returned if your account is the **owner** of the UniFi host.

```
UNIFI_API_KEY=your_api_key_here
```

To generate an API key:
1. Log in to [unifi.ui.com](https://unifi.ui.com)
2. Go to **Settings** -> **API Keys**
3. Click **Create API Key**, name it, and copy the key

#### Using Both

You can set both. The tool will pull host/site data from the cloud API and full device details from the local controller.

### 3. Run the exporter

```bash
bash run.sh
```

Or with options:

```bash
bash run.sh --no-diff        # Skip diff comparison
bash run.sh --output-dir DIR  # Custom output directory
```

## Output

Each run creates a timestamped directory under `exports/` containing:

| File | Description |
|------|-------------|
| `hosts.json` | All UniFi consoles/controllers |
| `sites.json` | All site summaries |
| `site_{slug}.json` | Per-site data with nested devices |
| `full_inventory.json` | Complete combined dataset |
| `local_devices.json` | Full device details from local controller (when available) |
| `diff_report.json` | Machine-readable change summary (vs. previous run) |
| `diff_report.md` | Human-readable change summary |

A `latest` symlink always points to the most recent export.

### What's in the device data?

When using the local controller connection, each device record includes:
- **Identity**: name, MAC address, model, type (switch/AP/gateway)
- **Network**: IP address, uplink info, connected clients
- **Firmware**: current version, upgrade availability
- **Status**: online/offline, uptime, load averages
- **Switch-specific**: port table with speed, PoE, STP, link status
- **AP-specific**: radio table, channel, TX power, connected clients

## Diff Tracking

On subsequent runs, the tool automatically compares against the previous export and generates a diff report:

- **New devices** — present now but not before (matched by MAC address)
- **Removed devices** — present before but not now
- **Changed devices** — same MAC but different firmware, IP, name, or status

Use `--no-diff` to skip this comparison.

## Sending Results

To share the export data, zip the latest export directory:

```bash
cd exports
zip -r latest_export.zip latest/
```

Then send `latest_export.zip` via email or file share.
