import unittest
from datetime import date
from types import SimpleNamespace

from advisor_analysis import analysis_view, resolve_scope


class AdvisorAnalysisTest(unittest.TestCase):
    today = date(2026, 12, 11)

    def setUp(self):
        self.contract = {
            "business": {"active_cycle_id": 11, "current_day": 2, "cycles": [
                {"id": number, "name": f"Siklus {number}", "status": status,
                 "started_at": start, "initial_stock_kg": 12, "initial_stock_birds": 12,
                 "purchase_capital_rp": 420000, "purchase_price_rp_per_kg": 35000}
                for number, status, start in [(9, "completed", "2026-12-05"),
                                              (10, "completed", "2026-12-08"),
                                              (11, "active", "2026-12-11")]
            ]},
            "actual": {
                "as_of_date": self.today.isoformat(),
                "current_stock": {"book_kg": 9, "book_birds": 9},
                "orders": [
                    {"cycle_id": 10, "day": 2, "date": "2026-12-10", "total_kg": 2, "total_rp": 80000, "quantity_birds": 2},
                    {"cycle_id": 11, "day": 1, "date": "2026-12-10", "total_kg": 3, "total_rp": 120000, "quantity_birds": 3},
                    {"cycle_id": 11, "day": 2, "date": "2026-12-11", "total_kg": 1, "total_rp": 40000, "quantity_birds": 1},
                ],
                "sales": [
                    {"cycle_id": 10, "day": 1, "date": "2026-12-09", "sold_kg": 0, "revenue_rp": 0},
                    {"cycle_id": 10, "day": 2, "date": "2026-12-10", "sold_kg": 2, "revenue_rp": 80000},
                    {"cycle_id": 11, "day": 1, "date": "2026-12-10", "sold_kg": 3, "revenue_rp": 120000},
                    {"cycle_id": 11, "day": 2, "date": "2026-12-11", "sold_kg": 1, "revenue_rp": 40000},
                ],
                "stock_losses": [{"cycle_id": 10, "day": 2, "kind": "shrinkage", "weight_kg": 0.5}],
            },
            "predictions": [
                {"cycle_id": 10, "input_through_day": 1, "status": "Rugi", "estimated_profit_rp": -2000, "estimated_profit_pct": -1},
                {"cycle_id": 10, "input_through_day": 2, "status": "Untung", "estimated_profit_rp": 8000, "estimated_profit_pct": 4},
            ],
        }

    def analyze(self, question, *history):
        scope = resolve_scope(question, [SimpleNamespace(role="user", text=text) for text in history], self.today)
        return analysis_view(self.contract, scope, "10")

    def test_daily_preserves_zero_missing_and_exact_day_prediction(self):
        first = self.analyze("Berapa pendapatan H1 Siklus ke-10?")["rows"][0]
        second = self.analyze("Bagaimana Hari kedua Siklus 10?")["rows"][0]
        third = self.analyze("Berapa sisa stok Hari 3 Siklus 10?")["rows"][0]
        self.assertEqual((first["revenue"], first["prediction_status"]), (0, "Rugi"))
        self.assertEqual((second["revenue"], second["stock_kg"], second["profit_rp"]), (80000, 9.5, 8000))
        self.assertEqual(third["status"], "Belum tercatat")
        self.assertIsNone(third["revenue"])
        self.assertIsNone(third["stock_kg"])

    def test_date_aggregates_recorded_dates_without_double_counting(self):
        for question in ("Berapa pesanan tanggal 10 Desember 2026?", "Bagaimana penjualan kemarin?"):
            report = self.analyze(question)
            self.assertEqual([row["label"] for row in report["rows"]], ["Siklus 10", "Siklus 11"])
            self.assertEqual(report["total"]["revenue"], 200000)
        self.assertEqual(self.analyze("Berapa pendapatan hari ini?")["total"]["revenue"], 40000)
        self.assertEqual(self.analyze("Bagaimana penjualan minggu ini?")["total"]["revenue"], 240000)
        self.assertEqual(self.analyze("Berapa penjualan 6 Desember 2026?")["rows"], [])

    def test_comparison_scopes_and_rankings(self):
        day_report = self.analyze("Bandingkan Hari 1 dan Hari 2 Siklus 10")
        self.assertEqual(day_report["changes"]["revenue"], {"difference": 80000, "percent": None})
        self.assertEqual(len(self.analyze("Bandingkan semua hari Siklus 10")["rows"]), 3)
        cycles = self.analyze("Bandingkan Siklus 10 dan Siklus 11")
        self.assertEqual(cycles["changes"]["revenue"]["percent"], 100)
        self.assertIn("sementara", " ".join(cycles["notes"]))
        self.assertEqual(len(self.analyze("Bandingkan tiga siklus terakhir")["rows"]), 3)
        self.assertEqual(self.analyze("Siklus mana yang punya pendapatan tertinggi?")["ranking"]["labels"], ["Siklus 11"])
        self.assertEqual(self.analyze("Kapan penjualan paling tinggi?")["ranking"]["labels"], ["2026-12-10"])
        self.assertEqual(self.analyze("Rangkum Siklus 20")["rows"], [])

    def test_followups_reuse_day_scope_and_switch_cycle(self):
        summary = "Rangkum hasil Siklus 10"
        day = "Kalau Hari 2 bagaimana?"
        compare = "Bandingkan dengan Hari 1."
        switch = "Kalau Siklus 11?"
        self.assertEqual(self.analyze(day, summary)["rows"][0]["label"], "Hari 2 · Siklus 10")
        self.assertEqual(len(self.analyze(compare, summary, day)["rows"]), 2)
        self.assertEqual(self.analyze(switch, summary, day, compare)["rows"][0]["label"], "Hari 2 · Siklus 11")
        self.assertEqual(self.analyze("Kenapa hasilnya lebih rendah?", day, compare, "Siklus 10", switch)["kind"], "cycles")
        self.assertEqual(self.analyze("Hari 1")["rows"][0]["label"], "Hari 1 · Siklus 11")
        self.assertEqual(self.analyze("Rangkum siklus sebelumnya")["rows"][0]["label"], "Siklus 10")
