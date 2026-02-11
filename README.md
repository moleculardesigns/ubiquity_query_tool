# UniFi Network Inventory Exporter

A Python CLI tool that queries UniFi APIs and exports a complete device inventory (switches, APs, gateways) into structured JSON files. Supports both the UniFi Cloud API and direct local controller connections.

---

## Setup — Linux / WSL

### 1. Install Python (if not already installed)

```bash
python3 --version
```

If that shows Python 3.10 or higher, you're good. If not, install it:

```bash
sudo apt update
sudo apt install python3 python3-venv
```

### 2. Run the setup script

Open a terminal, `cd` into the project folder, and run:

```bash
bash setup.sh
```

This will:
- Verify you have Python 3.10+
- Create a Python virtual environment (`.venv/`)
- Install all required packages
- Create a `.env` file from the template

### 3. Configure credentials

Open `.env` in a text editor:

```bash
nano .env
```

Fill in your credentials (see [Credential Options](#credential-options) below), then save and close (`Ctrl+O`, `Enter`, `Ctrl+X` in nano).

### 4. Run the exporter

```bash
bash run.sh
```

With options:

```bash
bash run.sh --no-diff         # Skip diff comparison
bash run.sh --output-dir DIR  # Custom output directory
```

### 5. Send the results

```bash
cd exports
zip -r latest_export.zip latest/
```

Then email or share `latest_export.zip`.

---

## Setup — Windows (PowerShell)

### 1. Install Python

Open PowerShell and check if Python is installed:

```powershell
python --version
```

If Python is **not installed** or the version is below 3.10, install it using one of these methods:

**Option A — Microsoft Store (easiest):**

```powershell
winget install Python.Python.3.12
```

After installing, **close and reopen PowerShell**, then verify:

```powershell
python --version
```

**Option B — Manual download:**

1. Go to https://www.python.org/downloads/
2. Download the latest Python 3.12+ installer
3. Run the installer — **check "Add python.exe to PATH"** at the bottom of the first screen
4. Click "Install Now"
5. Close and reopen PowerShell, then verify with `python --version`

### 2. Navigate to the project folder

```powershell
cd C:\path\to\ubiquity_query_tool
```

### 3. Create a virtual environment

```powershell
python -m venv .venv
```

### 4. Activate the virtual environment

```powershell
.venv\Scripts\Activate.ps1
```

If you get an error about execution policies, run this first and then try again:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.venv\Scripts\Activate.ps1
```

Your prompt should now show `(.venv)` at the beginning.

### 5. Install dependencies

```powershell
pip install -r requirements.txt
```

### 6. Create and configure the .env file

```powershell
Copy-Item .env.example .env
notepad .env
```

Notepad will open. Fill in your credentials (see [Credential Options](#credential-options) below), save, and close Notepad.

### 7. Run the exporter

```powershell
python main.py --verbose
```

With options:

```powershell
python main.py --no-diff         # Skip diff comparison
python main.py --output-dir DIR  # Custom output directory
```

### 8. Send the results

```powershell
Compress-Archive -Path exports\latest\* -DestinationPath latest_export.zip
```

Then email or share `latest_export.zip`.

### Running it again later

Each time you open a new PowerShell window, you need to activate the virtual environment before running:

```powershell
cd C:\path\to\ubiquity_query_tool
.venv\Scripts\Activate.ps1
python main.py --verbose
```

---

## Credential Options

Open your `.env` file and fill in **at least one** of the following:

### Option A: Local Controller (recommended)

This connects directly to the UniFi controller and gives the richest data — full device details including switch model, firmware version, port tables, PoE status, uptime, and more.

```
UNIFI_CONTROLLER_URL=https://your-controller-address:8443
UNIFI_USERNAME=your_admin_username
UNIFI_PASSWORD=your_admin_password
```

- The URL is the address of your UniFi Network Application (usually port 8443)
- Use a local admin account on the controller
- The tool uses **read-only** API calls — it will not modify anything

### Option B: Cloud API

This connects to unifi.ui.com. Provides host and site information. Device details are only returned if your account is the **owner** of the UniFi host.

```
UNIFI_API_KEY=your_api_key_here
```

To generate an API key:
1. Log in to [unifi.ui.com](https://unifi.ui.com)
2. Go to **Settings** -> **API Keys**
3. Click **Create API Key**, name it, and copy the key

### Using Both

You can set both. The tool will pull host/site data from the cloud API and full device details from the local controller.

---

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
