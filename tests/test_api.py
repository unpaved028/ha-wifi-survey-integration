"""Tests for the parsing in api.py, without Home Assistant."""
import asyncio
import importlib.util
import pathlib
import sys
import types

import pytest

# aiohttp ships with Home Assistant; outside of it a stub is enough for the parsing tests
try:
    import aiohttp  # noqa: F401
except ModuleNotFoundError:
    stub = types.ModuleType("aiohttp")
    stub.ClientError = type("ClientError", (Exception,), {})
    stub.ClientTimeout = lambda total=None: total
    stub.ClientSession = object
    sys.modules["aiohttp"] = stub

_path = pathlib.Path(__file__).parents[1] / "custom_components" / "wifi_survey" / "api.py"
_spec = importlib.util.spec_from_file_location("wifi_survey_integration_api", _path)
api = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = api
_spec.loader.exec_module(api)

EVAL = {
    "measured_at": "2026-10-30T00:20:46+00:00",
    "findings": [{"level": "warn", "text": "a"}, {"level": "info", "text": "b"},
                 {"level": "error", "text": "c"}],
    "floors": [
        {"id": "eg", "name": "EG", "level": 0,
         "coverage": {"gut": 70, "ausreichend": 20, "schwach": 10, "flaeche_m2": 80.0},
         "coverage5": {"gut": 50, "ausreichend": 30, "schwach": 20, "flaeche_m2": 80.0}},
        {"id": "kg", "name": "KG", "level": -1,
         "coverage": {"gut": 58, "ausreichend": 99, "schwach": 100, "flaeche_m2": 96.7}},
        {"id": "dg", "name": "DG", "level": 2, "error": "no floor plan"},
    ],
}


def test_parse_evaluation():
    measured_at, floors, total, warn = api.parse_evaluation(EVAL)
    assert measured_at == "2026-10-30T00:20:46+00:00"
    assert (total, warn) == (3, 2)
    keys = [(f.floor_id, f.band) for f in floors]
    assert keys == [("eg", "2.4"), ("eg", "5"), ("kg", "2.4"), ("dg", "2.4"), ("dg", "5")]
    eg5 = floors[1]
    assert (eg5.good, eg5.sufficient, eg5.weak, eg5.area_m2) == (50, 30, 20, 80.0)


def test_floor_with_error_has_no_values():
    _, floors, _, _ = api.parse_evaluation(EVAL)
    dg = [f for f in floors if f.floor_id == "dg"]
    assert all(f.good is None and f.error == "no floor plan" for f in dg)


def test_empty_evaluation():
    assert api.parse_evaluation({}) == (None, [], 0, 0)


class _Resp:
    def __init__(self, status, body):
        self.status, self._body = status, body

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def json(self):
        return self._body

    async def text(self):
        return str(self._body)


class _Session:
    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def request(self, method, url, timeout=None, **kw):
        path = url.split("8099", 1)[1]
        self.calls.append((method, path, kw.get("params")))
        status, body = self.routes[(method, path)]
        return _Resp(status, body)


def test_summary_and_measurement():
    s = _Session({
        ("GET", "/api/info"): (200, {"version": "1.11.0"}),
        ("GET", "/api/evaluation"): (200, EVAL),
        ("GET", "/api/progress"): (200, {"steps": [], "done": 5, "todo": 1}),
        ("POST", "/api/measurements"): (200, {"timestamp": "t", "scanned": 2}),
    })
    c = api.WifiSurveyClient(s, "http://app:8099/")
    summ = asyncio.run(c.summary())
    assert summ.version == "1.11.0" and summ.steps_todo == 1 and summ.findings_warn == 2
    assert len(summ.floors) == 5
    assert asyncio.run(c.start_measurement())["scanned"] == 2
    assert s.calls[-1] == ("POST", "/api/measurements", {"scan": "true"})


def test_new_project_without_evaluation():
    s = _Session({
        ("GET", "/api/info"): (200, {"version": "1.11.0"}),
        ("GET", "/api/evaluation"): (404, {"detail": "no floors"}),
        ("GET", "/api/progress"): (200, {"steps": [], "done": 0, "todo": 4}),
    })
    summ = asyncio.run(api.WifiSurveyClient(s, "http://app:8099").summary())
    assert summ.floors == [] and summ.measured_at is None and summ.steps_todo == 4


def test_http_error_raises():
    s = _Session({("GET", "/api/info"): (502, "bad gateway")})
    with pytest.raises(api.WifiSurveyError):
        asyncio.run(api.WifiSurveyClient(s, "http://app:8099").info())


def test_access_key_is_sent_and_missing_key_is_an_auth_error():
    class Session:
        def __init__(self, status):
            self.status, self.headers = status, None

        def request(self, method, url, headers=None, **kw):
            self.headers = headers
            return _Resp(self.status, {"version": "1"})

    s = Session(200)
    asyncio.run(api.WifiSurveyClient(s, "http://x", "k1").info())
    assert s.headers == {"Authorization": "Bearer k1"}
    s = Session(401)
    with pytest.raises(api.WifiSurveyAuthError):
        asyncio.run(api.WifiSurveyClient(s, "http://x").summary())
    assert s.headers == {}
