
import asyncio


# Simulated warehouse inventory API
async def fetch_inventory(sku: str):
    await asyncio.sleep(0.1)

    inventory_data = {
        "SKU101": {
            "warehouse": "Hyderabad",
            "available_stock": 120
        },
        "SKU102": {
            "warehouse": "Bangalore",
            "available_stock": 75
        },
        "SKU1001": {
            "warehouse": "Hyderabad",
            "available_stock": 150
        }
    }

    return inventory_data.get(
        sku,
        {
            "warehouse": "Unknown",
            "available_stock": 0
        }
    )


# Simulated shipping tracking API
async def fetch_shipping(shipment_id: str):
    await asyncio.sleep(0.1)

    shipping_data = {
        "SHIP101": {
            "tracking_number": "TRK123456",
            "status": "In Transit"
        },
        "SHIP102": {
            "tracking_number": "TRK789012",
            "status": "Delivered"
        },
        "SHIP3001": {
            "tracking_number": "TRK300100",
            "status": "In Transit"
        }
    }

    return shipping_data.get(
        shipment_id,
        {
            "tracking_number": None,
            "status": "Not Found"
        }
    )


# Fetch inventory and shipping information in parallel
async def enrich_order(sku: str, shipment_id: str):
    inventory, shipping = await asyncio.gather(
        fetch_inventory(sku),
        fetch_shipping(shipment_id)
    )

    return {
        "inventory": inventory,
        "shipping": shipping
    }
