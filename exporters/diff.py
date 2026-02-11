from __future__ import annotations

import json
from pathlib import Path
from typing import Any


TRACKED_FIELDS = ["firmwareVersion", "ip", "name", "status"]


def _load_devices_from_export(export_dir: Path) -> dict[str, dict[str, Any]]:
    """Load devices from a previous export, keyed by MAC address."""
    inventory_path = export_dir / "full_inventory.json"
    if not inventory_path.exists():
        return {}

    with open(inventory_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    devices_by_mac: dict[str, dict[str, Any]] = {}
    for device in data.get("devices", []):
        mac = device.get("mac", "")
        if mac:
            devices_by_mac[mac] = device
    return devices_by_mac


def _resolve_latest(exports_dir: Path) -> Path | None:
    """Resolve the 'latest' symlink or pointer file to an actual directory."""
    latest = exports_dir / "latest"
    if latest.is_symlink():
        target = latest.resolve()
        if target.is_dir():
            return target
        return None

    # Fallback: pointer file containing directory name
    if latest.is_file():
        dir_name = latest.read_text().strip()
        target = exports_dir / dir_name
        if target.is_dir():
            return target

    return None


def compute_diff(
    current_devices: list[dict[str, Any]],
    exports_dir: Path,
    current_run_dir: Path,
    verbose: bool = False,
) -> dict[str, Any] | None:
    """Compare current devices against the previous export.

    Returns the diff report dict, or None if no previous export exists.
    """
    previous_dir = _resolve_latest(exports_dir)

    # Don't diff against ourselves
    if previous_dir is not None and previous_dir.resolve() == current_run_dir.resolve():
        previous_dir = None

    if previous_dir is None:
        if verbose:
            print("  [Diff] No previous export found. Skipping diff.")
        return None

    if verbose:
        print(f"  [Diff] Comparing against previous export: {previous_dir.name}")

    previous_devices = _load_devices_from_export(previous_dir)
    current_by_mac: dict[str, dict[str, Any]] = {}
    for device in current_devices:
        mac = device.get("mac", "")
        if mac:
            current_by_mac[mac] = device

    previous_macs = set(previous_devices.keys())
    current_macs = set(current_by_mac.keys())

    added_macs = current_macs - previous_macs
    removed_macs = previous_macs - current_macs
    common_macs = current_macs & previous_macs

    added = []
    for mac in sorted(added_macs):
        d = current_by_mac[mac]
        added.append({
            "mac": mac,
            "name": d.get("name", ""),
            "model": d.get("model", ""),
            "ip": d.get("ip", ""),
        })

    removed = []
    for mac in sorted(removed_macs):
        d = previous_devices[mac]
        removed.append({
            "mac": mac,
            "name": d.get("name", ""),
            "model": d.get("model", ""),
            "ip": d.get("ip", ""),
        })

    changed = []
    for mac in sorted(common_macs):
        prev = previous_devices[mac]
        curr = current_by_mac[mac]
        changes: dict[str, Any] = {}
        for field in TRACKED_FIELDS:
            old_val = prev.get(field, "")
            new_val = curr.get(field, "")
            if old_val != new_val:
                changes[field] = {"from": old_val, "to": new_val}
        if changes:
            changed.append({
                "mac": mac,
                "name": curr.get("name", ""),
                "changes": changes,
            })

    report = {
        "previous_export": previous_dir.name,
        "summary": {
            "added": len(added),
            "removed": len(removed),
            "changed": len(changed),
        },
        "added_devices": added,
        "removed_devices": removed,
        "changed_devices": changed,
    }

    return report


def write_diff_json(report: dict[str, Any], run_dir: Path) -> None:
    path = run_dir / "diff_report.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
        f.write("\n")


def write_diff_markdown(report: dict[str, Any], run_dir: Path) -> None:
    lines: list[str] = []
    summary = report["summary"]
    lines.append("# Diff Report")
    lines.append("")
    lines.append(f"Compared against previous export: `{report['previous_export']}`")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- **Added:** {summary['added']}")
    lines.append(f"- **Removed:** {summary['removed']}")
    lines.append(f"- **Changed:** {summary['changed']}")
    lines.append("")

    if report["added_devices"]:
        lines.append("## New Devices")
        lines.append("")
        lines.append("| MAC | Name | Model | IP |")
        lines.append("|-----|------|-------|----|")
        for d in report["added_devices"]:
            lines.append(f"| {d['mac']} | {d['name']} | {d['model']} | {d['ip']} |")
        lines.append("")

    if report["removed_devices"]:
        lines.append("## Removed Devices")
        lines.append("")
        lines.append("| MAC | Name | Model | IP |")
        lines.append("|-----|------|-------|----|")
        for d in report["removed_devices"]:
            lines.append(f"| {d['mac']} | {d['name']} | {d['model']} | {d['ip']} |")
        lines.append("")

    if report["changed_devices"]:
        lines.append("## Changed Devices")
        lines.append("")
        for d in report["changed_devices"]:
            lines.append(f"### {d['name']} (`{d['mac']}`)")
            lines.append("")
            for field, vals in d["changes"].items():
                lines.append(f"- **{field}:** `{vals['from']}` -> `{vals['to']}`")
            lines.append("")

    if summary["added"] == 0 and summary["removed"] == 0 and summary["changed"] == 0:
        lines.append("No changes detected.")
        lines.append("")

    path = run_dir / "diff_report.md"
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
