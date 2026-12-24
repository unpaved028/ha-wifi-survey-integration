"""Client for the WiFi Survey app API. No Home Assistant imports, so it can be tested on its own."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import aiohttp

MEASUREMENT_TIMEOUT_S = 240   # a run takes about one minute (router mesh plus Shelly scans)
BANDS = {"coverage": "2.4", "coverage5": "5"}


class WifiSurveyError(Exception):
    """The app could not be reached or answered with an error."""


class WifiSurveyAuthError(WifiSurveyError):
    """The app asks for an access key (app 1.16.0 or newer) and ours is missing or wrong."""


@dataclass
class FloorCoverage:
    floor_id: str
    name: str
    level: int
    band: str                 # "2.4" or "5"
    good: int | None          # share of the house area in percent
    sufficient: int | None
    weak: int | None
    area_m2: float | None
    error: str | None = None


@dataclass
class Summary:
    version: str
    measured_at: str | None
    floors: list[FloorCoverage] = field(default_factory=list)
    findings_warn: int = 0
    findings_total: int = 0
    steps_done: int | None = None
    steps_todo: int | None = None


def parse_evaluation(data: dict[str, Any]) -> tuple[str | None, list[FloorCoverage], int, int]:
    """Coverage per floor and band, plus the number of findings (all, and warnings or errors)."""
    floors: list[FloorCoverage] = []
    for f in data.get("floors", []):
        for key, band in BANDS.items():
            cov = f.get(key)
            if not cov and not f.get("error"):
                continue      # e.g. no access point on 5 GHz
            cov = cov or {}
            floors.append(FloorCoverage(
                floor_id=f["id"], name=f.get("name", f["id"]), level=f.get("level", 0), band=band,
                good=cov.get("gut"), sufficient=cov.get("ausreichend"), weak=cov.get("schwach"),
                area_m2=cov.get("flaeche_m2"), error=f.get("error")))
    findings = data.get("findings", [])
    warn = sum(1 for x in findings if x.get("level") in ("warn", "error"))
    return data.get("measured_at"), floors, len(findings), warn


class WifiSurveyClient:
    def __init__(self, session: aiohttp.ClientSession, url: str, access_key: str | None = None) -> None:
        self._session = session
        self._headers = {"Authorization": f"Bearer {access_key}"} if access_key else {}
        self.url = url.rstrip("/")

    async def _request(self, method: str, path: str, timeout: float = 60, **kw: Any) -> Any:
        try:
            async with self._session.request(method, self.url + path, headers=self._headers,
                                             timeout=aiohttp.ClientTimeout(total=timeout), **kw) as r:
                if r.status == 401:
                    raise WifiSurveyAuthError(f"{method} {path}: access key missing or wrong")
                if r.status >= 400:
                    detail = (await r.text())[:300]
                    raise WifiSurveyError(f"{method} {path}: HTTP {r.status} {detail}")
                return await r.json()
        except (aiohttp.ClientError, TimeoutError) as e:
            raise WifiSurveyError(f"{method} {path}: {e}") from e

    async def info(self) -> dict[str, Any]:
        return await self._request("GET", "/api/info", timeout=10)

    async def summary(self) -> Summary:
        info = await self.info()
        try:
            ev = await self._request("GET", "/api/evaluation", timeout=120)
            measured_at, floors, total, warn = parse_evaluation(ev)
        except WifiSurveyAuthError:
            raise
        except WifiSurveyError:
            # No floor evaluated yet (new project): keep the app sensors, coverage stays empty
            measured_at, floors, total, warn = None, [], 0, 0
        prog = await self._request("GET", "/api/progress", timeout=30)
        return Summary(version=info.get("version", "?"), measured_at=measured_at, floors=floors,
                       findings_total=total, findings_warn=warn,
                       steps_done=prog.get("done"), steps_todo=prog.get("todo"))

    async def start_measurement(self, scan: bool = True) -> dict[str, Any]:
        return await self._request("POST", "/api/measurements", timeout=MEASUREMENT_TIMEOUT_S,
                                   params={"scan": "true" if scan else "false"})
