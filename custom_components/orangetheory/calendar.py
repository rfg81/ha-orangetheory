"""Calendar of booked and completed Orangetheory classes."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import OtfConfigEntry
from .entity import OtfEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OtfConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the classes calendar for one account."""
    async_add_entities([OtfCalendar(entry.runtime_data)])


def _to_event(item: dict[str, Any]) -> CalendarEvent:
    lines = []
    if item["coach"]:
        lines.append(f"Coach: {item['coach']}")
    lines.append(f"Status: {item['status']}")
    if item["waitlist_position"] is not None:
        lines.append(f"Waitlist position: {item['waitlist_position']}")
    if item["splat_points"] is not None:
        lines.append(f"Splat points: {item['splat_points']}")
    if item["calories"] is not None:
        lines.append(f"Calories: {item['calories']}")
    return CalendarEvent(
        start=item["start"],
        end=item["end"],
        summary=item["class_name"],
        location=item["studio"],
        description="\n".join(lines),
        uid=item["booking_id"],
    )


class OtfCalendar(OtfEntity, CalendarEntity):
    """Booked classes (next 30 days) and attended classes (last month)."""

    _attr_translation_key = "classes"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "classes")

    @property
    def event(self) -> CalendarEvent | None:
        """The class in progress, or the next one."""
        data = self.coordinator.data
        if not data:
            return None
        now = dt_util.utcnow()
        for item in data.events:
            if item["end"] > now:
                return _to_event(item)
        return None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Classes overlapping the requested window."""
        data = self.coordinator.data
        if not data:
            return []
        return [
            _to_event(item)
            for item in data.events
            if item["end"] > start_date and item["start"] < end_date
        ]
