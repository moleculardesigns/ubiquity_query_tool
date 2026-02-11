**Subject: Quick favor — need a UniFi device inventory export from our controller**

Hey Ben,

We're working on documenting our network infrastructure across all the Molecular sites and I need a full device inventory export from the UniFi controller you manage for us (wifi.kstoneonline.com).

I put together a small read-only tool that connects to the controller's API, pulls all the device data (switches, APs, gateways — model info, firmware versions, port details, etc.), and saves it to JSON files. It doesn't modify anything on the controller — strictly read-only GET requests.

It takes about 5 minutes to set up and run. Here's what you'd need to do:

---

### What You Need

- A Linux machine or WSL (Windows Subsystem for Linux)
- Python 3.10+ installed (`python3 --version` to check)
- An admin account on the UniFi controller

### Steps

**1. Get the tool files**

I'll send you the project folder (or you can pull it from wherever we share it). Once you have it, open a terminal and `cd` into the folder.

**2. Run the setup script**

```bash
bash setup.sh
```

This creates a Python virtual environment and installs the dependencies. It only takes a few seconds.

**3. Add your credentials**

The setup script creates a `.env` file. Open it:

```bash
nano .env
```

Fill in the local controller fields:

```
UNIFI_CONTROLLER_URL=https://wifi.kstoneonline.com:8443
UNIFI_USERNAME=your_admin_username
UNIFI_PASSWORD=your_admin_password
```

Save and close (in nano: `Ctrl+O`, `Enter`, `Ctrl+X`).

**4. Run it**

```bash
bash run.sh
```

It will connect to the controller, pull device data from all sites, and write everything to an `exports/` folder.

**5. Send me the results**

```bash
cd exports
zip -r latest_export.zip latest/
```

Then just email or share `latest_export.zip` with me.

---

### What the tool pulls

For each device (switch, AP, gateway) across all sites:
- Device name, model, MAC address, IP address
- Firmware version
- Online/offline status, uptime
- Switch port details (speed, PoE status, link state)
- AP radio details (channel, TX power)
- Connected clients info

All of this is data that's already visible in the UniFi dashboard — the tool just exports it to files so I can work with it.

### Security notes

- The tool makes **read-only** API calls only — it cannot change any settings
- Your credentials stay in the local `.env` file on your machine — they are never sent anywhere except to the controller itself
- The `.env` file is in `.gitignore` so it won't accidentally get committed anywhere

Let me know if you have any questions or if you'd rather just give me temporary credentials and I can run it myself. Happy to jump on a call if that's easier.

Thanks!
