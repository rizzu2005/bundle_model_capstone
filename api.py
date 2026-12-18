import csv
import logging
import os
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import psycopg2
from flask import Flask, g, jsonify, request, send_file
from pydantic import ValidationError
from waitress import serve
from werkzeug.exceptions import HTTPException

import model_siklus
import operations as db
from chatbot import chatbot_bp
from data_contract import grouped_data
from demo_access import DemoAccess, SESSION_COOKIE, SESSION_PATH, SESSION_SECONDS
from history_export import XLSX_MIMETYPE, csv_report, excel_report, export_rows
from schemas import Cycle, CycleName, DailyAction, HistoryExport, Loss, LossTotals, OperationalDate, Order, Prediction


LOGGER = logging.getLogger("apm-api")
DATA_DIR = Path(__file__).resolve().parent / "dashboard" / "dash" / "data"


def load_analytics(*, full_history=False):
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
        weekly[week].setdefault("date", row["date"])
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
        "daily": daily if full_history else daily[-30:],
        "weekly": [
            {
                "week": week,
                "date": values["date"],
                "purchases_kg": round(values["purchases_kg"], 1),
                "sales_kg": round(values["sales_kg"], 1),
                "sell_price": round(values["revenue"] / values["sales_kg"]) if values["sales_kg"] else 0,
                "buy_price": round(values["purchase_cost"] / values["purchases_kg"]) if values["purchases_kg"] else 0,
            }
            for week, values in (sorted(weekly.items()) if full_history else sorted(weekly.items())[-12:])
        ],
        "prices": prices[:20],
        "kg_per_ekor": model_siklus.KG_PER_EKOR,
        "source": "dashboard/dash/data",
    }


db.load_database_environment()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16_384
app.register_blueprint(chatbot_bp)

demo_mode = os.getenv("APM_DEMO_MODE", "0")
if demo_mode not in {"0", "1"}:
    raise RuntimeError("APM_DEMO_MODE must be 0 or 1.")
if demo_mode == "1":
    chat_per_peer = int(os.getenv("APM_DEMO_CHAT_PER_MINUTE_PER_PEER", "5"))
    chat_total = int(os.getenv("APM_DEMO_CHAT_PER_MINUTE_TOTAL", "12"))
    if chat_per_peer < 1 or chat_total < 1:
        raise RuntimeError("Demo chat limits must be positive integers.")
    app.extensions["apm_demo_access"] = DemoAccess(
        os.getenv("APM_DEMO_ACCESS_KEY", ""),
        chat_per_peer=chat_per_peer,
        chat_total=chat_total,
    )


@app.before_request
def require_demo_access():
    access = app.extensions.get("apm_demo_access")
    if access and (request.path == "/api" or request.path.startswith("/api/")):
        return access.check()
    return None


@app.get("/api/v1/access")
def reviewer_access():
    return {"ok": True, "expiresIn": g.get("apm_session_seconds")}


@app.post("/api/v1/access")
def start_reviewer_session():
    return issue_reviewer_cookie()


@app.post("/api/v1/access/activity")
def renew_reviewer_session():
    return issue_reviewer_cookie()


def issue_reviewer_cookie():
    access = app.extensions.get("apm_demo_access")
    if access is None:
        return {"ok": True, "expiresIn": None}
    response = jsonify(ok=True, expiresIn=SESSION_SECONDS)
    response.set_cookie(
        SESSION_COOKIE, access.issue_session(), max_age=SESSION_SECONDS, path=SESSION_PATH,
        httponly=True, secure=request.is_secure or os.getenv("VERCEL") == "1", samesite="Lax",
    )
    return response


@app.delete("/api/v1/access")
def end_reviewer_session():
    response = jsonify(ok=True)
    response.delete_cookie(
        SESSION_COOKIE, path=SESSION_PATH, httponly=True,
        secure=request.is_secure or os.getenv("VERCEL") == "1", samesite="Lax",
    )
    return response


class ModelUnavailable(Exception):
    pass


@app.after_request
def response_headers(response):
    response.headers["Cache-Control"] = "no-store"
    origin = request.headers.get("Origin")
    allowed = {s.strip() for s in os.getenv("CORS_ORIGINS", "").split(",") if s.strip()}
    if origin and origin in allowed:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Chat-Turn, X-APM-Demo-Key, X-APM-Session"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
        response.headers["Access-Control-Expose-Headers"] = "Retry-After"
        response.vary.add("Origin")
    return response


