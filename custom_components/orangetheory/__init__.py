"""The Orangetheory Fitness integration (unofficial).

Uses a bundled copy of the unofficial otf-api library (MIT). Orangetheory does not publish
this API; it may change or stop working at any time.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import OtfCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.CALENDAR]

type OtfConfigEntry = ConfigEntry[OtfCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: OtfConfigEntry) -> bool:
    """Set up one Orangetheory account."""
    coordinator = OtfCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: OtfConfigEntry) -> bool:
    """Unload an account and close its session."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_shutdown()
    return unloaded
