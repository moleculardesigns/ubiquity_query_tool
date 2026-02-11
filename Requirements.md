# Project: UniFi Network Inventory Exporter

Build a Python CLI tool that queries the official UniFi Site Manager API and exports device inventory data into structured files optimized for use as AI context documents.

## Environment

- Python 3.10+ running in WSL
- Use `requests` library for HTTP calls
- Use `python-dotenv` for environment variable management
- Create a `requirements.txt` with all dependencies
- Create a `.env.example` file with placeholder values showing required variables
- Create a `.env` file entry in `.gitignore`
- The `.env` file should store: `UNIFI_API_KEY` (the API key generated from unifi.ui.com)
- Include a README.md with setup instructions, how to generate the API key, and usage examples

## API Details

- Base URL: `https://api.ui.com`
- Authentication: API key passed in the `X-API-KEY` header
- Endpoints to query:
  - `GET /ea/hosts` returns all UniFi consoles/controllers
  - `GET /ea/sites` returns all managed sites
  - `GET /ea/devices` returns all managed devices across all sites
- The API returns paginated results. Handle pagination by following `nextToken` or `offset` values in responses until all results are retrieved. There are approximately 5 sites, but device counts may be higher.
- Respect rate limiting. If a 429 response is received, read the `Retry-After` header and wait before retrying.

## Output Structure

Create an `exports/` directory with timestamped subdirectories for each run, like `exports/2025-02-11T14-30-00/`. Inside each run directory, create:

- `hosts.json` containing all UniFi console/controller data
- `sites.json` containing all site summary data
- One file per site named `site_{site_name_slugified}.json` containing the site metadata and all devices belonging to that site, nested together. Slugify the site name to create safe filenames (e.g., "Molecular | 2PPark 1st Floor" becomes `site_molecular_2ppark_1st_floor.json`).
- `full_inventory.json` containing the complete combined dataset (all hosts, sites, and devices) as a single reference file
- Each JSON file should be pretty-printed with 2-space indentation for readability

## Diff Tracking

- Maintain a `exports/latest/` symlink (or copy) that always points to the most recent export run
- When a new export runs, compare it against the previous `latest/` export
- Generate a `diff_report.json` in the new run directory that captures:
  - New devices (present in current but not previous, matched by MAC address)
  - Removed devices (present in previous but not current)
  - Changed devices (same MAC but different firmware version, IP, name, or status)
  - Summary counts of additions, removals, and changes
- Also generate a human-readable `diff_report.md` with the same information formatted in Markdown
- If no previous export exists (first run), skip diff generation and note it in the console output

## CLI Interface

- Main entry point: `python main.py`
- Optional flags:
  - `--output-dir` to override the default `exports/` directory
  - `--no-diff` to skip diff comparison
  - `--verbose` for detailed console output during execution
- Print a summary to console after each run showing: number of hosts, sites, and devices found, plus diff summary if applicable

## Code Structure

- `main.py` as the entry point
- `api/client.py` containing the UniFi API client class with methods for each endpoint, pagination handling, and rate limit handling
- `api/models.py` for any data classes or type definitions
- `exporters/json_exporter.py` for file output logic
- `exporters/diff.py` for diff comparison logic
- `utils/` for helpers like slugify, timestamp formatting
- Keep the code modular so that additional API endpoints (like local controller config APIs for VLANs, SSIDs, and firewall rules) can be added later without restructuring

## Error Handling

- Graceful handling of network errors, authentication failures, and unexpected API responses
- If the API key is missing from `.env`, print a clear error message explaining how to set it up
- Log errors to console with enough detail to troubleshoot

## Important Notes

- The official Site Manager API is read-only, so there is no risk of modifying the UniFi environment
- This project will be extended later to also query individual site controller APIs for network configuration data (VLANs, WiFi SSIDs, firewall rules). Design the code structure with this future expansion in mind.
- Do not hardcode any credentials or API keys. Everything sensitive goes in `.env`.