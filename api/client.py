from __future__ import annotations

import time
import urllib3
from typing import Any

import requests

from api.models import Device, Host, Site

# Suppress InsecureRequestWarning for local controllers with self-signed certs
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class APIError(Exception):
    """Raised when the UniFi API returns an unexpected error."""


class AuthenticationError(APIError):
    """Raised when the API key is invalid or missing."""


# ---------------------------------------------------------------------------
# Cloud Site Manager API (api.ui.com)
# ---------------------------------------------------------------------------

class UniFiClient:
    BASE_URL = "https://api.ui.com"
    DEFAULT_TIMEOUT = 30

    def __init__(self, api_key: str, verbose: bool = False):
        self.session = requests.Session()
        self.session.headers.update({
            "X-API-KEY": api_key,
            "Accept": "application/json",
        })
        self.verbose = verbose

    def _log(self, message: str) -> None:
        if self.verbose:
            print(f"  [Cloud API] {message}")

    def _paginate(self, endpoint: str) -> list[dict[str, Any]]:
        """Fetch all pages from an endpoint, handling rate limits."""
        all_items: list[dict[str, Any]] = []
        params: dict[str, Any] = {}
        page = 1

        while True:
            self._log(f"Fetching page {page} of {endpoint}")

            url = f"{self.BASE_URL}{endpoint}"
            try:
                resp = self.session.get(url, params=params, timeout=self.DEFAULT_TIMEOUT)
            except requests.ConnectionError as exc:
                raise APIError(f"Connection error reaching {url}: {exc}") from exc
            except requests.Timeout as exc:
                raise APIError(f"Request timed out for {url}") from exc

            # Handle rate limiting
            if resp.status_code == 429:
                retry_after = int(resp.headers.get("Retry-After", "5"))
                self._log(f"Rate limited. Waiting {retry_after}s before retry...")
                time.sleep(retry_after)
                continue

            if resp.status_code == 401:
                raise AuthenticationError(
                    "Authentication failed. Check that your UNIFI_API_KEY is valid."
                )
            if resp.status_code == 403:
                raise AuthenticationError(
                    "Access forbidden. Your API key may lack the required permissions."
                )
            if resp.status_code != 200:
                raise APIError(
                    f"API returned status {resp.status_code} for {endpoint}: {resp.text[:500]}"
                )

            data = resp.json()

            if isinstance(data, list):
                items = data
            elif isinstance(data, dict):
                items = data.get("data", [])
            else:
                break

            all_items.extend(items)
            self._log(f"  Got {len(items)} items (total: {len(all_items)})")

            if not isinstance(data, dict):
                break

            # Handle nextToken-style pagination
            next_token = data.get("nextToken")
            if next_token:
                params["nextToken"] = next_token
                page += 1
                continue

            # Handle offset-style pagination
            total = data.get("totalCount") or data.get("total")
            offset = data.get("offset", 0)
            count = data.get("count", len(items))
            if total is not None and offset + count < total:
                params["offset"] = offset + count
                page += 1
                continue

            break

        return all_items

    def get_hosts(self) -> list[Host]:
        raw_hosts = self._paginate("/v1/hosts")
        return [Host.from_api(h) for h in raw_hosts]

    def get_sites(self) -> list[Site]:
        raw_sites = self._paginate("/v1/sites")
        return [Site.from_api(s) for s in raw_sites]

    def get_devices(self) -> list[Device]:
        raw_devices = self._paginate("/v1/devices")
        return [Device.from_api(d) for d in raw_devices]


# ---------------------------------------------------------------------------
# Local Controller API (direct connection to UniFi controller)
# ---------------------------------------------------------------------------

class LocalUniFiClient:
    DEFAULT_TIMEOUT = 30

    def __init__(self, base_url: str, username: str, password: str, verbose: bool = False):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.verbose = verbose
        self.session = requests.Session()
        self._logged_in = False

    def _log(self, message: str) -> None:
        if self.verbose:
            print(f"  [Local API] {message}")

    def login(self) -> None:
        url = f"{self.base_url}/api/login"
        self._log(f"Authenticating to {self.base_url}")
        try:
            resp = self.session.post(
                url,
                json={"username": self.username, "password": self.password},
                verify=False,
                timeout=self.DEFAULT_TIMEOUT,
            )
        except requests.ConnectionError as exc:
            raise APIError(
                f"Cannot connect to controller at {self.base_url}. "
                f"Verify the URL is correct and the controller is reachable: {exc}"
            ) from exc
        except requests.Timeout as exc:
            raise APIError(f"Connection to {self.base_url} timed out") from exc

        if resp.status_code == 400:
            raise AuthenticationError(
                "Login failed. Check your UNIFI_USERNAME and UNIFI_PASSWORD."
            )
        if resp.status_code != 200:
            raise APIError(
                f"Login returned status {resp.status_code}: {resp.text[:500]}"
            )

        self._logged_in = True
        self._log("Authenticated successfully")

    def logout(self) -> None:
        if self._logged_in:
            try:
                self.session.post(
                    f"{self.base_url}/api/logout",
                    verify=False,
                    timeout=10,
                )
            except requests.RequestException:
                pass
            self._logged_in = False

    def _get(self, endpoint: str) -> list[dict[str, Any]]:
        if not self._logged_in:
            self.login()

        url = f"{self.base_url}{endpoint}"
        self._log(f"GET {endpoint}")

        try:
            resp = self.session.get(url, verify=False, timeout=self.DEFAULT_TIMEOUT)
        except requests.ConnectionError as exc:
            raise APIError(f"Connection error: {exc}") from exc
        except requests.Timeout as exc:
            raise APIError(f"Request timed out for {endpoint}") from exc

        if resp.status_code == 401:
            # Session may have expired — try re-login once
            self._log("Session expired, re-authenticating...")
            self._logged_in = False
            self.login()
            resp = self.session.get(url, verify=False, timeout=self.DEFAULT_TIMEOUT)

        if resp.status_code != 200:
            raise APIError(
                f"Controller returned status {resp.status_code} for {endpoint}: {resp.text[:500]}"
            )

        data = resp.json()
        return data.get("data", [])

    def get_sites(self) -> list[dict[str, Any]]:
        """Get all sites from the local controller."""
        return self._get("/api/self/sites")

    def get_devices(self, site_name: str = "default") -> list[dict[str, Any]]:
        """Get all devices for a site with full detail (model, ports, firmware, etc.)."""
        return self._get(f"/api/s/{site_name}/stat/device")

    def get_all_devices(self) -> dict[str, list[dict[str, Any]]]:
        """Get devices across all sites. Returns {site_name: [devices]}."""
        sites = self.get_sites()
        self._log(f"Found {len(sites)} site(s) on controller")

        all_devices: dict[str, list[dict[str, Any]]] = {}
        for site in sites:
            site_name = site.get("name", "default")
            site_desc = site.get("desc", site_name)
            devices = self.get_devices(site_name)
            all_devices[site_name] = devices
            self._log(f"  Site '{site_desc}': {len(devices)} device(s)")

        return all_devices
