import json
import logging
import csv
from collections import defaultdict
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import model_siklus
from xgboost.core import XGBoostError


LOGGER = logging.getLogger("apm-api")
DATA_DIR = Path(__file__).resolve().parent / "dashboard" / "dash" / "data"


def load_analytics():
    daily_path = DATA_DIR / "dataset_harian_bersih.csv"
    purchase_path = DATA_DIR / "pembelian_bersih.csv"
    daily = []
    with daily_path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            sales_kg = float(row["kg_terjual"] or 0)
            revenue = float(row["pendapatan"] or 0)
            purchases_kg = float(row["kg_beli"] or 0)
            purchase_cost = float(row["modal_beli"] or 0)
            daily.append({
                "date": row["tanggal"],
                "sales_kg": sales_kg,
                "revenue": revenue,
                "purchases_kg": purchases_kg,
                "purchase_cost": purchase_cost,
                "stock_kg": float(row["stok_akhir_kg"] or 0),
                "shrinkage_kg": float(row["susut_kg"] or 0),
                "mortality_kg": float(row["mati_kg"] or 0),
                "negative_stock": int(row["flag_stok_negatif"] or 0),
                "sell_price": revenue / sales_kg if sales_kg else None,
                "buy_price": purchase_cost / purchases_kg if purchases_kg else None,
            })

    weekly = defaultdict(lambda: {"purchases_kg": 0.0, "sales_kg": 0.0, "revenue": 0.0, "purchase_cost": 0.0})
    for row in daily:
        date = datetime.strptime(row["date"], "%Y-%m-%d").date()
        week = f"{date.isocalendar().year}-W{date.isocalendar().week:02d}"
        weekly[week]["purchases_kg"] += row["purchases_kg"]
        weekly[week]["sales_kg"] += row["sales_kg"]
        weekly[week]["revenue"] += row["revenue"]
        weekly[week]["purchase_cost"] += row["purchase_cost"]

    prices = []
    with purchase_path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            price = float(row["harga_per_kg"] or row["harga_implisit"] or 0)
            if int(row["flag_harga_tidak_wajar"] or 0) == 0 and price > 0:
                prices.append({
                    "date": row["tanggal"],
                    "supplier": row["jenis_supplier"],
                    "kg": float(row["kg"]),
                    "price_per_kg": price,
                })
    prices.sort(key=lambda item: item["date"], reverse=True)

    return {
        "daily": daily[-30:],
        "weekly": [
            {
                "week": week,
                "purchases_kg": round(values["purchases_kg"], 1),
                "sales_kg": round(values["sales_kg"], 1),
                "sell_price": round(values["revenue"] / values["sales_kg"]) if values["sales_kg"] else 0,
                "buy_price": round(values["purchase_cost"] / values["purchases_kg"]) if values["purchases_kg"] else 0,
            }
            for week, values in sorted(weekly.items())[-12:]
        ],
        "prices": prices[:20],
        "kg_per_ekor": json.loads((DATA_DIR.parent.parent.parent / "parameter_data.json").read_text(encoding="utf-8"))["kg_per_ekor"],
        "source": "dashboard/dash/data",
    }


class ApiHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/analytics":
            try:
                self._send_json(200, load_analytics())
            except (OSError, KeyError, ValueError):
                LOGGER.exception("Gagal membaca data analisis dashboard.")
                self._send_json(500, {"detail": "Data analisis pada folder dashboard tidak dapat dibaca."})
            return
        if self.path != "/api/health":
            self._send_json(404, {"detail": "Rute tidak ditemukan."})
            return
        self._send_json(200, {"status": "ok", "model": "ready"})

    def do_POST(self):
        if self.path != "/api/predict":
            self._send_json(404, {"detail": "Rute tidak ditemukan."})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 16_384:
                self._send_json(400, {"detail": "Ukuran permintaan tidak valid."})
                return
            payload = json.loads(self.rfile.read(length))
            result = model_siklus.predict_cycle(
                total_ayam_kg=payload["total_ayam_kg"],
                harga_beli_per_kg=payload["harga_beli_per_kg"],
                harga_jual_per_kg=payload["harga_jual_per_kg"],
                penjualan_kg=payload["penjualan_kg"],
                hari_mulai=payload.get("hari_mulai", 0),
            )
            result["estimasi_penyusutan"] = model_siklus.estimasi_penyusutan(
                total_ayam_kg=payload["total_ayam_kg"],
                penjualan_kg=payload["penjualan_kg"],
            )
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            self._send_json(400, {"detail": f"Data permintaan tidak lengkap atau tidak valid: {error}"})
            return
        except XGBoostError:
            LOGGER.exception("Model XGBoost gagal memuat atau memproses prediksi.")
            self._send_json(500, {"detail": "Model hari pertama gagal memuat. Periksa versi atau file model XGBoost."})
        except ValueError as error:
            self._send_json(400, {"detail": str(error)})
        except Exception:
            LOGGER.exception("Model gagal memproses prediksi.")
            self._send_json(500, {"detail": "Model gagal memproses prediksi. Periksa log layanan."})
            return

        self._send_json(200, result)

    def _send_json(self, status, payload):
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format_string, *args):
        LOGGER.info("%s - %s", self.address_string(), format_string % args)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    server = ThreadingHTTPServer(("127.0.0.1", 8000), ApiHandler)
    LOGGER.info("APM model API berjalan di http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        LOGGER.info("APM model API dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
