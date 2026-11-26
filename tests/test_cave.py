import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

import custom_components.cave_vin_locale  # noqa: F401 — preload the local namespace before HA looks for custom integrations

pytestmark = pytest.mark.usefixtures("enable_custom_integrations")


async def test_cave_workflow(hass, hass_ws_client, hass_storage):
    entry = MockConfigEntry(
        domain="cave_vin_locale",
        title="Cave à vin",
        data={
            "temperature": "sensor.cave_temperature",
            "humidity": "sensor.cave_humidity",
            "light": "light.cave",
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    ws = await hass_ws_client(hass)

    async def call(i, action="get", **fields):
        await ws.send_json({"id": i, "type": f"cave_vin_locale/{action}", **fields})
        return await ws.receive_json()

    initial = await call(1)
    assert initial["result"]["entities"]["light"] == "light.cave"
    assert initial["result"]["wines"] == []
    added = await call(
        2,
        "add",
        name="  Les Vignes  ",
        vintage=2020,
        quantity=3,
        barcode="0123456789012",
    )
    assert added["success"], added
    wine_id = added["result"]["wine_id"]
    out = await call(3, "move", wine_id=wine_id, delta=-1, note="Dégustation")
    assert out["success"], out
    refused = await call(4, "move", wine_id=wine_id, delta=-3)
    assert refused["error"]["code"] == "invalid_stock"
    result = (await call(5))["result"]
    assert result["wines"][0]["name"] == "Les Vignes"
    assert result["wines"][0]["quantity"] == 2
    assert [m["delta"] for m in result["movements"]] == [3, -1]
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert (await call(6))["result"] == result


async def test_config_flow(hass):
    start = await hass.config_entries.flow.async_init(
        "cave_vin_locale", context={"source": "user"}
    )
    assert start["type"] == "form"
    done = await hass.config_entries.flow.async_configure(start["flow_id"], {})
    assert done["type"] == "create_entry"
    await hass.async_block_till_done()


async def test_panel_asset_is_served(hass, hass_client):
    entry = MockConfigEntry(domain="cave_vin_locale", title="Cave à vin")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    client = await hass_client()
    response = await client.get("/cave_vin_locale_assets/panel.js")
    assert response.status == 200
    assert "customElements.define('cave-a-vin-panel'" in await response.text()


async def test_non_admin_cannot_read_inventory(hass, hass_ws_client, hass_admin_user):
    entry = MockConfigEntry(domain="cave_vin_locale", title="Cave à vin")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    hass_admin_user.groups = []
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "cave_vin_locale/get"})
    assert (await ws.receive_json())["error"]["code"] == "unauthorized"


async def test_barcode_result_is_only_a_suggestion(
    hass, hass_ws_client, aioclient_mock
):
    entry = MockConfigEntry(domain="cave_vin_locale", title="Cave à vin")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    url = "https://world.openfoodfacts.org/api/v3/product/0123456789012?fields=product_name,brands"
    aioclient_mock.get(
        url,
        json={
            "status": 1,
            "product": {"product_name": "Test rouge", "brands": "Domaine test"},
        },
    )
    ws = await hass_ws_client(hass)
    await ws.send_json(
        {"id": 1, "type": "cave_vin_locale/lookup", "barcode": "0123456789012"}
    )
    data = await ws.receive_json()
    assert data["result"] == {
        "name": "Test rouge",
        "producer": "Domaine test",
        "source": "Open Food Facts",
    }
    await ws.send_json({"id": 2, "type": "cave_vin_locale/get"})
    assert (await ws.receive_json())["result"]["wines"] == []
    aioclient_mock.get(url.replace("0123456789012", "99999999"), status=404)
    await ws.send_json(
        {"id": 3, "type": "cave_vin_locale/lookup", "barcode": "99999999"}
    )
    assert (await ws.receive_json())["result"] is None
