from io import BytesIO
import asyncio
import math
import time
import aiohttp
from PIL import Image, ImageDraw
from homeassistant.components.camera import Camera
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import (
    DOMAIN, CONF_NAME, CONF_RADIUS, CONF_CENTER_MODE, CONF_LATITUDE,
    CONF_LONGITUDE, CONF_SHOW_CALLSIGN, CONF_SHOW_ALTITUDE, CONF_SHOW_SPEED,
    CONF_IMAGE_SIZE, CONF_INTERVAL, CONF_MAP_ENABLED, CONF_TILE_URL,
    DEFAULT_RADIUS_KM, DEFAULT_IMAGE_SIZE, DEFAULT_SCAN_INTERVAL,
    DEFAULT_MAP_ENABLED, DEFAULT_TILE_URL, CONF_SHOW_LIFELINER_ALERT, DEFAULT_SHOW_LIFELINER_ALERT, CONF_LIFELINERS, DEFAULT_LIFELINERS, is_lifeliner,
    CONF_AUTO_NIGHT_MODE, DEFAULT_AUTO_NIGHT_MODE,
)

_TILE_TTL = 7 * 24 * 60 * 60
_EARTH_CIRCUMFERENCE = 40075016.686

def _settings(entry):
    return {**entry.data, **entry.options}

def _home_coordinates(hass):
    state = hass.states.get("zone.home")
    if state is None:
        return None
    lat = state.attributes.get("latitude")
    lon = state.attributes.get("longitude")
    if lat is None or lon is None:
        return None
    return float(lat), float(lon)

def _tile_xy(lat, lon, zoom):
    lat = max(-85.05112878, min(85.05112878, lat))
    n = 2 ** zoom
    x = (lon + 180.0) / 360.0 * n
    lat_rad = math.radians(lat)
    y = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n
    return x, y

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AircraftRadarCamera(coordinator, hass, entry)])

