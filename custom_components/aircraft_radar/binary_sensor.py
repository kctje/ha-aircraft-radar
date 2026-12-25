from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN, is_lifeliner


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([LifelinerBinarySensor(coordinator, entry, str(n)) for n in range(1, 5)])


class LifelinerBinarySensor(CoordinatorEntity, BinarySensorEntity):
    _attr_icon = "mdi:helicopter"
    _attr_device_class = "running"

    def __init__(self, coordinator, entry: ConfigEntry, number: str):
        super().__init__(coordinator)
        self.number = number
        self._attr_name = f"Lifeliner {number} in de lucht"
        self._attr_unique_id = f"{entry.entry_id}_lifeliner{number}"

    @property
    def is_on(self):
        return any(is_lifeliner(a, self.number) for a in (self.coordinator.data or []))

    @property
    def extra_state_attributes(self):
        for aircraft in (self.coordinator.data or []):
            if is_lifeliner(aircraft, self.number):
                return {
                    "callsign": (aircraft.get("flight") or aircraft.get("callsign") or "").strip(),
                    "registration": aircraft.get("r"),
                    "altitude_ft": aircraft.get("alt_baro"),
                    "ground_speed_kt": aircraft.get("gs"),
                }
        return {}
