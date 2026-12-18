
import unittest
import asyncio

from app.services.enrichment_service import (
    fetch_inventory,
    fetch_shipping,
    enrich_order
)


class TestEnrichmentService(unittest.TestCase):

    def test_inventory_lookup(self):
        result = asyncio.run(fetch_inventory("SKU101"))

        self.assertEqual(result["warehouse"], "Hyderabad")
        self.assertEqual(result["available_stock"], 120)

    def test_shipping_lookup(self):
        result = asyncio.run(fetch_shipping("SHIP101"))

        self.assertEqual(result["tracking_number"], "TRK123456")
        self.assertEqual(result["status"], "In Transit")

    def test_unknown_sku(self):
        result = asyncio.run(fetch_inventory("UNKNOWN"))

        self.assertEqual(result["available_stock"], 0)

    def test_unknown_shipment(self):
        result = asyncio.run(fetch_shipping("UNKNOWN"))

        self.assertEqual(result["status"], "Not Found")

    def test_parallel_order_enrichment(self):
        result = asyncio.run(
            enrich_order("SKU101", "SHIP101")
        )

        self.assertEqual(
            result["inventory"]["available_stock"], 120
        )
        self.assertEqual(
            result["shipping"]["status"], "In Transit"
        )


if __name__ == "__main__":
    unittest.main()
