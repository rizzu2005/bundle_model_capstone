"""Read-only, bounded summaries of the project datasets for chatbot context."""

import csv
import re
from collections import defaultdict
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent / "dashboard" / "dash" / "data"
DATASET_FILES = {
    "historical_daily": "dataset_harian_bersih.csv",
    "purchases": "pembelian_bersih.csv",
    "dummy_cycle": "dataset_dummy_siklus3hari.csv",
    "dummy_daily": "dataset_dummy_harian.csv",
}
_REQUIRED_COLUMNS = {
    "historical_daily": ("tanggal", "kg_terjual", "pendapatan", "kg_beli", "modal_beli"),
    "purchases": ("tanggal", "jenis_supplier", "kg", "nominal", "flag_harga_tidak_wajar"),
    "dummy_cycle": ("id_siklus", "status", "profit_rp", "profit_pct", "is_dummy"),
    "dummy_daily": ("tanggal", "penjualan_riil_kg", "susut_kg", "mati_kg", "is_dummy"),
}

_DAILY_TERMS = (
    "penjualan", "terjual", "omzet", "omset", "pendapatan",
    "stok akhir", "harga jual", "historis", "harian", "per hari",
)
_PURCHASE_TERMS = (
    "pembelian", "pembelian_bersih", "supplier", "pemasok", "harga beli",
    "modal beli",
)
_DUMMY_CYCLE_TERMS = (
    "dummy_siklus", "dummy siklus", "simulasi siklus", "data latih profit",
    "training profit", "model profit", "profit dummy",
)
_DUMMY_DAILY_TERMS = (
    "dummy_harian", "dummy harian", "simulasi harian", "data latih susut",
    "training susut",
)
_DATASET_TERMS = ("dataset", "data set", ".csv", "csv", "data latih", "data training")
_LOSS_TERMS = ("susut", "mati", "kematian", "mortalitas")
_OPERATIONAL_DATA_TERMS = (
    "transaksi", "database", "data operasional", "data aktual", "catatan aktual",
    "stok aktif", "siklus aktif", "penjualan saya", "pesanan saya", "prediksi saya",
    "riwayat saya",
)


class DatasetReadError(RuntimeError):
    """Raised when a requested project dataset cannot be read safely."""


def _read_rows(dataset_name):
    path = DATA_DIR / DATASET_FILES[dataset_name]
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not reader.fieldnames:
                raise DatasetReadError(f"Dataset {path.name} tidak memiliki header.")
            rows = list(reader)
    except (OSError, UnicodeError, csv.Error) as error:
        raise DatasetReadError(f"Dataset {path.name} tidak dapat dibaca.") from error
    missing = set(_REQUIRED_COLUMNS[dataset_name]) - set(reader.fieldnames)
    if missing:
        raise DatasetReadError(
            f"Dataset {path.name} tidak memiliki kolom wajib: {', '.join(sorted(missing))}."
        )
    return rows


def _number(row, key):
    value = row.get(key)
    if value in (None, ""):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def _sum(rows, key):
    values = [_number(row, key) for row in rows]
    values = [value for value in values if value is not None]
    return round(sum(values), 2) if values else None


def _date_range(rows):
    dates = sorted(row["tanggal"] for row in rows if row.get("tanggal"))
    return {"start": dates[0], "end": dates[-1]} if dates else None


def _safe_detail(row, fields):
    result = {}
    for field in fields:
        value = row.get(field)
        if value in (None, ""):
            result[field] = None
            continue
        number = _number(row, field)
        if number is not None:
            result[field] = number
        elif field == "status" and value in {"Untung", "Impas", "Rugi"}:
            result[field] = value
        elif field == "id_siklus" and re.fullmatch(r"SIM\d{5}", value):
            result[field] = value
        elif field == "tanggal" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            result[field] = value
    return result


def _historical_daily_summary(rows, question):
    result = {
        "jenis_data": "historis operasional; bukan simulasi model",
        "jumlah_baris": len(rows),
        "rentang_tanggal": _date_range(rows),
        "total_penjualan_kg": _sum(rows, "kg_terjual"),
        "total_pendapatan_rp": _sum(rows, "pendapatan"),
        "total_pembelian_kg": _sum(rows, "kg_beli"),
        "total_modal_pembelian_rp": _sum(rows, "modal_beli"),
        "total_penyesuaian_susut_kg": _sum(rows, "susut_kg"),
        "total_penyesuaian_mati_kg": _sum(rows, "mati_kg"),
        "hari_dengan_stok_negatif": sum(
            int(_number(row, "flag_stok_negatif") or 0) > 0 for row in rows
        ),
    }
    sold = _sum(rows, "kg_terjual")
    bought = _sum(rows, "kg_beli")
    revenue = _sum(rows, "pendapatan")
    capital = _sum(rows, "modal_beli")
    result["rata_rata_tertimbang_harga_jual_rp_per_kg"] = (
        round(revenue / sold, 2) if sold else None
    )
    result["rata_rata_tertimbang_harga_beli_rp_per_kg"] = (
        round(capital / bought, 2) if bought else None
    )
    detail = _requested_row(rows, question, ("tanggal",))
    if detail is not None:
        result["baris_diminta"] = [
            _safe_detail(row, (
                "tanggal", "kg_terjual", "pendapatan", "kg_beli", "modal_beli",
                "stok_akhir_kg", "susut_kg", "mati_kg",
            ))
            for row in detail[:3]
        ]
    return result


