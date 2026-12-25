DOMAIN = "aircraft_radar"

DEFAULT_NAME = "Aircraft Radar"
DEFAULT_URL = "http://192.168.1.100/tar1090/data/aircraft.json"
DEFAULT_SCAN_INTERVAL = 3
DEFAULT_RADIUS_KM = 25
DEFAULT_CENTER_MODE = "home"
DEFAULT_LATITUDE = 51.0
DEFAULT_LONGITUDE = 4.0
DEFAULT_IMAGE_SIZE = 800
DEFAULT_MAP_ENABLED = True
DEFAULT_TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"

CONF_NAME = "name"
CONF_URL = "url"
CONF_RADIUS = "radius_km"
CONF_INTERVAL = "scan_interval"
CONF_CENTER_MODE = "center_mode"
CONF_LATITUDE = "latitude"
CONF_LONGITUDE = "longitude"
CONF_SHOW_CALLSIGN = "show_callsign"
CONF_SHOW_ALTITUDE = "show_altitude"
CONF_SHOW_SPEED = "show_speed"
CONF_IMAGE_SIZE = "image_size"
CONF_MAP_ENABLED = "map_enabled"
CONF_TILE_URL = "tile_url"

CONF_SHOW_LIFELINER_ALERT = "show_lifeliner_alert"
DEFAULT_SHOW_LIFELINER_ALERT = True
CONF_LIFELINERS = "lifeliner"
DEFAULT_LIFELINERS = ["2"]

CONF_AUTO_NIGHT_MODE = "auto_night_mode"
DEFAULT_AUTO_NIGHT_MODE = True


def is_lifeliner(aircraft, number):
    """Return whether an ADS-B aircraft entry identifies a Lifeliner."""
    callsign = str(aircraft.get("flight") or aircraft.get("callsign") or "").strip().upper()
    return callsign.startswith((f"LIFELN{number}", f"LIFELINER{number}"))


def is_lifeliner2(aircraft):
    """Backward-compatible helper for Lifeliner 2 detection."""
    return is_lifeliner(aircraft, "2")
