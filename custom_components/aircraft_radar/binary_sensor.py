from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN, is_lifeliner2


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([Lifeliner2BinarySensor(coordinator, entry)])


class Lifeliner2BinarySensor(CoordinatorEntity, BinarySensorEntity):
    _attr_name = "Lifeliner 2 in de lucht"
    _attr_icon = "mdi:helicopter"
    _attr_device_class = "running"

    def __init__(self, coordinator, entry: ConfigEntry):
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_lifeliner2"

    @property
    def is_on(self):
        return any(is_lifeliner2(aircraft) for aircraft in (self.coordinator.data or []))

    @property
    def extra_state_attributes(self):
        for aircraft in (self.coordinator.data or []):
            if is_lifeliner2(aircraft):
                return {
                    "callsign": (aircraft.get("flight") or aircraft.get("callsign") or "").strip(),
                    "registration": aircraft.get("r"),
                    "altitude_ft": aircraft.get("alt_baro"),
                    "ground_speed_kt": aircraft.get("gs"),
                }
        return {}
