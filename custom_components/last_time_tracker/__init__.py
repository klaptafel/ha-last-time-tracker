"""Last Time Tracker integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.loader import async_get_integration

from .const import DOMAIN, PLATFORMS
from .data import LastTimeTrackerConfigEntry, LastTimeTrackerData
from .services import async_setup_services

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the Last Time Tracker integration and register services.

    The one shared LastTimeTrackerData instance (see its own docstring: a
    single Store covering every topic, not one per entry) is built here,
    not lazily in async_setup_entry -- async_setup always runs exactly once,
    before any topic's own config entry, so there's no "first entry creates
    it" race to guard against anymore. entity_map (arbitrary entity_id ->
    entry_id, used by services.py's own cross-entry target resolution, which
    has no single entry of its own to work from) has nowhere else to live
    but this domain-wide dict either."""
    data = LastTimeTrackerData(hass)
    await data.async_load()
    # sw_version/configuration_url for every topic's own device_info (see
    # data.py's own build_device_info) -- fetched once here, not per-topic,
    # same reasoning ha-update-manager's own device.py already documents:
    # a version/doc-link only actually changes across a reload anyway,
    # exactly when this whole dict is rebuilt. `documentation` is
    # manifest.json's own field (confirmed against HA core's own
    # loader.py: `Integration.documentation` returns
    # `self.manifest.get("documentation")`), used as the device info
    # page's own "Visit" link since, unlike ha-update-manager, this
    # integration has no sidebar panel of its own to link to instead --
    # direct user feedback, 2026-08-07: "Visit kan in veel gevallen de
    # GitHub repo zijn".
    integration = await async_get_integration(hass, DOMAIN)
    hass.data[DOMAIN] = {
        "data": data,
        "entity_map": {},
        "sw_version": str(integration.version),
        "configuration_url": integration.documentation,
    }
    await async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: LastTimeTrackerConfigEntry) -> bool:
    """Set up a topic from a config entry."""
    data = hass.data[DOMAIN]["data"]
    data.ensure_entry(entry.entry_id)
    entry.runtime_data = data
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LastTimeTrackerConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        entry.runtime_data = None
    return unloaded


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate old config entry to a new version."""
    _LOGGER.debug("Migrating Last Time Tracker entry from version %s", entry.version)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: LastTimeTrackerConfigEntry) -> None:
    """Clean up storage when a topic is deleted."""
    await hass.data[DOMAIN]["data"].async_remove_entry(entry.entry_id)
