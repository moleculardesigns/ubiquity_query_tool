# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Python CLI tool that queries UniFi APIs and exports device inventory data into structured JSON files. Supports two data sources:

1. **Cloud API** (`api.ui.com`) — hosts, sites, basic device info (requires owner-level access for devices)
2. **Local Controller API** (direct connection) — full device details including switch ports, PoE, firmware, AP radios, etc.

Both are read-only. The local controller is managed by Keystone (MSP) at `wifi.kstoneonline.com:8443`.

## Development Environment

- Python 3.10+ running in WSL/Linux
- Virtual environment: `bash setup.sh` creates `.venv/`, installs deps
- Run: `bash run.sh` (or `.venv/bin/python3 main.py --verbose`)
- Config via `.env` file (see `.env.example`)

## Architecture

```
main.py                          # CLI entry point — orchestrates cloud + local API calls
api/
  client.py                      # UniFiClient (cloud) + LocalUniFiClient (controller)
  models.py                      # Dataclasses: Host, Site, Device (from_api + from_local_api)
exporters/
  json_exporter.py               # Timestamped export dirs, per-site files, local_devices.json
  diff.py                        # MAC-based diff engine, JSON + Markdown reports
utils/helpers.py                 # slugify_site_name(), make_timestamp()
setup.sh                         # One-command environment setup (venv + deps + .env)
run.sh                           # Convenience wrapper to run via venv
```

## Two API Clients

**UniFiClient** (cloud): `X-API-KEY` header auth, paginated (`nextToken`/`offset`), rate-limit handling (429 + `Retry-After`). Endpoints: `/v1/hosts`, `/v1/sites`, `/v1/devices`.

**LocalUniFiClient** (controller): Session auth via `POST /api/login`, self-signed cert handling (`verify=False`). Fetches all sites via `/api/self/sites`, then per-site device data via `/api/s/{name}/stat/device`. Auto re-login on session expiry. Always calls `logout()` on completion.

## Data Flow

1. Cloud API fetches hosts + sites (+ devices if owner)
2. Local controller fetches rich device data per site
3. Local device data preferred over cloud when both available
4. Export writes timestamped directory, then diff runs against previous `latest`, then symlink updates

## Output Files (per export run)

| File | Content |
|------|---------|
| `hosts.json` | UniFi consoles/controllers (cloud API) |
| `sites.json` | Site summaries (cloud API) |
| `site_{slug}.json` | Per-site metadata + nested devices |
| `full_inventory.json` | Combined dataset |
| `local_devices.json` | Full device details from local controller |
| `diff_report.json` | Machine-readable change summary |
| `diff_report.md` | Human-readable change summary |

## Key Details

- Site names come from `meta.desc` in the cloud API response (not `siteName` or `name`)
- Device count comes from `statistics.counts.totalDevice`
- Diff runs *before* `latest` symlink is updated (otherwise it diffs against itself)
- Local controller uses self-signed certs — `verify=False` and urllib3 warnings suppressed
- `.env`, `exports/`, `.venv/` are all gitignored
