"""Device registry tests for the media player (pytest-homeassistant-custom-component)."""

from unittest.mock import patch

import pytest
from homeassistant.const import CONF_HOST, CONF_MAC, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.storybutton.const import DOMAIN
from custom_components.storybutton.storybutton import DeviceDescription, Storybutton

_FETCH = "custom_components.storybutton.async_fetch_device_description"
_MAC = "34:85:18:00:00:01"


async def _setup_device(
    hass: HomeAssistant, udn: str, mac: str | None, **fetch
) -> dr.DeviceEntry:
    """Set up an entry through HA and return the device it registered."""
    data = {CONF_HOST: "192.168.7.48", CONF_NAME: "Amelia"}
    if mac:
        data[CONF_MAC] = mac
    entry = MockConfigEntry(domain=DOMAIN, unique_id=udn, minor_version=1, data=data)
    entry.add_to_hass(hass)
    with (
        patch(_FETCH, **fetch),
        patch.object(Storybutton, "get_power_status", return_value=False),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert len(devices) == 1
    return devices[0]


@pytest.mark.parametrize(
    ("mac", "connections"),
    [(_MAC, {(dr.CONNECTION_NETWORK_MAC, _MAC)}), (None, set())],
)
async def test_device_registered(
    hass: HomeAssistant,
    caplog: pytest.LogCaptureFixture,
    device_description: DeviceDescription,
    mac: str | None,
    connections: set[tuple[str, str]],
) -> None:
    """The device carries device.xml metadata, and the MAC only when known."""
    device = await _setup_device(
        hass, device_description.udn, mac, return_value=device_description
    )

    assert device.identifiers == {(DOMAIN, device_description.udn)}
    assert device.connections == connections
    assert device.name == "Amelia"
    assert device.manufacturer == device_description.manufacturer
    assert device.model == device_description.model
    assert device.sw_version == device_description.sw_version
    assert "device infos are dataclasses" not in caplog.text
    assert "device_registry.async_get_device`" not in caplog.text


async def test_device_registered_when_unreachable(
    hass: HomeAssistant, device_description: DeviceDescription
) -> None:
    """Without device.xml the device still registers with the default manufacturer."""
    device = await _setup_device(
        hass, device_description.udn, _MAC, side_effect=OSError("unreachable")
    )

    assert device.manufacturer == "Storybutton"
    assert device.model is None
    assert device.sw_version is None