def _purchase_summary(rows, question):
    suppliers = defaultdict(list)
    for row in rows:
        supplier = row.get("jenis_supplier")
        if supplier and re.fullmatch(r"[A-Za-z _-]{1,30}", supplier):
            suppliers[supplier].append(row)
    by_supplier = {}
    for supplier, group in sorted(suppliers.items()):
        kg = _sum(group, "kg")
        value = _sum(group, "nominal")
        by_supplier[supplier] = {
            "jumlah_transaksi": len(group),
            "total_kg": kg,
            "total_nominal_rp": value,
            "harga_rata_rata_tertimbang_rp_per_kg": round(value / kg, 2) if kg else None,
        }
    result = {
        "jenis_data": "riwayat pembelian operasional",
        "jumlah_baris": len(rows),
        "rentang_tanggal": _date_range(rows),
        "total_kg": _sum(rows, "kg"),
        "total_nominal_rp": _sum(rows, "nominal"),
        "transaksi_harga_tidak_wajar": sum(
            int(_number(row, "flag_harga_tidak_wajar") or 0) > 0 for row in rows
        ),
        "per_supplier": by_supplier,
    }
    detail = _requested_row(rows, question, ("tanggal",))
    if detail is not None:
        result["baris_diminta"] = [
            _safe_detail(row, (
                "tanggal", "jenis_supplier", "kg", "harga_per_kg", "nominal",
                "flag_harga_tidak_wajar",
            ))
            for row in detail[:3]
        ]
    return result


def _dummy_cycle_summary(rows, question):
    dummy_rows = [row for row in rows if _number(row, "is_dummy") == 1]
    statuses = defaultdict(int)
    for row in dummy_rows:
        if row.get("status") in {"Untung", "Impas", "Rugi"}:
            statuses[row["status"]] += 1
    result = {
        "jenis_data": "simulasi siklus untuk pelatihan/pemilihan model profit; bukan transaksi aktual",
        "jumlah_siklus_simulasi": len(dummy_rows),
        "status_siklus": dict(sorted(statuses.items())),
        "rata_rata_profit_pct": (
            round(_sum(dummy_rows, "profit_pct") / len(dummy_rows), 2) if dummy_rows else None
        ),
        "rata_rata_profit_rp": (
            round(_sum(dummy_rows, "profit_rp") / len(dummy_rows), 2) if dummy_rows else None
        ),
        "rata_rata_penjualan_hari1_kg": (
            round(_sum(dummy_rows, "penjualan_hari1_kg") / len(dummy_rows), 2) if dummy_rows else None
        ),
        "rata_rata_susut_kg": (
            round(_sum(dummy_rows, "susut_kg") / len(dummy_rows), 2) if dummy_rows else None
        ),
        "rata_rata_mati_kg": (
            round(_sum(dummy_rows, "mati_kg") / len(dummy_rows), 2) if dummy_rows else None
        ),
    }
    row_id = re.search(r"\bSIM\d{5}\b", question, re.IGNORECASE)
    if row_id:
        requested = [row for row in dummy_rows if row.get("id_siklus", "").upper() == row_id.group().upper()]
        result["baris_diminta"] = [
            _safe_detail(row, (
                "id_siklus", "total_ayam_awal_kg", "harga_beli_per_kg",
                "harga_jual_per_kg", "penjualan_hari1_kg", "penjualan_hari2_kg",
                "penjualan_hari3_kg", "susut_kg", "mati_kg", "profit_rp",
                "profit_pct", "status",
            ))
            for row in requested[:1]
        ]
    return result


