from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from api.models import Device, Host, Site
from utils.helpers import make_timestamp, slugify_site_name


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def _update_latest_symlink(exports_dir: Path, run_dir: Path) -> None:
    latest = exports_dir / "latest"
    # Remove existing symlink/directory
    if latest.is_symlink() or latest.exists():
        if latest.is_symlink():
            latest.unlink()
        else:
            # On Windows/WSL, symlinks may not always work — fall back is handled by caller
            latest.unlink()
    try:
        latest.symlink_to(run_dir.name)
    except OSError:
        # If symlinks aren't supported, write a pointer file instead
        with open(latest, "w") as f:
            f.write(run_dir.name)


def export_data(
    hosts: list[Host],
    sites: list[Site],
    devices: list[Device],
    local_devices_raw: list[dict[str, Any]] | None = None,
    output_dir: str = "exports",
    verbose: bool = False,
) -> Path:
    """Export all data to a timestamped directory. Returns the run directory path."""
    exports_dir = Path(output_dir)
    timestamp = make_timestamp()
    run_dir = exports_dir / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)

    if verbose:
        print(f"  [Export] Writing to {run_dir}")

    file_count = 0

    # hosts.json
    if hosts:
        _write_json(run_dir / "hosts.json", [h.raw for h in hosts])
        file_count += 1

    # sites.json
    if sites:
        _write_json(run_dir / "sites.json", [s.raw for s in sites])
        file_count += 1

    # Per-site files: site_{slug}.json
    devices_by_site: dict[str, list[dict]] = {}
    for device in devices:
        devices_by_site.setdefault(device.site_id, []).append(device.raw)

    for site in sites:
        slug = slugify_site_name(site.name) if site.name else site.id
        site_data = {
            "site": site.raw,
            "devices": devices_by_site.get(site.id, []),
        }
        _write_json(run_dir / f"site_{slug}.json", site_data)
        file_count += 1

    # full_inventory.json
    full_inventory: dict[str, Any] = {
        "hosts": [h.raw for h in hosts],
        "sites": [s.raw for s in sites],
        "devices": [d.raw for d in devices],
    }
    _write_json(run_dir / "full_inventory.json", full_inventory)
    file_count += 1

    # local_devices.json — full-detail device data from local controller
    if local_devices_raw:
        _write_json(run_dir / "local_devices.json", local_devices_raw)
        file_count += 1

    if verbose:
        print(f"  [Export] Wrote {file_count} files")

    return run_dir


def update_latest(output_dir: str, run_dir: Path) -> None:
    """Update the latest symlink to point to the given run directory."""
    _update_latest_symlink(Path(output_dir), run_dir)