@app.errorhandler(ValidationError)
def invalid_payload(error):
    fields = sorted({".".join(map(str, item["loc"])) for item in error.errors() if item["loc"]})
    suffix = f" Periksa kolom: {', '.join(fields)}." if fields else ""
    return {"detail": "Data permintaan tidak lengkap atau tidak valid." + suffix}, 400


@app.errorhandler(HTTPException)
def http_error(error):
    messages = {400: "JSON permintaan tidak valid.", 404: "Rute tidak ditemukan.",
                405: "Metode HTTP tidak didukung.", 413: "Permintaan terlalu besar.",
                415: "Kirim permintaan dalam format JSON."}
    return {"detail": messages.get(error.code, "Permintaan gagal diproses.")}, error.code


@app.errorhandler(db.Conflict)
def conflict(error):
    return {"detail": str(error)}, 409


@app.errorhandler(db.Missing)
def not_found(error):
    return {"detail": str(error)}, 404


@app.errorhandler(psycopg2.errors.UniqueViolation)
def duplicate(_error):
    return {"detail": "Nama siklus sudah digunakan atau masih ada siklus aktif."}, 409


@app.errorhandler(psycopg2.Error)
def database_error(error):
    LOGGER.error("Operasi PostgreSQL gagal (%s, SQLSTATE %s).",
                 type(error).__name__, error.pgcode or "-")
    return {"detail": "Database pencatatan belum tersedia. Coba lagi setelah layanan pulih."}, 503


@app.errorhandler(ModelUnavailable)
def unavailable_model(_error):
    return {"detail": "Model prediksi tidak tersedia. Catatan yang sudah disimpan tetap tersedia."}, 503


@app.errorhandler(Exception)
def unexpected_error(_error):
    LOGGER.error("Permintaan API gagal.", exc_info=True)
    return {"detail": "Layanan gagal memproses permintaan."}, 500


def predict(inputs):
    try:
        return model_siklus.predict_cycle(**inputs)
    except Exception as error:
        LOGGER.exception("Model gagal memproses prediksi.")
        raise ModelUnavailable from error


@app.get("/api/health")
@app.get("/api/v1/health")
def health():
    model_files = model_siklus.model_ready()
    try:
        with db.transaction() as cursor:
            cursor.execute("SELECT 1 FROM cycles LIMIT 1")
        available = True
    except psycopg2.Error:
        available = False
    ready = model_files and available
    degraded = bool(app.extensions.get("apm_demo_access")) and not ready
    return {"status": "unavailable" if degraded else "ok",
            "model": "files_present" if model_files else "missing",
            "database": "ready" if available else "unavailable"}, 503 if degraded else 200


@app.get("/api/analytics")
@app.get("/api/v1/analytics")
def analytics():
    try:
        return load_analytics(full_history=request.args.get("period") == "all")
    except (OSError, KeyError, ValueError):
        LOGGER.exception("Gagal membaca dataset tim Data Science.")
        return {"detail": "Data analisis pada folder dashboard tidak dapat dibaca."}, 503


@app.post("/api/predict")
def legacy_prediction():
    return predict(Prediction.model_validate(request.get_json()).model_dump())


@app.get("/api/v1/dashboard")
def dashboard():
    with db.transaction() as cursor:
        return db.dashboard(cursor)


@app.get("/api/v1/data")
def operational_data():
    with db.transaction() as cursor:
        dashboard_data = db.dashboard(cursor, include_prediction_details=True)
        active_cycle = dashboard_data["cycle"]
        stock = db.used_stock(cursor, active_cycle["id"]) if active_cycle else None
        return grouped_data(dashboard_data, db.prices(cursor), stock)


@app.get("/api/v1/prices")
def prices():
    with db.transaction() as cursor:
        return {"prices": db.prices(cursor)}


@app.post("/api/v1/history/export/<any(xlsx,csv):file_format>")
def export_history(file_format):
    selection = HistoryExport.model_validate(request.get_json())
    with db.transaction() as cursor:
        snapshot = db.dashboard(cursor, note_separator="\n") if file_format == "xlsx" else db.dashboard(cursor)
        sales_by_id = {sale["id"]: sale for sale in snapshot["sales"]}
    sale_ids = dict.fromkeys(selection.sale_ids)
    if sale_ids.keys() - sales_by_id.keys():
        raise db.Conflict("Riwayat berubah. Muat ulang halaman sebelum mengekspor.")
    rows = export_rows(sales_by_id[sale_id] for sale_id in sale_ids)
    report, mimetype = (excel_report, XLSX_MIMETYPE) if file_format == "xlsx" else (csv_report, "text/csv")
    return send_file(report(rows), mimetype=mimetype, as_attachment=True,
                     download_name=f"riwayat-penjualan-apm.{file_format}")