def _dummy_daily_summary(rows, question):
    dummy_rows = [row for row in rows if _number(row, "is_dummy") == 1]
    result = {
        "jenis_data": "simulasi harian; label susut/mati bukan catatan aktual UMKM",
        "jumlah_hari_simulasi": len(dummy_rows),
        "rentang_tanggal": _date_range(dummy_rows),
        "total_penjualan_riil_kg": _sum(dummy_rows, "penjualan_riil_kg"),
        "rata_rata_penjualan_per_hari_kg": (
            round(_sum(dummy_rows, "penjualan_riil_kg") / len(dummy_rows), 2) if dummy_rows else None
        ),
        "total_susut_kg": _sum(dummy_rows, "susut_kg"),
        "hari_dengan_susut": sum((_number(row, "susut_kg") or 0) > 0 for row in dummy_rows),
        "total_mati_kg": _sum(dummy_rows, "mati_kg"),
        "hari_dengan_mati": sum((_number(row, "mati_kg") or 0) > 0 for row in dummy_rows),
    }
    detail = _requested_row(dummy_rows, question, ("tanggal",))
    if detail is not None:
        result["baris_diminta"] = [
            _safe_detail(row, (
                "tanggal", "penjualan_riil_kg", "awal_umur2_kg", "awal_umur3_kg",
                "susut_kg", "mati_kg", "stok_awal_kg", "stok_akhir_kg",
                "laba_harian_rp", "margin_harian_pct",
            ))
            for row in detail[:3]
        ]
    return result


def _requested_row(rows, question, fields):
    for field in fields:
        match = re.search(r"\b20\d{2}-\d{2}-\d{2}\b", question)
        if match:
            return [row for row in rows if row.get(field) == match.group()]
    return None


def _select_datasets(question):
    text = question.casefold()
    all_datasets = set(DATASET_FILES)
    selected = set()
    explicit_dataset = any(term in text for term in _DATASET_TERMS)

    if any(term in text for term in _DUMMY_CYCLE_TERMS):
        selected.add("dummy_cycle")
    if any(term in text for term in _DUMMY_DAILY_TERMS):
        selected.add("dummy_daily")
    if "dummy" in text and not selected:
        selected.update(("dummy_cycle", "dummy_daily"))
    if "dummy" in text and any(term in text for term in ("susut", "mati", "kematian")):
        selected.add("dummy_daily")
    if "dummy" in text and any(term in text for term in ("profit", "untung", "siklus", "model")):
        selected.add("dummy_cycle")

    if "dataset_harian_bersih" in text or "dataset harian" in text:
        selected.add("historical_daily")
    if "pembelian_bersih" in text or any(term in text for term in _PURCHASE_TERMS):
        selected.add("purchases")
    if "dummy" not in text and any(term in text for term in _DAILY_TERMS):
        selected.add("historical_daily")
    if any(term in text for term in _LOSS_TERMS) and ("dummy" in text or explicit_dataset):
        selected.add("dummy_daily")
    if any(term in text for term in ("profit", "laba", "untung", "rugi", "prediksi", "model")):
        if "dummy" in text or explicit_dataset:
            selected.add("dummy_cycle")
    if explicit_dataset and not selected:
        selected.update(all_datasets)
    return [name for name in DATASET_FILES if name in selected]


def is_dataset_only_question(question):
    """Avoid requiring PostgreSQL when a user explicitly asks about project files."""
    text = question.casefold()
    mentions_dataset = (
        any(term in text for term in _DATASET_TERMS)
        or "dummy_siklus" in text
        or "dummy_harian" in text
    )
    return mentions_dataset and not any(term in text for term in _OPERATIONAL_DATA_TERMS)


def build_dataset_context(question):
    """Return bounded, numeric summaries from only the datasets relevant to a question."""
    summaries = {}
    sources = []
    summary_builders = {
        "historical_daily": _historical_daily_summary,
        "purchases": _purchase_summary,
        "dummy_cycle": _dummy_cycle_summary,
        "dummy_daily": _dummy_daily_summary,
    }
    for name in _select_datasets(question):
        rows = _read_rows(name)
        source = DATASET_FILES[name]
        summaries[source] = summary_builders[name](rows, question)
        sources.append({
            "category": f"project_dataset.{name}",
            "source": f"dashboard/dash/data/{source}",
            "availability": "available" if rows else "no_records",
        })
    return summaries, sources


def historical_monthly_trend(limit=6):
    """Use the operational historical dataset as a separate series."""
    groups = defaultdict(list)
    for row in _read_rows("historical_daily"):
        day = row.get("tanggal") or ""
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            groups[day[:7]].append(row)
    series = []
    for month, rows in sorted(groups.items())[-limit:]:
        kg, revenue = _sum(rows, "kg_terjual"), _sum(rows, "pendapatan")
        bought, capital = _sum(rows, "kg_beli"), _sum(rows, "modal_beli")
        series.append({
            "label": month, "kg": kg, "revenue": revenue,
            "sell_price": round(revenue / kg, 2) if kg else None,
            "buy_price": round(capital / bought, 2) if bought else None,
        })
    return series
