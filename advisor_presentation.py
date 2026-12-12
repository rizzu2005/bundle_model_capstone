"""Read-only presentation data from the existing operational contract."""

import re


def sum_field(rows, key):
    values = [row.get(key) for row in rows]
    return round(sum(values), 3) if values and all(value is not None for value in values) else None


def sales_view(orders, sales):
    weight = sum_field(sales, "sold_kg") if sales else sum_field(orders, "total_kg")
    revenue = sum_field(sales, "revenue_rp") if sales else sum_field(orders, "total_rp")
    return {"orders": len(orders) if orders else (None if sales else 0),
            "birds": sum_field(orders, "quantity_birds"), "kg": weight, "revenue": revenue}


def cycle_view(contract, cycle):
    if cycle is None:
        return None
    cycle_id = cycle["id"]
    business, actual = contract["business"], contract["actual"]
    active = cycle_id == business["active_cycle_id"]
    day = business["current_day"] if active else None
    orders = [row for row in actual["orders"] if row["cycle_id"] == cycle_id]
    sales = [row for row in actual["sales"] if row["cycle_id"] == cycle_id]
    losses = [row for row in actual["stock_losses"] if row["cycle_id"] == cycle_id]
    today_orders = [row for row in orders if row["day"] == day and row["date"] == actual["as_of_date"]]
    today_sales = [row for row in sales if row["day"] == day and row["date"] == actual["as_of_date"]]
    total = sales_view(orders, sales)
    shrinkage = sum_field([row for row in losses if row["kind"] == "shrinkage"], "weight_kg")
    mortality = sum_field([row for row in losses if row["kind"] == "mortality"], "weight_kg")
    initial_kg, initial_birds = cycle.get("initial_stock_kg"), cycle.get("initial_stock_birds")
    stock = actual["current_stock"] if active else None
    if not stock and not active and initial_kg is not None and initial_birds is not None:
        dead = sum_field([row for row in losses if row["kind"] == "mortality"], "dead_birds")
        stock = {
            "book_kg": round(initial_kg - (total["kg"] or 0) - (shrinkage or 0) - (mortality or 0), 3),
            "book_birds": None if sales and not orders else initial_birds - (total["birds"] or 0) - (dead or 0),
        }
    predictions = [row for row in contract["predictions"] if row["cycle_id"] == cycle_id
                   and row.get("status") in {"Untung", "Rugi", "Impas"}
                   and (row.get("estimated_profit_pct") is not None or row.get("estimated_profit_rp") is not None)]
    prediction = max(predictions, key=lambda row: (row.get("input_through_day") or 0, row.get("created_at") or ""), default=None)
    return {
        "id": cycle_id, "name": cycle["name"], "day": day, "status": cycle["status"],
        "initial_kg": initial_kg, "initial_birds": initial_birds, "capital": cycle.get("purchase_capital_rp"),
        "today": sales_view(today_orders, [] if today_orders else today_sales) if active else None, "total": total,
        "stock_kg": stock.get("book_kg") if stock else None, "stock_birds": stock.get("book_birds") if stock else None,
        "shrinkage": shrinkage, "mortality": mortality,
        "prediction": {key: prediction.get(key) for key in (
            "status", "estimated_profit_pct", "estimated_profit_rp", "input_through_day", "model_name"
        )} if prediction else None,
    }


