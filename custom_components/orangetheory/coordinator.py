"""Data update coordinator for Orangetheory Fitness.

All calls into the bundled otf-api library are blocking, so they run in Home Assistant's
executor. The library keeps a single login-token cache on disk, shared by every account,
so a process-wide lock makes sure only one account talks to OTF at a time.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import importlib
import logging
import os
import threading
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import CACHE_SUBDIR, DOMAIN, LIBRARY, LOOKAHEAD_DAYS, LOOKBACK_DAYS, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

_OTF_LOCK = threading.Lock()

DEFAULT_CLASS_LENGTH = timedelta(minutes=60)


class OtfAuthError(Exception):
    """OTF rejected the email or password."""


class OtfConnectionError(Exception):
    """OTF could not be reached or answered with something unusable."""


@dataclass
class OtfData:
    """Everything the sensors and the calendar need, computed once per update."""

    member_uuid: str
    member_name: str
    home_studio: str | None
    last_workout: dict[str, Any] | None = None
    next_class: dict[str, Any] | None = None
    classes_this_month: int = 0
    splat_points_this_month: float | None = None
    calories_this_month: float | None = None
    events: list[dict[str, Any]] = field(default_factory=list)


def cache_dir(hass: HomeAssistant) -> str:
    """Folder for the library's token cache, inside Home Assistant's storage."""
    return hass.config.path(".storage", CACHE_SUBDIR)


def load_library(token_cache_dir: str) -> Any:
    """Import the bundled library (blocking: it pulls in boto3).

    The cache location must be set before the first import, because the library
    resolves it once and keeps it for the life of the process.
    """
    os.environ.setdefault("OTF_API_CACHE_DIR", token_cache_dir)
    return importlib.import_module(LIBRARY)


def _login(lib: Any, email: str, password: str) -> tuple[Any, Any]:
    """Log in with email and password; returns the Otf client and member details."""
    exc = lib.exceptions
    try:
        otf = lib.Otf(user=lib.OtfUser(username=email, password=password))
        member = otf.member
    except (exc.OtfAuthenticationError, exc.NoCredentialsError) as err:
        raise OtfAuthError(str(err)) from err
    except Exception as err:  # noqa: BLE001 - anything else means OTF is unreachable or changed
        raise OtfConnectionError(f"{type(err).__name__}: {err}") from err
    return otf, member


def _member_name(member: Any) -> str:
    return getattr(member, "first_name", None) or getattr(member, "email", None) or "Member"


def _studio_name(member: Any) -> str | None:
    studio = getattr(member, "home_studio", None)
    return getattr(studio, "name", None) if studio else None


def validate_login(token_cache_dir: str, email: str, password: str) -> dict[str, str]:
    """Check credentials for the config flow (blocking)."""
    lib = load_library(token_cache_dir)
    with _OTF_LOCK:
        otf, member = _login(lib, email, password)
        try:
            return {"member_uuid": member.member_uuid, "name": _member_name(member)}
        finally:
            otf.close()


def _start_end(booking: Any, default_tz: Any) -> tuple[datetime, datetime]:
    """Timezone-aware start and end of a booked class."""
    otf_class = booking.otf_class
    local_start: datetime = otf_class.starts_at  # naive, in the studio's local time

    start: datetime | None = None
    utc_start = getattr(otf_class, "starts_at_utc", None)
    if isinstance(utc_start, datetime) and utc_start.tzinfo is not None:
        start = utc_start
    if start is None:
        tz_name = getattr(getattr(otf_class, "studio", None), "time_zone", None)
        tz = dt_util.get_time_zone(tz_name) if tz_name else None
        start = local_start.replace(tzinfo=tz or default_tz)

    try:
        local_end = otf_class.ends_at
        length = timedelta(
            seconds=(local_end.replace(tzinfo=None) - local_start.replace(tzinfo=None)).total_seconds()
        )
        if length <= timedelta(0):
            length = DEFAULT_CLASS_LENGTH
    except Exception:  # noqa: BLE001
        length = DEFAULT_CLASS_LENGTH
    return start, start + length


def _status(booking: Any) -> str:
    status = booking.status
    return str(getattr(status, "value", status))


def _booking_to_dict(booking: Any, default_tz: Any) -> dict[str, Any]:
    start, end = _start_end(booking, default_tz)
    otf_class = booking.otf_class
    studio = getattr(otf_class, "studio", None)
    workout = booking.workout
    return {
        "booking_id": booking.booking_id,
        "start": start,
        "end": end,
        "class_name": otf_class.name,
        "coach": otf_class.coach,
        "studio": getattr(studio, "name", None),
        "status": _status(booking),
        "waitlist_position": booking.waitlist_position,
        "performance_summary_id": workout.performance_summary_id if workout else None,
        "splat_points": workout.splat_points if workout else None,
        "calories": workout.calories_burned if workout else None,
        "steps": workout.step_count if workout else None,
        "active_minutes": round(workout.active_time_seconds / 60) if workout else None,
    }


class OtfCoordinator(DataUpdateCoordinator[OtfData]):
    """Polls one Orangetheory account."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.title}",
            update_interval=UPDATE_INTERVAL,
        )
        self._email: str = entry.data[CONF_EMAIL]
        self._password: str = entry.data[CONF_PASSWORD]
        self._cache_dir = cache_dir(hass)
        self._lib: Any = None
        self._otf: Any = None
        self._member: Any = None
        # (performance_summary_id, details) of the last workout, so it is fetched only once.
        self._perf_cache: tuple[str, dict[str, Any]] | None = None

    async def _async_update_data(self) -> OtfData:
        try:
            return await self.hass.async_add_executor_job(self._update)
        except OtfAuthError as err:
            raise ConfigEntryAuthFailed(f"Orangetheory rejected the login: {err}") from err
        except OtfConnectionError as err:
            raise UpdateFailed(f"Could not update Orangetheory data: {err}") from err

    async def async_shutdown(self) -> None:
        await super().async_shutdown()
        await self.hass.async_add_executor_job(self._close)

    def _close(self) -> None:
        if self._otf is not None:
            try:
                self._otf.close()
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Error closing the Orangetheory session", exc_info=True)
        self._otf = None

    def _update(self) -> OtfData:
        if self._lib is None:
            self._lib = load_library(self._cache_dir)
        exc = self._lib.exceptions
        with _OTF_LOCK:
            if self._otf is None:
                self._otf, self._member = _login(self._lib, self._email, self._password)
            try:
                return self._fetch()
            except (exc.OtfAuthenticationError, exc.NoCredentialsError):
                # Tokens were rejected (e.g. after a long outage): log in again once.
                _LOGGER.debug("Orangetheory session expired, logging in again")
                self._close()
                self._otf, self._member = _login(self._lib, self._email, self._password)
                try:
                    return self._fetch()
                except (exc.OtfAuthenticationError, exc.NoCredentialsError) as err:
                    raise OtfAuthError(str(err)) from err
                except exc.OtfError as err:
                    raise OtfConnectionError(f"{type(err).__name__}: {err}") from err
            except exc.OtfError as err:
                raise OtfConnectionError(f"{type(err).__name__}: {err}") from err
            except Exception as err:  # noqa: BLE001 - unexpected response shape, network error, ...
                _LOGGER.debug("Unexpected error while updating Orangetheory data", exc_info=True)
                raise OtfConnectionError(f"{type(err).__name__}: {err}") from err

    def _fetch(self) -> OtfData:
        otf = self._otf
        default_tz = dt_util.get_default_time_zone()
        now = dt_util.utcnow()
        today = dt_util.now().date()
        month_start = today.replace(day=1)
        start = min(month_start, today - timedelta(days=LOOKBACK_DAYS))
        end = today + timedelta(days=LOOKAHEAD_DAYS)

        bookings = otf.bookings.get_bookings_new(
            start_date=start, end_date=end, exclude_cancelled=True, remove_duplicates=True
        )
        items = []
        for booking in bookings:
            try:
                items.append(_booking_to_dict(booking, default_tz))
            except Exception:  # noqa: BLE001 - skip one odd booking rather than fail the update
                _LOGGER.debug("Skipping a booking that could not be read", exc_info=True)
        items.sort(key=lambda item: item["start"])

        done = [i for i in items if i["performance_summary_id"] and i["start"] <= now]
        upcoming = [i for i in items if i["start"] > now]

        data = OtfData(
            member_uuid=self._member.member_uuid,
            member_name=_member_name(self._member),
            home_studio=_studio_name(self._member),
            events=items,
        )

        if done:
            last = dict(done[-1])
            last.update(self._performance_details(last["performance_summary_id"]))
            data.last_workout = last
        if upcoming:
            data.next_class = upcoming[0]

        this_month = [
            i for i in done if dt_util.as_local(i["start"]).date() >= month_start
        ]
        data.classes_this_month = len(this_month)

        splat, calories = self._month_stats()
        data.splat_points_this_month = (
            splat if splat is not None else sum(i["splat_points"] or 0 for i in this_month)
        )
        data.calories_this_month = (
            calories if calories is not None else sum(i["calories"] or 0 for i in this_month)
        )
        return data

    def _performance_details(self, summary_id: str) -> dict[str, Any]:
        """Heart rate and zone minutes of one workout (one extra request, cached)."""
        if self._perf_cache and self._perf_cache[0] == summary_id:
            return self._perf_cache[1]
        details: dict[str, Any] = {}
        try:
            summary = self._otf.workouts.get_performance_summary(summary_id)
        except Exception:  # noqa: BLE001 - the booking data is still useful without it
            _LOGGER.debug("Could not fetch performance summary %s", summary_id, exc_info=True)
            return details
        heart = getattr(summary, "heart_rate", None)
        if heart is not None:
            details.update(
                average_heart_rate=heart.avg_hr,
                average_heart_rate_percent=heart.avg_hr_percent,
                peak_heart_rate=heart.peak_hr,
                peak_heart_rate_percent=heart.peak_hr_percent,
                max_heart_rate=heart.max_hr,
            )
        zones = getattr(summary, "zone_time_minutes", None)
        if zones is not None:
            details["zone_minutes"] = {
                "gray": zones.gray,
                "blue": zones.blue,
                "green": zones.green,
                "orange": zones.orange,
                "red": zones.red,
            }
        self._perf_cache = (summary_id, details)
        return details

    def _month_stats(self) -> tuple[float | None, float | None]:
        """Splat points and calories for this month, as OTF counts them."""
        try:
            stats = self._otf.workouts.get_member_lifetime_stats_in_studio(
                self._lib.models.StatsTime.ThisMonth
            )
        except Exception:  # noqa: BLE001 - fall back to summing the bookings
            _LOGGER.debug("Could not fetch this month's stats", exc_info=True)
            return None, None
        return getattr(stats, "splat_point", None), getattr(stats, "calories", None)
