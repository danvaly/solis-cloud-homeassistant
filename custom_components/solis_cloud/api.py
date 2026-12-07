"""Solis Cloud API client."""
import hashlib
import hmac
import base64
import json
import logging
import time
from datetime import datetime, timezone
from typing import Any

import requests

from .const import CID_STORAGE_MODE, CONTROL_CIDS

_LOGGER = logging.getLogger(__name__)


class SolisCloudAPI:
    """Solis Cloud API client."""

    def __init__(self, key_id: str, secret: str, username: str = "") -> None:
        """Initialize the API client."""
        self.key_id = key_id
        self.secret = secret
        self.username = username
        self.base_url = "https://www.soliscloud.com:13333"
        self._session = requests.Session()

    def _post(self, endpoint: str, payload: dict) -> dict[str, Any]:
        """Make an authenticated POST request to the Solis Cloud API."""
        url = f"{self.base_url}{endpoint}"
        body = json.dumps(payload, separators=(',', ':'))
        content_md5 = base64.b64encode(
            hashlib.md5(body.encode('utf-8')).digest()
        ).decode('utf-8')
        date_str = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")

        # HMAC-SHA1 signature (content type without charset)
        string_to_sign = f"POST\n{content_md5}\napplication/json\n{date_str}\n{endpoint}"
        signature = base64.b64encode(
            hmac.new(
                self.secret.encode('utf-8'),
                msg=string_to_sign.encode('utf-8'),
                digestmod=hashlib.sha1,
            ).digest()
        ).decode('utf-8')

        headers = {
            "Content-Type": "application/json;charset=UTF-8",
            "Content-MD5": content_md5,
            "Time": date_str,
            "Authorization": f"API {self.key_id}:{signature}",
        }

        _LOGGER.debug("POST %s", endpoint)
        response = self._session.post(url, data=body, headers=headers, timeout=30)
        response.raise_for_status()

        data = response.json()
        if data.get("success") is not True:
            raise SolisAPIError(data.get("message", "Unknown error"))

        return data.get("data", {})

    def get_inverter_data(self) -> dict[str, Any]:
        """Get inverter data from Solis Cloud."""
        station_data = self._post("/v1/api/userStationList", {"pageNo": "1", "pageSize": "10"})
        stations = station_data.get("page", {}).get("records", [])

        if not stations:
            _LOGGER.warning("No stations found for this user")
            return {"records": []}

        all_inverters = []
        for station in stations:
            station_id = station.get("id")
            station_name = station.get("stationName", "Solis")

            inverters = self._get_station_inverters(station_id)
            for inv in inverters:
                inv["stationName"] = station_name
                inverter_id = inv.get("id")
                inverter_sn = inv.get("inverterSn")
                if inverter_id and inverter_sn:
                    details = self._get_inverter_detail(inverter_id, inverter_sn)
                    if details:
                        inv.update(details)
                    inv["_control"] = self.read_control_values(inverter_sn)
            all_inverters.extend(inverters)

        _LOGGER.debug("Retrieved %d inverter(s) with details", len(all_inverters))
        return {"records": all_inverters}

    def _get_station_inverters(self, station_id: str) -> list[dict[str, Any]]:
        """Get inverters for a specific station."""
        try:
            data = self._post("/v1/api/inverterList", {"stationId": str(station_id)})
            return data.get("page", {}).get("records", [])
        except Exception as e:
            _LOGGER.warning("Error getting inverters for station %s: %s", station_id, e)
            return []

    def _get_inverter_detail(self, inverter_id: str, inverter_sn: str) -> dict[str, Any]:
        """Get detailed inverter data."""
        try:
            return self._post("/v1/api/inverterDetail", {"id": str(inverter_id), "sn": str(inverter_sn)})
        except Exception as e:
            _LOGGER.warning("Error getting inverter detail for %s: %s", inverter_sn, e)
            return {}


    # ------------------------------------------------------------------
    # Device control API (requires "Device Control API" access on the key)
    # ------------------------------------------------------------------

    def read_setting(self, inverter_sn: str, cid: int) -> str | None:
        """Read one setting (command id) from the inverter."""
        data = self._post("/v2/api/atRead", {"inverterSn": str(inverter_sn), "cid": cid})
        if isinstance(data, dict):
            msg = data.get("msg")
            return None if msg is None else str(msg)
        return None

    def read_control_values(self, inverter_sn: str) -> dict[int, int]:
        """Read all supported control settings; missing ones are left out."""
        values: dict[int, int] = {}
        for cid in CONTROL_CIDS:
            try:
                raw = self.read_setting(inverter_sn, cid)
            except Exception as err:  # control API may be disabled for this key
                _LOGGER.debug("Cannot read cid %s for %s: %s", cid, inverter_sn, err)
                continue
            parsed = _parse_int(raw)
            if parsed is None:
                _LOGGER.debug("Unparsable value %r for cid %s on %s", raw, cid, inverter_sn)
                continue
            values[cid] = parsed
            time.sleep(0.3)  # stay well under the API rate limit
        return values

    def write_setting(self, inverter_sn: str, cid: int, value: int | str) -> None:
        """Write one setting (command id) to the inverter."""
        _LOGGER.info("Writing cid %s = %s to inverter %s", cid, value, inverter_sn)
        data = self._post(
            "/v2/api/control",
            {"inverterSn": str(inverter_sn), "cid": cid, "value": str(value)},
        )
        results = data if isinstance(data, list) else [data] if isinstance(data, dict) else []
        for item in results:
            code = item.get("code") if isinstance(item, dict) else None
            if code not in (None, 0, "0"):
                raise SolisAPIError(
                    f"Inverter rejected cid {cid}={value}: {item.get('msg', code)}"
                )

    def update_storage_mode_bits(self, inverter_sn: str, set_mask: int, clear_mask: int) -> int:
        """Read-modify-write the storage mode bit field; returns the new value.

        The value is read fresh from the inverter so other bits are never
        overwritten with a stale value.
        """
        current = _parse_int(self.read_setting(inverter_sn, CID_STORAGE_MODE))
        if current is None:
            raise SolisAPIError("Could not read current storage mode from inverter")
        new = (current & ~clear_mask) | set_mask
        if new != current:
            self.write_setting(inverter_sn, CID_STORAGE_MODE, new)
        return new


def _parse_int(raw: Any) -> int | None:
    """Parse an integer setting value as returned by atRead."""
    if raw is None:
        return None
    try:
        return int(float(str(raw).strip()))
    except (TypeError, ValueError):
        return None


class SolisAPIError(Exception):
    """Raised when the Solis Cloud API returns an error."""
