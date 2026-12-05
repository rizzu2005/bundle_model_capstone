import unittest
from unittest.mock import patch

from api import app


class DataContractTest(unittest.TestCase):
    @patch("api.db.transaction")
    @patch("api.db.dashboard")
    @patch("api.db.prices", return_value=[])
    def test_empty_groups(self, prices, dashboard, transaction):
        dashboard.return_value = {
            "cycle": None, "cycles": [], "currentDay": 0, "sales": [], "orders": [],
            "losses": [], "predictions": [], "date": "2026-12-05", "completedDays": [],
        }
        response = app.test_client().get("/api/v1/data")
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(set(response.json), {"actual", "predictions", "business"})
        self.assertIsNone(response.json["actual"]["current_stock"])
        self.assertIsNone(response.json["business"]["active_cycle_id"])
        self.assertEqual(response.json["predictions"], [])
