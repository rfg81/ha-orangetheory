"""Shared base entity for Orangetheory Fitness."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import OtfCoordinator


class OtfEntity(CoordinatorEntity[OtfCoordinator]):
    """One device per Orangetheory account; entity names come from translations."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: OtfCoordinator, key: str) -> None:
        super().__init__(coordinator)
        account_id = coordinator.config_entry.unique_id or coordinator.config_entry.entry_id
        self._attr_unique_id = f"{account_id}_{key}"
        data = coordinator.data
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, account_id)},
            name=f"Orangetheory {data.member_name}" if data else "Orangetheory",
            manufacturer="Orangetheory Fitness",
            model=data.home_studio if data and data.home_studio else "Member account",
            entry_type=DeviceEntryType.SERVICE,
        )
