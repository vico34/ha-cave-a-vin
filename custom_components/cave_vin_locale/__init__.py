"""Local wine inventory and its Home Assistant panel."""

from asyncio import Lock
from copy import deepcopy
from pathlib import Path
from uuid import uuid4

import aiohttp
import voluptuous as vol
from homeassistant.components import frontend, panel_custom
from homeassistant.components import websocket_api as ws
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util.dt import utcnow

DOMAIN = "cave_vin_locale"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
VERSION = "0.1.1"
BARCODE = vol.Match(r"^(?:[0-9]{8}|[0-9]{12,14})$")
QUANTITY = vol.All(int, vol.Range(min=1, max=10000))
TEXT = vol.All(str, str.strip, vol.Length(max=200))


async def async_setup(hass, config):
    for command in (get, add, move, lookup):
        ws.async_register_command(hass, command)
    return True


async def async_setup_entry(hass, entry):
    store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
    entry.runtime_data = {
        "store": store,
        "inventory": await store.async_load() or {"wines": [], "movements": []},
        "lock": Lock(),
    }
    if not hass.data.get(f"{DOMAIN}_assets"):
        assets = Path(__file__).parent / "frontend"
        await hass.http.async_register_static_paths(
            [StaticPathConfig("/cave_vin_locale_assets", str(assets), False)]
        )
        hass.data[f"{DOMAIN}_assets"] = True
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=DOMAIN,
        webcomponent_name="cave-a-vin-panel",
        sidebar_title="Cave à vin",
        sidebar_icon="mdi:bottle-wine-outline",
        module_url=f"/cave_vin_locale_assets/panel.js?v={VERSION}",
        require_admin=True,
    )
    hass.data[DOMAIN] = entry
    return True


async def async_unload_entry(hass, entry):
    hass.data.pop(DOMAIN, None)
    frontend.async_remove_panel(hass, DOMAIN, warn_if_unknown=False)
    return True


def entry_for(hass, conn, msg):
    entry = hass.data.get(DOMAIN)
    if entry is None:
        conn.send_error(msg["id"], "not_loaded", "La cave à vin n’est pas chargée.")
    return entry


@ws.websocket_command({vol.Required("type"): "cave_vin_locale/get"})
@ws.require_admin
@ws.async_response
async def get(hass, conn, msg):
    if (entry := entry_for(hass, conn, msg)) is not None:
        conn.send_result(
            msg["id"], {"entities": dict(entry.data), **entry.runtime_data["inventory"]}
        )


async def record(entry, conn, msg, wine_id, delta, wine=None):
    runtime = entry.runtime_data
    async with runtime["lock"]:
        data = deepcopy(runtime["inventory"])
        if wine is not None:
            data["wines"].append(wine)
        else:
            wine = next((row for row in data["wines"] if row["id"] == wine_id), None)
        if wine is None:
            conn.send_error(msg["id"], "not_found", "Référence inconnue.")
            return
        if wine["quantity"] + delta < 0:
            conn.send_error(
                msg["id"], "invalid_stock", "Stock insuffisant pour cette sortie."
            )
            return
        wine["quantity"] += delta
        data["movements"].append(
            {
                "wine_id": wine_id,
                "delta": delta,
                "date": utcnow().isoformat(),
                "note": msg.get("note", ""),
            }
        )
        await runtime["store"].async_save(data)
        runtime["inventory"] = data
        conn.send_result(msg["id"], {"wine_id": wine_id, "quantity": wine["quantity"]})


@ws.websocket_command(
    {
        vol.Required("type"): "cave_vin_locale/add",
        vol.Required("name"): vol.All(TEXT, vol.Length(min=1)),
        vol.Optional("producer"): TEXT,
        vol.Optional("region"): TEXT,
        vol.Optional("location"): TEXT,
        vol.Optional("vintage"): vol.All(int, vol.Range(min=1900, max=2100)),
        vol.Optional("barcode"): BARCODE,
        vol.Optional("quantity", default=1): QUANTITY,
        vol.Optional("note"): TEXT,
    }
)
@ws.require_admin
@ws.async_response
async def add(hass, conn, msg):
    if (entry := entry_for(hass, conn, msg)) is not None:
        wine_id = uuid4().hex
        wine = {
            key: msg[key]
            for key in ("name", "producer", "region", "location", "vintage", "barcode")
            if key in msg
        }
        await record(
            entry,
            conn,
            msg,
            wine_id,
            msg["quantity"],
            wine | {"id": wine_id, "quantity": 0},
        )


@ws.websocket_command(
    {
        vol.Required("type"): "cave_vin_locale/move",
        vol.Required("wine_id"): vol.Match(r"^[a-f0-9]{32}$"),
        vol.Required("delta"): vol.All(
            int, vol.Range(min=-10000, max=10000), vol.NotIn([0])
        ),
        vol.Optional("note"): TEXT,
    }
)
@ws.require_admin
@ws.async_response
async def move(hass, conn, msg):
    if (entry := entry_for(hass, conn, msg)) is not None:
        await record(entry, conn, msg, msg["wine_id"], msg["delta"])


@ws.websocket_command(
    {vol.Required("type"): "cave_vin_locale/lookup", vol.Required("barcode"): BARCODE}
)
@ws.require_admin
@ws.async_response
async def lookup(hass, conn, msg):
    if entry_for(hass, conn, msg) is None:
        return
    session = async_get_clientsession(hass)
    url = f"https://world.openfoodfacts.org/api/v3/product/{msg['barcode']}?fields=product_name,brands"
    try:
        async with session.get(
            url,
            timeout=aiohttp.ClientTimeout(total=8),
            headers={
                "User-Agent": f"HA-Cave-a-vin/{VERSION} (Home Assistant custom integration)"
            },
            allow_redirects=False,
        ) as response:
            if response.status == 404:
                conn.send_result(msg["id"], None)
                return
            response.raise_for_status()
            payload = await response.json()
            product = payload.get("product", {})
            name = str(product.get("product_name") or "").strip()[:200]
            if not name:
                conn.send_result(msg["id"], None)
                return
            conn.send_result(
                msg["id"],
                {
                    "name": name,
                    "producer": str(product.get("brands") or "").strip()[:200],
                    "source": "Open Food Facts",
                },
            )
    except (aiohttp.ClientError, TimeoutError, ValueError, AttributeError):
        conn.send_error(
            msg["id"],
            "catalog_unavailable",
            "Catalogue indisponible. Saisie manuelle possible.",
        )
