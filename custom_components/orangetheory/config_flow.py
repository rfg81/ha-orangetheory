"""Config flow for Orangetheory Fitness: sign in with the OTF app's email and password."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import DOMAIN
from .coordinator import OtfAuthError, OtfConnectionError, cache_dir, validate_login

_LOGGER = logging.getLogger(__name__)

PASSWORD_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_EMAIL): TextSelector(
            TextSelectorConfig(type=TextSelectorType.EMAIL, autocomplete="username")
        ),
        vol.Required(CONF_PASSWORD): PASSWORD_SELECTOR,
    }
)
REAUTH_SCHEMA = vol.Schema({vol.Required(CONF_PASSWORD): PASSWORD_SELECTOR})


class OrangetheoryConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Orangetheory Fitness."""

    VERSION = 1

    async def _try_login(self, email: str, password: str) -> tuple[dict[str, str] | None, dict[str, str]]:
        errors: dict[str, str] = {}
        try:
            info = await self.hass.async_add_executor_job(
                validate_login, cache_dir(self.hass), email, password
            )
        except OtfAuthError:
            errors["base"] = "invalid_auth"
        except OtfConnectionError:
            errors["base"] = "cannot_connect"
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Unexpected error while signing in to Orangetheory")
            errors["base"] = "unknown"
        else:
            return info, errors
        return None, errors

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the OTF app's email and password."""
        errors: dict[str, str] = {}
        if user_input is not None:
            email = user_input[CONF_EMAIL].strip()
            info, errors = await self._try_login(email, user_input[CONF_PASSWORD])
            if info:
                await self.async_set_unique_id(info["member_uuid"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Orangetheory ({info['name']})",
                    data={CONF_EMAIL: email, CONF_PASSWORD: user_input[CONF_PASSWORD]},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """Start re-authentication when OTF rejects the stored password."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the new password."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            info, errors = await self._try_login(entry.data[CONF_EMAIL], user_input[CONF_PASSWORD])
            if info:
                await self.async_set_unique_id(info["member_uuid"])
                self._abort_if_unique_id_mismatch(reason="wrong_account")
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD]}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=REAUTH_SCHEMA,
            description_placeholders={"email": entry.data[CONF_EMAIL]},
            errors=errors,
        )