SOURCE_PATH = r"(?:[A-Za-z]:[/\\]|[/\\])?(?:[\w.-]+[/\\])*"
INTERNAL_TERMS = (
    (r"\btim\s+(?:DS|AE)(?:\s+dan\s+(?:tim\s+)?(?:DS|AE))?\b", "sumber pencatatan"),
    (r"`?(?:(?:GET|POST|PATCH|DELETE|PUT)\s+)?(?:https?://[^/\s`]+)?/api/v\d+(?:/[\w.{}-]+)*(?:\?[^\s)`]+)?`?", "pencatatan usaha"),
    (rf"`?{SOURCE_PATH}pembelian_bersih\.csv\b`?", "riwayat pembelian"),
    (rf"`?{SOURCE_PATH}dataset_harian_bersih\.csv\b`?", "riwayat pencatatan usaha"),
    (rf"`?{SOURCE_PATH}(?:dataset_dummy_[\w.-]+\.(?:csv|xlsx)|dummy_harian)\b`?", "data simulasi"),
    (rf"`?{SOURCE_PATH}[\w.-]+\.(?:joblib|pkl|onnx)\b`?", "hasil prediksi"),
    (rf"`?{SOURCE_PATH}[\w.-]+\.(?:csv|parquet|json|sql|py|jsx?|tsx?)\b`?", "data yang tersedia"),
    (rf"`?{SOURCE_PATH}(?:dashboard[/\\]dash(?:[/\\][\w.-]+)*|(?:src|migrations)[/\\][\w./\\-]+)`?", "pencatatan usaha"),
    (r"\b(?:stock_ledger|actual\.current_stock)\b", "catatan stok"),
    (r"\b(?:stock_losses_effective|actual\.stock_losses)\b", "catatan susut dan kematian"),
    (r"\b(?:business\.cycles|cycle_days|active_cycle_id|cycle_id|current_day)\b", "data siklus"),
    (r"\b(?:PostgreSQL\s+)?(?:orders|actual\.orders)\b", "catatan pesanan"),
    (r"\b(?:price_lists|business\.price_list)\b", "daftar harga"),
    (r"\b(?:no_active_cycle|no_matching_cycles)\b", "belum ada siklus yang sesuai"),
    (r"\bno_records\b", "belum ada catatan"),
    (r"\b(?:data_contract|backend|PostgreSQL|SQL|database|basis data)\b", "sistem pencatatan"),
    (r"\bactual\.sales\b", "catatan penjualan"),
    (r"\b(?:predictions|estimated_profit_pct|estimated_profit_rp|input_through_day|model_name|model_artifact|prediction_model)\b", "hasil prediksi"),
    (r"\b(?:chat_sessions|chat_turns)\b", "riwayat percakapan"),
    (r"\b(?:legacy_import|project_datasets|DATA_TERPILIH_JSON)\b", "pencatatan usaha"),
    (r"\bpembelian_bersih\b", "riwayat pembelian"),
    (r"\bdataset_harian_bersih\b", "riwayat pencatatan usaha"),
    (r"\b(?:dataset_dummy_[\w]+|dataset dummy harian)\b", "data simulasi"),
    (r"`[A-Za-z][\w.]*(?:_[\w.]+|[a-z][A-Z][\w.]*)[\w.]*`", "informasi pencatatan"),
    (r"\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b", "informasi pencatatan"),
)

DISPLAY_TERMS = (
    (r"\bsaldo buku\b", "sisa stok tercatat"),
    (r"\bstatus prediksi ML\b", "status prediksi"),
    (r"\bhari input prediksi\b", "hari prediksi"),
    (r"\bestimasi profit ML\b", "estimasi keuntungan"),
    (r"\bprediksi (?:machine learning|ML)\b", "prediksi"),
    (r"\bmortalitas\b", "ayam mati"),
    (r"\bdata historis\b", "riwayat pencatatan"),
    (r"\bprofit\b", "keuntungan"),
    (r"\brevenue\b", "pendapatan"),
    (r"\bforecasting\b", "perkiraan"),
    (r"\bloss\b", "kerugian"),
    (r"\bstock\b", "stok"),
)