@app.post("/api/v1/cycles")
def create_cycle():
    data = Cycle.model_validate(request.get_json())
    with db.transaction(write=True) as cursor:
        result = db.save_cycle(cursor, data)
    return result, 201


@app.patch("/api/v1/cycles/<int:cycle_id>")
def update_cycle(cycle_id):
    data = Cycle.model_validate(request.get_json())
    with db.transaction(write=True) as cursor:
        return db.save_cycle(cursor, data, cycle_id)


@app.patch("/api/v1/cycles/<int:cycle_id>/name")
def rename_cycle(cycle_id):
    data = CycleName.model_validate(request.get_json())
    with db.transaction(write=True) as cursor:
        db.rename_cycle(cursor, cycle_id, data.name)
        return db.dashboard(cursor)


@app.delete("/api/v1/cycles/<int:cycle_id>")
def archive_cycle(cycle_id):
    with db.transaction(write=True) as cursor:
        db.archive_cycle(cursor, cycle_id)
        return db.dashboard(cursor)


@app.post("/api/v1/cycles/<int:cycle_id>/orders")
def create_order(cycle_id):
    data = Order.model_validate(request.get_json())
    with db.transaction(write=True) as cursor:
        created = db.add_order(cursor, cycle_id, data)
        return db.dashboard(cursor), 201 if created else 200


@app.post("/api/v1/cycles/<int:cycle_id>/losses")
def create_loss(cycle_id):
    data = Loss.model_validate(request.get_json())
    with db.transaction(write=True) as cursor:
        created = db.add_loss(cursor, cycle_id, data)
        return db.dashboard(cursor), 201 if created else 200


@app.patch("/api/v1/cycles/<int:cycle_id>/losses")
def update_loss_totals(cycle_id):
    data = LossTotals.model_validate(request.get_json())
    with db.transaction(write=True) as cursor:
        db.set_loss_totals(cursor, cycle_id, data)
        return db.dashboard(cursor)


@app.patch("/api/v1/cycles/<int:cycle_id>/days/date")
def update_operational_date(cycle_id):
    data = OperationalDate.model_validate(request.get_json())
    with db.transaction(write=True) as cursor:
        db.set_operational_date(cursor, cycle_id, data.day, data.operationalDate,
                                confirmed=data.confirmed)
        return db.dashboard(cursor)


@app.post("/api/v1/cycles/<int:cycle_id>/days/complete")
def complete_day(cycle_id):
    data = DailyAction.model_validate(request.get_json())
    with db.transaction(write=True) as cursor:
        db.complete_day(cursor, cycle_id, data.day)
        return db.dashboard(cursor)


@app.post("/api/v1/cycles/<int:cycle_id>/complete")
def complete_cycle(cycle_id):
    with db.transaction(write=True) as cursor:
        db.finish_cycle(cursor, cycle_id)
        return db.dashboard(cursor)


@app.post("/api/v1/cycles/<int:cycle_id>/rollover")
def rollover_cycle(cycle_id):
    with db.transaction(write=True) as cursor:
        db.finish_cycle(cursor, cycle_id)
        return {**db.dashboard(cursor), "rolloverCycleId": None}


@app.post("/api/v1/cycles/<int:cycle_id>/predictions")
def create_prediction(cycle_id):
    data = DailyAction.model_validate(request.get_json())
    with db.transaction() as cursor:
        inputs = db.prediction_inputs(cursor, cycle_id, data.day)
    result = predict(inputs)
    with db.transaction(write=True) as cursor:
        if inputs != db.prediction_inputs(cursor, cycle_id, data.day):
            raise db.Conflict("Data penjualan berubah. Ulangi prediksi.")
        db.store_prediction(cursor, cycle_id, data.day, inputs, result, f"model_hari{data.day}.joblib")
        return db.dashboard(cursor)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    serve(app, host=os.getenv("API_HOST", "127.0.0.1"), port=int(os.getenv("API_PORT", "8000")))


if __name__ == "__main__":
    main()
