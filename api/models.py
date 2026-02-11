from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Host:
    id: str
    hardware_id: str = ""
    type: str = ""
    name: str = ""
    ip_address: str = ""
    firmware_version: str = ""
    is_setup: bool = False
    is_managed: bool = False
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Host:
        return cls(
            id=data.get("id", ""),
            hardware_id=data.get("hardwareId", ""),
            type=data.get("type", ""),
            name=data.get("reportedState", {}).get("name", ""),
            ip_address=data.get("reportedState", {}).get("ipAddress", ""),
            firmware_version=data.get("reportedState", {}).get("firmwareVersion", ""),
            is_setup=data.get("isSetup", False),
            is_managed=data.get("isManaged", False),
            raw=data,
        )


@dataclass
class Site:
    id: str
    name: str = ""
    host_id: str = ""
    device_count: int = 0
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Site:
        meta = data.get("meta", {})
        stats = data.get("statistics", {}).get("counts", {})
        return cls(
            id=data.get("siteId", data.get("id", "")),
            name=meta.get("desc", data.get("siteName", data.get("name", ""))),
            host_id=data.get("hostId", ""),
            device_count=stats.get("totalDevice", data.get("deviceCount", 0)),
            raw=data,
        )


@dataclass
class Device:
    id: str
    mac: str = ""
    name: str = ""
    model: str = ""
    type: str = ""
    ip: str = ""
    firmware_version: str = ""
    status: str = ""
    site_id: str = ""
    host_id: str = ""
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Device:
        return cls(
            id=data.get("id", ""),
            mac=data.get("mac", ""),
            name=data.get("name", ""),
            model=data.get("model", ""),
            type=data.get("type", ""),
            ip=data.get("ip", ""),
            firmware_version=data.get("firmwareVersion", ""),
            status=data.get("status", ""),
            site_id=data.get("siteId", ""),
            host_id=data.get("hostId", ""),
            raw=data,
        )

    @classmethod
    def from_local_api(cls, data: dict[str, Any]) -> Device:
        """Parse device data from the local controller API (stat/device).

        The local API returns much richer data including port tables,
        uptime, connected clients, model details, etc.
        """
        # State: 1 = connected, 0 = disconnected
        state = data.get("state", 0)
        status = "online" if state == 1 else "offline"

        return cls(
            id=data.get("_id", data.get("device_id", "")),
            mac=data.get("mac", ""),
            name=data.get("name", ""),
            model=data.get("model", ""),
            type=data.get("type", ""),
            ip=data.get("ip", ""),
            firmware_version=data.get("version", ""),
            status=status,
            site_id=data.get("site_id", ""),
            host_id="",
            raw=data,
        )