MODEL_METHOD_REQUEST = re.compile(
    r"\b(?:algoritma|metode prediksi|cara kerja model|model\s+(?:apa|mana|yang digunakan|yang dipakai))\b",
    re.IGNORECASE,
)
MODEL_NAME = (
    r"(?:linear[ _-]*regression|regresi\s+lini?[ea]r|random[ _-]*forest(?:[ _-]*regressor)?"
    r"|gradient[ _-]*boosting(?:[ _-]*regressor)?|xgboost|xgbregressor|lightgbm|catboost"
    r"|time[ _-]*series|sarima|arima|prophet|lstm|machine[ _-]*learning(?:\s*\(ML\))?|ML)"
)
MODEL_TERMS = (
    (r"\bperkiraan\s*\(estimasi\)(?=\s*:)", "prediksi"),
    (rf"\bberdasarkan\s+(?:pemodelan|model(?:\s+prediksi)?)(?:\s+{MODEL_NAME}(?:\s*\(terpisah\))?)?\b", "berdasarkan data pencatatan"),
    (rf"\b{MODEL_NAME}(?:\s*\(terpisah\))?(?!\w)", "perkiraan"),
    (r"\b[\w.-]+\.joblib\b", "hasil prediksi"),
    (r"\bmodel prediksi\b", "perkiraan"),
    (r"\bpemodelan\b", "perkiraan"),
    (r"\b(?:nama\s+)?algoritma\b", "cara membuat perkiraan"),
)
MODEL_METADATA_FIELDS = {"model_name", "prediction_model", "model_artifact", "model_version"}


def public_prediction_context(value):
    if isinstance(value, dict):
        return {key: public_prediction_context(item) for key, item in value.items()
                if key not in MODEL_METADATA_FIELDS}
    if isinstance(value, list):
        return [public_prediction_context(item) for item in value]
    return value
ROUTINE_PREDICTION_NOTE = (
    r"(?:hasil\s+)?prediksi\s+(?:bukan(?:\s+merupakan)?\s+fakta(?:\s+atau\s+jaminan\s+laba\s+aktual)?"
    r"|tidak\s+menjamin\s+(?:keuntungan|laba)\s+aktual|merupakan\s+perkiraan,\s+bukan\s+jaminan\s+laba\s+aktual)"
)
PREDICTION_LIMIT_REQUEST = re.compile(
    r"\b(?:jaminan|menjamin|kepastian|pasti|akurasi|akurat|andalan|keterbatasan|batasan|keandalan|seberapa yakin)\b",
    re.IGNORECASE,
)


def friendly_reply(reply, *, explain_limits=False):
    reply = re.sub(
        rf"\(\s*{MODEL_NAME}(?:\s*\(terpisah\))?\s+(hari\s+(?:ke[- ]?)?\d+)\s*\)",
        lambda match: match[1].capitalize(), reply, flags=re.IGNORECASE,
    )
    for pattern, replacement in INTERNAL_TERMS:
        reply = re.sub(pattern, replacement, reply, flags=re.IGNORECASE)
    for pattern, replacement in (*DISPLAY_TERMS, *MODEL_TERMS):
        reply = re.sub(pattern, lambda match: (
            replacement[0].upper() + replacement[1:] if match[0][0].isupper() else replacement
        ), reply, flags=re.IGNORECASE)
    reply = re.sub(r"(\bkerugian\s+sebesar\s+)[−-](?=\d+[.,]?\d*\s*%)", r"\1", reply, flags=re.IGNORECASE)
    reply = re.sub(
        r"(\bkerugian\s+sebesar\s+[\d.,]+\s*%)\s+dengan\s+status\s+prediksi\s+rugi\b", r"\1", reply, flags=re.IGNORECASE,
    )
    if not explain_limits:
        reply = re.sub(rf"[ \t]*\(\s*{ROUTINE_PREDICTION_NOTE}[.!]?\s*\)", "", reply, flags=re.IGNORECASE)
        reply = re.sub(
            rf"(?:^|(?<=[.!?\n]))[ \t]*(?:[-*][ \t]+)?{ROUTINE_PREDICTION_NOTE}(?:[.!?]|(?=\n|$))",
            "", reply, flags=re.IGNORECASE,
        )
    return reply.strip() or "Belum ada penjelasan tambahan untuk perkiraan ini."
