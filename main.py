#!/usr/bin/env python3
"""UniFi Network Inventory Exporter — CLI entry point."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from api.client import APIError, AuthenticationError, LocalUniFiClient, UniFiClient
from exporters.diff import compute_diff, write_diff_json, write_diff_markdown
from exporters.json_exporter import export_data, update_latest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Query the UniFi Site Manager API and export device inventory data.",
    )
    parser.add_argument(
        "--output-dir",
        default="exports",
        help="Override the default exports/ directory (default: exports)",
    )
    parser.add_argument(
        "--no-diff",
        action="store_true",
        help="Skip diff comparison against the previous export",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Detailed console output during execution",
    )
    return parser.parse_args()


def _check_env() -> dict[str, str]:
    """Read and validate environment variables. Returns config dict."""
    config: dict[str, str] = {}

    config["api_key"] = os.environ.get("UNIFI_API_KEY", "").strip()
    config["controller_url"] = os.environ.get("UNIFI_CONTROLLER_URL", "").strip()
    config["username"] = os.environ.get("UNIFI_USERNAME", "").strip()
    config["password"] = os.environ.get("UNIFI_PASSWORD", "").strip()

    has_cloud = bool(config["api_key"])
    has_local = bool(config["controller_url"])

    if not has_cloud and not has_local:
        print(
            "Error: No credentials configured.\n"
            "\n"
            "Set up at least one of the following in your .env file:\n"
            "\n"
            "  Option A — Cloud API (unifi.ui.com):\n"
            "    UNIFI_API_KEY=your_api_key_here\n"
            "\n"
            "  Option B — Local Controller (recommended for full device details):\n"
            "    UNIFI_CONTROLLER_URL=https://your-controller:8443\n"
            "    UNIFI_USERNAME=your_username\n"
            "    UNIFI_PASSWORD=your_password\n"
            "\n"
            "  You can set both for the most complete data.\n"
            "\n"
            "  See README.md for setup instructions.",
            file=sys.stderr,
        )
        sys.exit(1)

    if has_local and (not config["username"] or not config["password"]):
        print(
            "Error: UNIFI_CONTROLLER_URL is set but UNIFI_USERNAME and/or\n"
            "UNIFI_PASSWORD are missing. All three are required for local\n"
            "controller access.",
            file=sys.stderr,
        )
        sys.exit(1)

    return config


def main() -> int:
    load_dotenv()
    args = parse_args()
    config = _check_env()

    hosts = []
    sites = []
    cloud_devices = []
    local_devices_raw: list[dict] = []

    # --- Cloud API -----------------------------------------------------------
    if config["api_key"]:
        cloud = UniFiClient(config["api_key"], verbose=args.verbose)
        try:
            print("Fetching data from UniFi Cloud API (api.ui.com)...")
            if args.verbose:
                print()

            hosts = cloud.get_hosts()
            if args.verbose:
                print(f"  Found {len(hosts)} host(s)")

            sites = cloud.get_sites()
            if args.verbose:
                print(f"  Found {len(sites)} site(s)")

            cloud_devices = cloud.get_devices()
            if args.verbose:
                print(f"  Found {len(cloud_devices)} device(s) via cloud")
                print()

        except AuthenticationError as exc:
            print(f"Cloud API authentication error: {exc}", file=sys.stderr)
            return 1
        except APIError as exc:
            print(f"Cloud API error: {exc}", file=sys.stderr)
            return 1

    # --- Local Controller API ------------------------------------------------
    local_client: LocalUniFiClient | None = None
    if config["controller_url"]:
        local_client = LocalUniFiClient(
            base_url=config["controller_url"],
            username=config["username"],
            password=config["password"],
            verbose=args.verbose,
        )
        try:
            print(f"Fetching data from local controller ({config['controller_url']})...")
            if args.verbose:
                print()

            local_client.login()
            devices_by_site = local_client.get_all_devices()

            for site_devices in devices_by_site.values():
                local_devices_raw.extend(site_devices)

            if args.verbose:
                print(f"  Total: {len(local_devices_raw)} device(s) via local controller")
                print()

        except AuthenticationError as exc:
            print(f"Local controller authentication error: {exc}", file=sys.stderr)
            return 1
        except APIError as exc:
            print(f"Local controller error: {exc}", file=sys.stderr)
            return 1
        finally:
            if local_client:
                local_client.logout()

    # --- Merge and export ----------------------------------------------------
    # Prefer local controller device data (much richer) over cloud data
    if local_devices_raw:
        from api.models import Device
        devices = [Device.from_local_api(d) for d in local_devices_raw]
        device_source = "local controller"
    else:
        devices = cloud_devices
        device_source = "cloud API"

    run_dir = export_data(
        hosts, sites, devices,
        local_devices_raw=local_devices_raw if local_devices_raw else None,
        output_dir=args.output_dir,
        verbose=args.verbose,
    )

    # Diff tracking (must run before updating latest symlink)
    diff_summary = ""
    if not args.no_diff:
        exports_dir = Path(args.output_dir)
        current_device_dicts = [d.raw for d in devices]
        report = compute_diff(current_device_dicts, exports_dir, run_dir, verbose=args.verbose)
        if report is not None:
            write_diff_json(report, run_dir)
            write_diff_markdown(report, run_dir)
            s = report["summary"]
            diff_summary = (
                f"  Diff: {s['added']} added, {s['removed']} removed, {s['changed']} changed"
            )
        else:
            diff_summary = "  Diff: skipped (no previous export)"
    else:
        diff_summary = "  Diff: skipped (--no-diff)"

    # Update latest symlink after diff comparison
    update_latest(args.output_dir, run_dir)

    # Print summary
    print()
    print("Export complete!")
    print(f"  Output:  {run_dir}")
    print(f"  Hosts:   {len(hosts)}")
    print(f"  Sites:   {len(sites)}")
    print(f"  Devices: {len(devices)} (from {device_source})")
    print(f"  {diff_summary}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
