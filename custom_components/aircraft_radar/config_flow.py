from urllib.parse import urlsplit

import voluptuous as vol
from homeassistant.helpers import selector
from homeassistant import config_entries
from .const import (
    DOMAIN, DEFAULT_NAME, DEFAULT_URL, DEFAULT_RADIUS_KM, DEFAULT_SCAN_INTERVAL,
    DEFAULT_CENTER_MODE, DEFAULT_LATITUDE, DEFAULT_LONGITUDE, DEFAULT_IMAGE_SIZE,
    DEFAULT_MAP_ENABLED, DEFAULT_TILE_URL, CONF_NAME, CONF_URL, CONF_RADIUS,
    CONF_INTERVAL, CONF_CENTER_MODE, CONF_LATITUDE, CONF_LONGITUDE,
    CONF_SHOW_CALLSIGN, CONF_SHOW_ALTITUDE, CONF_SHOW_SPEED, CONF_IMAGE_SIZE,
    CONF_MAP_ENABLED, CONF_TILE_URL, CONF_SHOW_LIFELINER_ALERT,
    DEFAULT_SHOW_LIFELINER_ALERT, CONF_AUTO_NIGHT_MODE, DEFAULT_AUTO_NIGHT_MODE,
    CONF_LIFELINERS, DEFAULT_LIFELINERS,
)


def _validate_feed_url(value):
    """Accept an HTTP(S) feed URL without embedded credentials or fragments."""
    value = value.strip()
    if not value:
        raise vol.Invalid("Vul het adres van je eigen ADS-B-feed in.")
    try:
        parsed = urlsplit(value)
        valid = (
            parsed.scheme in ("http", "https")
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and not parsed.fragment
        )
        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            valid = False
    except ValueError:
        valid = False
    if not valid:
        raise vol.Invalid("Gebruik een geldig http://- of https://-adres zonder gebruikersnaam of wachtwoord.")
    return value


def _schema(values):
    return vol.Schema({
        vol.Required(CONF_NAME, default=values.get(CONF_NAME, DEFAULT_NAME)): str,
        vol.Required(CONF_URL, default=values.get(CONF_URL, DEFAULT_URL)): _validate_feed_url,
        vol.Required(CONF_RADIUS, default=values.get(CONF_RADIUS, DEFAULT_RADIUS_KM)): vol.All(vol.Coerce(int), vol.Range(min=1, max=500)),
        vol.Required(CONF_INTERVAL, default=values.get(CONF_INTERVAL, DEFAULT_SCAN_INTERVAL)): vol.All(vol.Coerce(int), vol.Range(min=1, max=60)),
        vol.Required(CONF_CENTER_MODE, default=values.get(CONF_CENTER_MODE, DEFAULT_CENTER_MODE)): vol.In(["home", "custom"]),
        vol.Optional(CONF_LATITUDE, default=values.get(CONF_LATITUDE, DEFAULT_LATITUDE)): vol.All(vol.Coerce(float), vol.Range(min=-90, max=90)),
        vol.Optional(CONF_LONGITUDE, default=values.get(CONF_LONGITUDE, DEFAULT_LONGITUDE)): vol.All(vol.Coerce(float), vol.Range(min=-180, max=180)),
        vol.Required(CONF_SHOW_CALLSIGN, default=values.get(CONF_SHOW_CALLSIGN, True)): bool,
        vol.Required(CONF_SHOW_ALTITUDE, default=values.get(CONF_SHOW_ALTITUDE, False)): bool,
        vol.Required(CONF_SHOW_SPEED, default=values.get(CONF_SHOW_SPEED, False)): bool,
        vol.Required(CONF_IMAGE_SIZE, default=values.get(CONF_IMAGE_SIZE, DEFAULT_IMAGE_SIZE)): vol.In([400, 600, 800, 1000, 1200]),
        vol.Required(CONF_MAP_ENABLED, default=values.get(CONF_MAP_ENABLED, DEFAULT_MAP_ENABLED)): bool,
        vol.Required(CONF_TILE_URL, default=values.get(CONF_TILE_URL, DEFAULT_TILE_URL)): str,
        vol.Required(CONF_SHOW_LIFELINER_ALERT, default=values.get(CONF_SHOW_LIFELINER_ALERT, DEFAULT_SHOW_LIFELINER_ALERT)): bool,
        vol.Required(CONF_LIFELINERS, default=values.get(CONF_LIFELINERS, DEFAULT_LIFELINERS)): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[{"value": str(n), "label": f"Lifeliner {n}"} for n in range(1, 5)],
                multiple=True,
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Required(CONF_AUTO_NIGHT_MODE, default=values.get(CONF_AUTO_NIGHT_MODE, DEFAULT_AUTO_NIGHT_MODE)): bool,
    })


class AircraftRadarConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            name = user_input[CONF_NAME].strip() or DEFAULT_NAME
            await self.async_set_unique_id(f"{name.lower()}_{user_input[CONF_URL]}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=name, data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema({
            CONF_NAME: DEFAULT_NAME, CONF_URL: DEFAULT_URL
        }))

    @staticmethod
    def async_get_options_flow(config_entry):
        return AircraftRadarOptionsFlow(config_entry)


class AircraftRadarOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        values = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(values))
