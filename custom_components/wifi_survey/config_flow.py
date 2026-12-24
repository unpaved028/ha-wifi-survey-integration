"""Config flow: the URL of the WiFi Survey app and, if set there, its access key."""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import WifiSurveyClient, WifiSurveyError
from .const import CANDIDATE_URLS, CONF_ACCESS_KEY, CONF_URL, DOMAIN

_PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class WifiSurveyConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _probe(self, url: str, key: str | None = None) -> dict[str, Any] | None:
        try:
            return await WifiSurveyClient(async_get_clientsession(self.hass), url, key).info()
        except WifiSurveyError:
            return None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            key = (user_input.get(CONF_ACCESS_KEY) or "").strip()
            info = await self._probe(url, key)
            if info is None:
                errors["base"] = "cannot_connect"
            elif info.get("key_required") and not info.get("authorized"):
                errors["base"] = "invalid_key"
            else:
                data = {CONF_URL: url, CONF_ACCESS_KEY: key}
                await self.async_set_unique_id(DOMAIN)   # one app per Home Assistant
                self._abort_if_unique_id_configured(updates=data)
                return self.async_create_entry(title="WiFi Survey", data=data)
            suggested = user_input[CONF_URL]
        else:
            # Suggest the first internal app address that answers
            suggested = CANDIDATE_URLS[0]
            for candidate in CANDIDATE_URLS:
                if await self._probe(candidate) is not None:
                    suggested = candidate
                    break
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_URL, default=suggested): str,
                                    vol.Optional(CONF_ACCESS_KEY): _PASSWORD}),
            errors=errors)
