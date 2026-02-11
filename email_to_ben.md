**Subject: Quick favor — need a UniFi device inventory export from our controller**

Hey Ben,

We're putting together documentation on our network infrastructure across the Molecular sites and need a full device inventory export from the UniFi controller (wifi.kstoneonline.com). I built a small read-only tool that pulls all the device data (switches, APs, gateways — models, firmware, port details, etc.) and saves it to JSON files. It won't modify anything on the controller.

The tool and full instructions are here: https://github.com/moleculardesigns/ubiquity_query_tool

It takes about 5 minutes. The short version:

**1. Clone the repo and set up**

```
git clone https://github.com/moleculardesigns/ubiquity_query_tool.git
cd ubiquity_query_tool
```

On Linux/WSL: `bash setup.sh`

On Windows PowerShell: `python -m venv .venv && .venv\Scripts\Activate.ps1 && pip install -r requirements.txt && Copy-Item .env.example .env`

**2. Add your controller credentials**

Edit the `.env` file (`nano .env` on Linux, `notepad .env` on Windows) and fill in:

```
UNIFI_CONTROLLER_URL=https://wifi.kstoneonline.com:8443
UNIFI_USERNAME=your_admin_username
UNIFI_PASSWORD=your_admin_password
```

**3. Run it**

Linux/WSL: `bash run.sh`

Windows PowerShell: `python main.py --verbose`

**4. Send me the results**

Linux/WSL: `cd exports && zip -r latest_export.zip latest/`

Windows PowerShell: `Compress-Archive -Path exports\latest\* -DestinationPath latest_export.zip`

Then email or share `latest_export.zip` with me.

---

The README on the repo has detailed step-by-step instructions for both Linux/WSL and Windows if you need them, including how to install Python if it's not already on the machine.

Security-wise: the tool makes read-only API calls only, and your credentials stay in the local `.env` file on your machine (gitignored, never sent anywhere except to the controller itself).

Let me know if you have any questions or if you'd rather just give me temporary credentials and I can run it myself. Happy to jump on a call if that's easier.

Thanks!
