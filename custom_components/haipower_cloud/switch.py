"""Switch platform for HaiPower Cloud / Sandisolar integration."""
import logging
from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import AohaiApiError

from .const import (
    DOMAIN,
    CONF_ENTITY_MODE,
    PROFILE_AUTO,
    PROFILE_BASIC,
    PROFILE_FSF_COMPACT,
    PROFILE_READ_ONLY,
    get_effective_profile,
)
from .coordinator import AohaiDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

SWITCH_CONFIGS = [
    {
        "key": "power_switch",
        "name": "Работа инвертора",
        "param": "onOff",
        "alt_param": "inveterOnOff",
        "alt_telemetry_key": "onoff",
        "icon": "mdi:power",
        "is_basic": True,
    },
    {
        "key": "buzzer_switch",
        "name": "Звуковой сигнал",
        "param": "dspBeepOnOff",
        "icon": "mdi:volume-high",
    },
    {
        "key": "anti_backflow_switch",
        "name": "Защита от обратного потока (нулевая отдача)",
        "param": "localAntiBackflowEnable",
        "icon": "mdi:transmission-tower-export",
        "no_compact": True,
    },
    {
        "key": "ct_enable",
        "name": "Включить внешний трансформатор тока CT",
        "param": "ctMode",
        "icon": "mdi:current-ac",
        "no_compact": True,
    },
    {
        "key": "overload_to_bypass",
        "name": "Переключение перегрузки на байпас",
        "param": "overloadToBypass",
        "icon": "mdi:swap-horizontal-bold",
    },
    {
        "key": "zero_current_enable",
        "name": "Нулевая выходная мощность",
        "param": "zeroCurrentEnable",
        "icon": "mdi:cancel",
        "no_compact": True,
    },
    {
        "key": "vfrt_enable",
        "name": "Включить VFRT",
        "param": "vfrtEn",
        "icon": "mdi:sine-wave",
        "no_compact": True,
    },
    {
        "key": "generator_dry_contact",
        "name": "Сухой контакт генератора",
        "param": "dryControl",
        "icon": "mdi:electric-switch",
        "no_compact": True,
    },
    {
        "key": "ac_charge_enable_switch",
        "name": "Зарядка от электросети",
        "param": "acchargeEn",
        "alt_param": "ubAcChargeEnable",
        "icon": "mdi:battery-charging-wire",
    },
    {
        "key": "eps_enable_switch",
        "name": "Выход EPS (резервное питание)",
        "param": "epSEn",
        "icon": "mdi:home-lightning-bolt",
    },
    {
        "key": "bypass_enable_switch",
        "name": "Режим байпаса",
        "param": "bypassEn",
        "icon": "mdi:swap-horizontal",
    },
    {
        "key": "gen_charge_enable_switch",
        "name": "Зарядка от генератора",
        "param": "genChargeEn",
        "icon": "mdi:generator-portable",
        "no_compact": True,
    },
    {
        "key": "equalization_switch",
        "name": "Выравнивание заряда аккумулятора",
        "param": "equalization",
        "icon": "mdi:battery-sync",
    },
    {
        "key": "force_full_charge_switch",
        "name": "Принудительный полный заряд",
        "param": "ubForceChargeEnable",
        "alt_param": "forceFullCharge",
        "icon": "mdi:battery-arrow-up",
    },
    {
        "key": "bluetooth_switch",
        "name": "Передача данных Bluetooth",
        "param": "ubBluetoothEn",
        "icon": "mdi:bluetooth",
    },
]

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    """Set up HaiPower switches based on model profile."""
    coordinator: AohaiDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    cfg_profile = entry.options.get(CONF_ENTITY_MODE, entry.data.get(CONF_ENTITY_MODE, PROFILE_AUTO))
    effective_profile = get_effective_profile(cfg_profile, coordinator.model_name)

    if effective_profile == PROFILE_READ_ONLY:
        _LOGGER.info("Skipping switch write entities for %s in read-only mode", coordinator.dsn)
        return
    if effective_profile == PROFILE_BASIC:
        configs = [c for c in SWITCH_CONFIGS if c.get("is_basic", False)]
        _LOGGER.info("Setting up %d BASIC switches for %s", len(configs), coordinator.dsn)
    elif effective_profile == PROFILE_FSF_COMPACT:
        configs = [c for c in SWITCH_CONFIGS if not c.get("no_compact", False)]
        _LOGGER.info("Setting up %d FSF COMPACT switches for %s", len(configs), coordinator.dsn)
    else:
        configs = SWITCH_CONFIGS
        _LOGGER.info("Setting up %d switches for %s (profile: %s)", len(configs), coordinator.dsn, effective_profile)

    entities = [AohaiGenericSwitch(coordinator, conf) for conf in configs]
    async_add_entities(entities)


class AohaiGenericSwitch(CoordinatorEntity[AohaiDataUpdateCoordinator], SwitchEntity):
    """Generic switch entity for Sandisolar / HaiPower inverter settings."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: AohaiDataUpdateCoordinator, conf: dict) -> None:
        super().__init__(coordinator)
        self.coordinator = coordinator
        self._conf = conf
        self._param = conf["param"]
        self._alt_param = conf.get("alt_param")
        self._alt_telem = conf.get("alt_telemetry_key")
        self._attr_unique_id = f"{coordinator.dsn}_{conf['key']}"
        self._attr_name = conf["name"]
        self._attr_icon = conf.get("icon", "mdi:toggle-switch")

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.dsn)},
            name=self.coordinator.device_name,
            manufacturer="Sandisolar / Aohai Digital Power",
            model=self.coordinator.model_name,
            serial_number=self.coordinator.dsn,
        )

    @property
    def is_on(self) -> bool | None:
        if not self.coordinator.data:
            return None
        params = self.coordinator.data.get("params", {})
        val = params.get(self._param)
        if val is None and self._alt_param:
            val = params.get(self._alt_param)
        if val is None and self._alt_telem:
            val = self.coordinator.data.get("telemetry", {}).get(self._alt_telem)
        if val is None:
            return None
        try:
            return int(val) == 1
        except (ValueError, TypeError):
            return None

    async def _async_set_state(self, state_val: int) -> None:
        """Set switch parameter to 1 or 0 with error handling."""
        cmds = [f"{self._param}={state_val}"]
        if self._alt_param:
            cmds.append(f"{self._alt_param}={state_val}")
        try:
            await self.coordinator.async_set_parameter(cmds)
        except AohaiApiError as err:
            raise HomeAssistantError(f"Failed to update {self._attr_name}: {err}") from err

    async def async_turn_on(self, **kwargs) -> None:
        _LOGGER.info("Enabling %s (%s)", self._attr_name, self.coordinator.dsn)
        await self._async_set_state(1)

    async def async_turn_off(self, **kwargs) -> None:
        _LOGGER.info("Disabling %s (%s)", self._attr_name, self.coordinator.dsn)
        await self._async_set_state(0)