class AircraftRadarCamera(CoordinatorEntity, Camera):
    def __init__(self, coordinator, hass: HomeAssistant, entry: ConfigEntry):
        CoordinatorEntity.__init__(self, coordinator)
        Camera.__init__(self)
        self.hass = hass
        self.entry = entry
        settings = _settings(entry)
        self._attr_name = settings.get(CONF_NAME, entry.title)
        self._attr_unique_id = f"{entry.entry_id}_camera"
        self._attr_icon = "mdi:radar"
        self._attr_content_type = "image/png"
        self._tile_cache = {}
        self._tile_lock = asyncio.Lock()

    def camera_image(self, width=None, height=None):
        return self._render_image(None)

    async def async_camera_image(self, width=None, height=None):
        settings = _settings(self.entry)
        map_image = None
        if settings.get(CONF_MAP_ENABLED, DEFAULT_MAP_ENABLED):
            coords = self._center_coordinates(settings)
            if coords:
                try:
                    map_image = await self._async_get_map_image(
                        coords[0], coords[1],
                        int(settings.get(CONF_RADIUS, DEFAULT_RADIUS_KM)),
                        int(settings.get(CONF_IMAGE_SIZE, DEFAULT_IMAGE_SIZE)),
                        settings.get(CONF_TILE_URL, DEFAULT_TILE_URL),
                    )
                except Exception:
                    map_image = None
        return await self.hass.async_add_executor_job(self._render_image, map_image)

    def _center_coordinates(self, settings):
        if settings.get(CONF_CENTER_MODE, "home") == "custom":
            return float(settings.get(CONF_LATITUDE, 51.0)), float(settings.get(CONF_LONGITUDE, 4.0))
        return _home_coordinates(self.hass)

    async def _async_get_map_image(self, lat, lon, radius_km, size, tile_url):
        # Choose zoom from the desired ground resolution at the map centre.
        # The radar radius should occupy 50% of the image radius.
        meters_per_pixel = (radius_km * 1000.0) / (size * 0.50)
        resolution = (math.cos(math.radians(lat)) * _EARTH_CIRCUMFERENCE) / (256 * meters_per_pixel)
        zoom = max(2, min(19, int(math.floor(math.log2(max(resolution, 1e-9))))))
        center_x, center_y = _tile_xy(lat, lon, zoom)
        center_px = center_x * 256
        center_py = center_y * 256
        left = center_px - size / 2
        top = center_py - size / 2
        first_tx = math.floor(left / 256)
        last_tx = math.floor((left + size - 1) / 256)
        first_ty = math.floor(top / 256)
        last_ty = math.floor((top + size - 1) / 256)
        n = 2 ** zoom
        canvas = Image.new("RGB", (size, size), (225, 230, 232))
        timeout = aiohttp.ClientTimeout(total=12)
        headers = {"User-Agent": "HomeAssistant-AircraftRadar/1.2 (+https://github.com/kctje/ha-aircraft-radar)"}
        async with self._tile_lock:
            async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                for ty in range(first_ty, last_ty + 1):
                    if ty < 0 or ty >= n:
                        continue
                    for tx in range(first_tx, last_tx + 1):
                        wrapped_tx = tx % n
                        key = (zoom, wrapped_tx, ty)
                        cached = self._tile_cache.get(key)
                        if cached and time.time() - cached[0] < _TILE_TTL:
                            tile_bytes = cached[1]
                        else:
                            url = tile_url.format(z=zoom, x=wrapped_tx, y=ty)
                            async with session.get(url) as response:
                                response.raise_for_status()
                                tile_bytes = await response.read()
                            self._tile_cache[key] = (time.time(), tile_bytes)
                        tile = Image.open(BytesIO(tile_bytes)).convert("RGB")
                        px = int(tx * 256 - left)
                        py = int(ty * 256 - top)
                        canvas.paste(tile, (px, py))
        # Fractional zoom: make the outer range ring occupy exactly 50% of
        # the image radius, regardless of the integer OSM tile zoom level.
        base_pixels_per_km = (256 * (2 ** zoom) * 1000.0) / (_EARTH_CIRCUMFERENCE * math.cos(math.radians(lat)))
        desired_pixels_per_km = (size * 0.43) / radius_km
        zoom_factor = desired_pixels_per_km / base_pixels_per_km
        crop_size = int(size / zoom_factor)
        crop_left = (size - crop_size) // 2
        crop_top = (size - crop_size) // 2
        canvas = canvas.crop((crop_left, crop_top, crop_left + crop_size, crop_top + crop_size))
        canvas = canvas.resize((size, size), Image.Resampling.LANCZOS)
        return canvas, zoom, center_px, center_py, zoom_factor

    def _render_image(self, map_data):
        settings = _settings(self.entry)
        radius = int(settings.get(CONF_RADIUS, DEFAULT_RADIUS_KM))
        size = int(settings.get(CONF_IMAGE_SIZE, DEFAULT_IMAGE_SIZE))
        interval = int(settings.get(CONF_INTERVAL, DEFAULT_SCAN_INTERVAL))
        coords = self._center_coordinates(settings)
        if coords:
            home_lat, home_lon = coords
            center_label = "THUIS" if settings.get(CONF_CENTER_MODE, "home") != "custom" else "CUSTOM"
        else:
            home_lat, home_lon = 51.0, 4.0
            center_label = "GEEN ZONE.HOME"

        sun_state = self.hass.states.get("sun.sun")
        is_night = (
            settings.get(CONF_AUTO_NIGHT_MODE, DEFAULT_AUTO_NIGHT_MODE)
            and sun_state is not None
            and sun_state.state == "below_horizon"
        )
        map_image = map_data[0] if map_data else None
        if map_image is not None:
            image = map_image.resize((size, size))
            # Keep the daytime map readable; make it substantially darker at night.
            overlay_alpha = 178 if is_night else 118
            overlay = Image.new("RGBA", (size, size), (3, 8, 18, overlay_alpha))
            image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
            _, zoom, center_px, center_py, zoom_factor = map_data
            pixels_per_km = (256 * (2 ** zoom) * 1000.0) / (_EARTH_CIRCUMFERENCE * math.cos(math.radians(home_lat)))
            pixels_per_km *= zoom_factor
            scale = radius * pixels_per_km
        else:
            background = (2, 6, 16) if is_night else (8, 18, 30)
            image = Image.new("RGB", (size, size), background)
            center_px = center_py = None
            scale = size * 0.43
            pixels_per_km = scale / radius
        draw = ImageDraw.Draw(image)
        center = size // 2
        ring_color = (100, 175, 190) if map_image is not None else (38, 91, 112)
        text_color = (245, 250, 252) if map_image is not None else (120, 205, 225)
        for fraction in (0.25, 0.5, 0.75, 1.0):
            km = radius * fraction
            r = int(fraction * scale)
            draw.ellipse((center-r, center-r, center+r, center+r), outline=ring_color, width=max(1, size // 400))
            draw.text((center + 8, center-r+5), f"{km:g} km", fill=text_color)
        draw.line((center, 24, center, size-24), fill=ring_color, width=1)
        draw.line((24, center, size-24, center), fill=ring_color, width=1)
        draw.ellipse((center-7, center-7, center+7, center+7), fill=(80, 220, 255), outline="white")
        draw.text((center+12, center+8), center_label, fill=text_color)

        aircraft = self.coordinator.data or []
        visible_count = 0
        for plane in aircraft:
            lat, lon = plane.get("lat"), plane.get("lon")
            if lat is None or lon is None:
                continue
            try:
                lat, lon = float(lat), float(lon)
                dlat = (lat - home_lat) * 111.32
                dlon = (lon - home_lon) * 111.32 * math.cos(math.radians(home_lat))
                distance = math.hypot(dlat, dlon)
            except (TypeError, ValueError):
                continue
            if distance > radius:
                continue
            visible_count += 1
            if map_image is not None:
                plane_tx, plane_ty = _tile_xy(lat, lon, zoom)
                plane_px = plane_tx * 256
                plane_py = plane_ty * 256
                x = center + int((plane_px - center_px) * zoom_factor)
                y = center + int((plane_py - center_py) * zoom_factor)
            else:
                x = center + int((dlon / radius) * scale)
                y = center - int((dlat / radius) * scale)
            track = plane.get("track")
            if track is not None:
                try:
                    angle = math.radians(float(track))
                    ex, ey = x + int(13 * math.sin(angle)), y - int(13 * math.cos(angle))
                    draw.line((x, y, ex, ey), fill=(255, 195, 70), width=3)
                except (TypeError, ValueError):
                    pass
            draw.ellipse((x-6, y-6, x+6, y+6), fill=(255, 195, 70), outline=(255, 245, 210))
            callsign = ""
            if settings.get(CONF_SHOW_CALLSIGN, True):
                callsign = (plane.get("flight") or plane.get("hex") or "").strip()[:10]
            details = []
            altitude = plane.get("alt_baro")
            if settings.get(CONF_SHOW_ALTITUDE, False) and altitude is not None:
                details.append(f"{altitude} ft")
            if settings.get(CONF_SHOW_SPEED, False) and plane.get("gs") is not None:
                details.append(f"{round(float(plane.get('gs')))} kt")
            # Two compact lines prevent long labels from becoming hard to read.
            if callsign:
                draw.text((x+9, y-13), callsign, fill=text_color, stroke_width=1, stroke_fill=(10, 20, 28))
            if details:
                draw.text((x+9, y+2), " / ".join(details), fill=(255, 225, 155), stroke_width=1, stroke_fill=(10, 20, 28))

        selected_lifeliner_numbers = settings.get(CONF_LIFELINERS, DEFAULT_LIFELINERS)
        active_lifeliner_numbers = [n for n in selected_lifeliner_numbers if any(is_lifeliner(p, n) for p in aircraft)]
        show_lifeliner_banner = settings.get(CONF_SHOW_LIFELINER_ALERT, DEFAULT_SHOW_LIFELINER_ALERT) and bool(active_lifeliner_numbers)
        if show_lifeliner_banner:
            banner_height = max(42, size // 12)
            banner_text = " & ".join(f"LIFELINER {n}" for n in active_lifeliner_numbers) + " IN DE LUCHT"
            draw.rectangle((0, 0, size, banner_height), fill=(190, 20, 28))
            draw.text((center, banner_height // 2), banner_text, anchor="mm", fill=(255, 255, 255), stroke_width=1, stroke_fill=(80, 0, 0))
        draw.text((18, max(48, size // 12 + 8) if show_lifeliner_banner else 16), f"AIRCRAFT RADAR | {radius} KM", fill=text_color)
        draw.text((18, size-28), f"Toestellen: {visible_count} | verversing: {interval} sec", fill=text_color)
        if map_image is not None:
            draw.text((size-205, size-16), "© OpenStreetMap contributors", fill=(255, 255, 255))
        output = BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()
