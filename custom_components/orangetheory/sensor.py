"""Sensors for Orangetheory Fitness: last workout, next class and this month's totals."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import OtfConfigEntry
from .coordinator import OtfData
from .entity import OtfEntity

PARALLEL_UPDATES = 0


def _last(key: str) -> Callable[[OtfData], Any]:
    return lambda data: data.last_workout.get(key) if data.last_workout else None


def _last_class_attrs(data: OtfData) -> dict[str, Any]:
    last = data.last_workout
    if not last:
        return {}
    return {
        "class": last["class_name"],
        "coach": last["coach"],
        "studio": last["studio"],
    }


def _zone_attrs(data: OtfData) -> dict[str, Any]:
    zones = data.last_workout.get("zone_minutes") if data.last_workout else None
    return {f"{zone}_zone_minutes": minutes for zone, minutes in (zones or {}).items()}


def _next_attrs(data: OtfData) -> dict[str, Any]:
    nxt = data.next_class
    if not nxt:
        return {}
    attrs = {
        "class": nxt["class_name"],
        "coach": nxt["coach"],
        "studio": nxt["studio"],
        "status": nxt["status"],
    }
    if nxt["waitlist_position"] is not None:
        attrs["waitlist_position"] = nxt["waitlist_position"]
    return attrs


@dataclass(frozen=True, kw_only=True)
class OtfSensorDescription(SensorEntityDescription):
    """Describes an Orangetheory sensor."""

    value_fn: Callable[[OtfData], Any]
    attrs_fn: Callable[[OtfData], dict[str, Any]] | None = None


SENSORS: tuple[OtfSensorDescription, ...] = (
    OtfSensorDescription(
        key="last_workout",
        translation_key="last_workout",
        device_class=SensorDeviceClass.TIMESTAMP,
        icon="mdi:dumbbell",
        value_fn=_last("start"),
        attrs_fn=_last_class_attrs,
    ),
    OtfSensorDescription(
        key="last_workout_splat_points",
        translation_key="last_workout_splat_points",
        native_unit_of_measurement="pts",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fire-circle",
        value_fn=_last("splat_points"),
        attrs_fn=_zone_attrs,
    ),
    OtfSensorDescription(
        key="last_workout_calories",
        translation_key="last_workout_calories",
        native_unit_of_measurement="kcal",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fire",
        value_fn=_last("calories"),
    ),
    OtfSensorDescription(
        key="last_workout_steps",
        translation_key="last_workout_steps",
        native_unit_of_measurement="steps",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:shoe-print",
        value_fn=_last("steps"),
    ),
    OtfSensorDescription(
        key="last_workout_active_time",
        translation_key="last_workout_active_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_last("active_minutes"),
    ),
    OtfSensorDescription(
        key="last_workout_average_heart_rate",
        translation_key="last_workout_average_heart_rate",
        native_unit_of_measurement="bpm",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:heart-pulse",
        value_fn=_last("average_heart_rate"),
        attrs_fn=lambda data: {
            "percent_of_max": data.last_workout.get("average_heart_rate_percent")
        }
        if data.last_workout
        else {},
    ),
    OtfSensorDescription(
        key="last_workout_peak_heart_rate",
        translation_key="last_workout_peak_heart_rate",
        native_unit_of_measurement="bpm",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:heart-flash",
        value_fn=_last("peak_heart_rate"),
        attrs_fn=lambda data: {
            "percent_of_max": data.last_workout.get("peak_heart_rate_percent"),
            "max_heart_rate": data.last_workout.get("max_heart_rate"),
        }
        if data.last_workout
        else {},
    ),
    OtfSensorDescription(
        key="next_class",
        translation_key="next_class",
        device_class=SensorDeviceClass.TIMESTAMP,
        icon="mdi:calendar-clock",
        value_fn=lambda data: data.next_class["start"] if data.next_class else None,
        attrs_fn=_next_attrs,
    ),
    OtfSensorDescription(
        key="classes_this_month",
        translation_key="classes_this_month",
        native_unit_of_measurement="classes",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:counter",
        value_fn=lambda data: data.classes_this_month,
    ),
    OtfSensorDescription(
        key="splat_points_this_month",
        translation_key="splat_points_this_month",
        native_unit_of_measurement="pts",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fire-circle",
        value_fn=lambda data: data.splat_points_this_month,
    ),
    OtfSensorDescription(
        key="calories_this_month",
        translation_key="calories_this_month",
        native_unit_of_measurement="kcal",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fire",
        value_fn=lambda data: data.calories_this_month,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: OtfConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors for one account."""
    coordinator = entry.runtime_data
    async_add_entities(OtfSensor(coordinator, description) for description in SENSORS)


class OtfSensor(OtfEntity, SensorEntity):
    """An Orangetheory value."""

    entity_description: OtfSensorDescription

    def __init__(self, coordinator, description: OtfSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data) or None
