from datetime import timedelta
import logging
import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .const import DOMAIN, DEFAULT_SCAN_INTERVAL, CONF_URL, CONF_INTERVAL

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["camera", "binary_sensor"]

def _settings(entry):
    return {**entry.data, **entry.options}

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    settings = _settings(entry)
    url = settings[CONF_URL]

    async def async_update_data():
        try:
            timeout = aiohttp.ClientTimeout(total=max(5, settings.get(CONF_INTERVAL, DEFAULT_SCAN_INTERVAL) + 2))
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url) as response:
                    response.raise_for_status()
                    payload = await response.json(content_type=None)
                    return payload.get("aircraft", [])
        except Exception as err:
            raise UpdateFailed(f"Aircraft data ophalen mislukt: {err}") from err

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=settings.get("name", "Aircraft Radar"),
        update_method=async_update_data,
        update_interval=timedelta(seconds=int(settings.get(CONF_INTERVAL, DEFAULT_SCAN_INTERVAL))),
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
