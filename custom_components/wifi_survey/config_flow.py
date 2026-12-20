"""Config flow: the URL of the WiFi Survey app."""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import WifiSurveyClient, WifiSurveyError
from .const import CANDIDATE_URLS, CONF_URL, DOMAIN


class WifiSurveyConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _probe(self, url: str) -> dict[str, Any] | None:
        try:
            return await WifiSurveyClient(async_get_clientsession(self.hass), url).info()
        except WifiSurveyError:
            return None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            info = await self._probe(url)
            if info is None:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(DOMAIN)   # one app per Home Assistant
                self._abort_if_unique_id_configured(updates={CONF_URL: url})
                return self.async_create_entry(title="WiFi Survey", data={CONF_URL: url})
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
            data_schema=vol.Schema({vol.Required(CONF_URL, default=suggested): str}),
            errors=errors)
