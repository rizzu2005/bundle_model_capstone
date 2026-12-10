import csv
import unittest
from pathlib import Path

from model_siklus import model_ready, predict_cycle


DATASET = (
    Path(__file__).resolve().parents[1]
    / "dashboard"
    / "dash"
    / "data"
    / "dataset_dummy_siklus3hari.csv"
)


class DummySiklusModelTest(unittest.TestCase):
    def test_day_two_forecast_is_available_when_day_one_is_closed_without_sales(self):
        result = predict_cycle(
            total_ayam_kg=1000,
            total_ayam_ekor=1000,
            harga_beli_per_kg=35000,
            harga_jual_per_kg=43000,
            penjualan_kg=[0, None, None],
        )

        self.assertEqual([item["hari"] for item in result["estimasi_penyusutan"]], [2])
        self.assertEqual(result["estimasi_penyusutan"][0]["input_sampai_hari"], 1)

    def test_loss_estimates_forecast_the_day_after_each_completed_snapshot(self):
        self.assertTrue(model_ready())
        with DATASET.open(encoding="utf-8", newline="") as stream:
            row = next(csv.DictReader(stream))

        total_kg = float(row["total_ayam_awal_kg"])
        sales = [float(row[f"penjualan_hari{day}_kg"]) for day in range(1, 4)]
        loss_predictions = []
        for day in range(1, 4):
            with self.subTest(day=day):
                result = predict_cycle(
                    total_ayam_kg=total_kg,
                    total_ayam_ekor=int(row["total_ayam_awal_ekor"]),
                    harga_beli_per_kg=float(row["harga_beli_per_kg"]),
                    harga_jual_per_kg=float(row["harga_jual_per_kg"]),
                    penjualan_kg=sales[:day] + [None] * (3 - day),
                    hari_mulai=int(row["hari_mulai"]),
                )
                estimates = result["estimasi_penyusutan"]
                self.assertEqual(result["hari_terisi"], day)
                expected_loss_days = [day + 1] if day < 3 else []
                self.assertEqual([estimate["hari"] for estimate in estimates], expected_loss_days)
                self.assertIn(
                    ("Linear Regression" if day in (1, 3) else "Random Forest"),
                    result["model"],
                )
                if estimates:
                    latest = estimates[-1]
                    self.assertEqual(latest["input_sampai_hari"], day)
                    self.assertGreaterEqual(latest["susut_kg"], 0)
                    self.assertGreaterEqual(latest["mati_kg"], 0)
                    self.assertEqual(latest["sumber_data"], "Dummy_Harian")
                    self.assertEqual(
                        latest["model_susut"],
                        "Random Forest susut_kg (Dummy_Harian)",
                    )
                    self.assertEqual(
                        latest["model_mati"],
                        "Random Forest mati_kg (Dummy_Harian)",
                    )
                    if day == 1:
                        self.assertEqual(latest["mati_kg"], 0)
                    loss_predictions.append((latest["susut_kg"], latest["mati_kg"]))
        self.assertGreater(len(set(loss_predictions)), 1)


if __name__ == "__main__":
    unittest.main()
