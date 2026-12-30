"""The Neve Assari integration."""
from __future__ import annotations

from datetime import date, datetime, timedelta
import logging
from typing import Any

from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import (
    STATISTIC_UNIT_TO_UNIT_CONVERTER,
    async_add_external_statistics,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform, UnitOfEnergy
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .api import CannotConnect, InvalidAuth, NeveAssariApiClient
from .const import CONF_METERING_POINT, DOMAIN, SIGNAL_UPDATED

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR]
SCAN_INTERVAL = timedelta(minutes=15)
STORAGE_VERSION = 1
MAX_RANGE_DAYS = 365


async def _async_import_hourly(
    hass: HomeAssistant,
    client: NeveAssariApiClient,
    store: Store,
    metadata: StatisticMetaData,
    state: dict[str, Any],
    now: datetime,
) -> None:
    """Import completed hours newer than the last imported one into long-term statistics."""
    cutoff = now.replace(minute=0, second=0, microsecond=0)
    today = now.date()
    last_ts: datetime | None = state["last_ts"]

    raw: list[list[dict[str, Any]]] = []
    if last_ts is None:
        # First run: walk back year by year until the API has no data for a year.
        year = today.year
        while True:
            part = await client.async_get_hourly(
                date(year, 1, 1), min(date(year, 12, 31), today)
            )
            if part is None:
                break
            raw.append(part)
            year -= 1
    else:
        chunk_start = (last_ts - timedelta(days=1)).date()
        while chunk_start <= today:
            chunk_end = min(chunk_start + timedelta(days=MAX_RANGE_DAYS - 1), today)
            part = await client.async_get_hourly(chunk_start, chunk_end)
            if part is None:
                raise CannotConnect("Usage API returned an error")
            raw.append(part)
            chunk_start = chunk_end + timedelta(days=1)

    entries: list[tuple[datetime, dict[str, Any]]] = []
    misaligned_timestamps: list[datetime] = []
    for part in raw:
        for entry in part:
            ts = dt_util.parse_datetime(entry.get("ts", ""))
            if ts is not None:
                if ts.minute or ts.second or ts.microsecond:
                    misaligned_timestamps.append(ts)
                    ts = ts.replace(minute=0, second=0, microsecond=0)
                entries.append((ts, entry))
    if misaligned_timestamps:
        _LOGGER.warning(
            "Hourly usage API returned %d non-hourly timestamps; rounded down to "
            "the hour (first: %s)",
            len(misaligned_timestamps),
            misaligned_timestamps[0].isoformat(),
        )
    entries.sort(key=lambda item: item[0])
    running_sum: float = state["sum"]
    daily: dict[str, Any] | None = state["daily"]
    stats: list[StatisticData] = []
    for ts, entry in entries:
        if ts >= cutoff or (last_ts is not None and ts <= last_ts):
            continue
        last_ts = ts
        if entry.get("v") is None:
            continue
        value = float(entry["v"])
        running_sum += value
        day = dt_util.as_local(ts).date().isoformat()
        if daily is not None and daily["date"] == day:
            daily["kwh"] += value
        else:
            daily = {"date": day, "kwh": value}
        stats.append(StatisticData(start=ts, state=running_sum, sum=running_sum))

    if not stats:
        return

    async_add_external_statistics(hass, metadata, stats)
    state["sum"] = running_sum
    state["last_ts"] = last_ts
    state["daily"] = daily
    await store.async_save(
        {"sum": running_sum, "last_ts": last_ts.isoformat(), "daily": daily}
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Neve Assari from a config entry."""
    client = NeveAssariApiClient(
        username=entry.data[CONF_USERNAME],
        password=entry.data[CONF_PASSWORD],
        metering_point=entry.data.get(CONF_METERING_POINT) or None,
    )

    try:
        await client.async_login()
    except InvalidAuth as err:
        await client.close()
        raise ConfigEntryAuthFailed from err
    except CannotConnect as err:
        await client.close()
        raise ConfigEntryNotReady from err

    mp = entry.data[CONF_METERING_POINT]
    store: Store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
    saved = await store.async_load() or {}
    state: dict[str, Any] = {
        "sum": float(saved.get("sum", 0.0)),
        "last_ts": dt_util.parse_datetime(saved["last_ts"]) if saved.get("last_ts") else None,
        "daily": saved.get("daily"),
    }
    metadata: StatisticMetaData = {
        "has_sum": True,
        "mean_type": StatisticMeanType.NONE,
        "name": f"Neve Assari electricity consumption ({mp})",
        "source": DOMAIN,
        "statistic_id": f"{DOMAIN}:energy_{mp}",
        "unit_class": STATISTIC_UNIT_TO_UNIT_CONVERTER[UnitOfEnergy.KILO_WATT_HOUR].UNIT_CLASS,
        "unit_of_measurement": UnitOfEnergy.KILO_WATT_HOUR,
    }

    try:
        await _async_import_hourly(hass, client, store, metadata, state, dt_util.now())
    except InvalidAuth as err:
        await client.close()
        raise ConfigEntryAuthFailed from err
    except CannotConnect as err:
        await client.close()
        raise ConfigEntryNotReady from err

    async def async_scheduled_update(_now: datetime) -> None:
        try:
            await _async_import_hourly(hass, client, store, metadata, state, dt_util.now())
        except InvalidAuth as err:
            _LOGGER.warning("Neve Assari authentication failed: %s", err)
            entry.async_start_reauth(hass)
            return
        except CannotConnect as err:
            _LOGGER.warning("Neve Assari update failed, will retry: %s", err)
            return
        async_dispatcher_send(hass, SIGNAL_UPDATED, entry.entry_id)

    unsub = async_track_time_interval(hass, async_scheduled_update, SCAN_INTERVAL)

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "client": client,
        "state": state,
        "unsub": unsub,
    }
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        data = hass.data[DOMAIN].pop(entry.entry_id)
        data["unsub"]()
        await data["client"].close()
    return unload_ok
