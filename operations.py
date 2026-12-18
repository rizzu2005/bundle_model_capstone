"""PostgreSQL transactions for the APM operational workspace."""

import os
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg2
from dotenv import load_dotenv
from psycopg2.extensions import parse_dsn
from psycopg2.extras import Json, RealDictCursor



class Conflict(Exception):
    pass


class Missing(Exception):
    pass


def today():
    return datetime.now(ZoneInfo("Asia/Jakarta")).date()


def load_database_environment():
    load_dotenv(Path(__file__).with_name(".env"), override=False)


@contextmanager
def transaction(write=False, *, migration=False):
    url = os.getenv("DATABASE_MIGRATION_URL") if migration else None
    url = url or os.getenv("DATABASE_URL")
    if not url:
        raise psycopg2.OperationalError("DATABASE_URL is missing")

    params = parse_dsn(url)
    neon = any(host.strip().rstrip(".").lower().endswith(".neon.tech")
               for host in params.get("host", "").split(","))
    defaults = {}
    if "connect_timeout" not in params:
        defaults["connect_timeout"] = 12 if neon else 4
    if neon:
        sslmode = params.get("sslmode")
        if sslmode is not None and sslmode not in {"require", "verify-ca", "verify-full"}:
            raise psycopg2.OperationalError("Neon requires SSL.")
        if sslmode is None:
            defaults["sslmode"] = "require"

    connection = psycopg2.connect(url, **defaults)
    try:
        connection.set_session(isolation_level="READ COMMITTED" if write else "REPEATABLE READ")
        with connection, connection.cursor(cursor_factory=RealDictCursor) as cursor:
            # Serialize mutations across workers so stock and day checks see committed data.
            if write:
                cursor.execute("SELECT pg_advisory_xact_lock(264085)")
            yield cursor
    finally:
        connection.close()


def migrate():
    load_database_environment()
    with transaction(write=True, migration=True) as cursor:
        for path in sorted(Path(__file__).with_name("migrations").glob("*.sql")):
            cursor.execute(path.read_text(encoding="utf-8"))


def cycle_view(row):
    return {
        "id": row["id"], "name": row["name"], "startedAt": row["started_at"].isoformat(),
        "totalKg": float(row["stock_kg"]), "totalBirds": row["birds"],
        "totalCapital": float(row["capital"]), "buyPrice": float(row["capital"] / row["stock_kg"]),
        "sellPrice": 43000, "startDay": row["started_at"].weekday(),
        "status": "completed" if row["finished_at"] else "active",
    }


def active_cycle(cursor, cycle_id):
    cursor.execute("SELECT * FROM cycles WHERE id = %s", (cycle_id,))
    row = cursor.fetchone()
    if row is None:
        raise Missing("Siklus tidak ditemukan.")
    if row["finished_at"]:
        raise Conflict("Siklus sudah selesai.")
    return row


def rename_cycle(cursor, cycle_id, name):
    cursor.execute("""
        UPDATE cycles SET name=%s WHERE id=%s AND archived_at IS NULL RETURNING id
    """, (name, cycle_id))
    if not cursor.fetchone():
        raise Missing("Siklus tidak ditemukan.")


def archive_cycle(cursor, cycle_id):
    cursor.execute("SELECT finished_at,archived_at FROM cycles WHERE id=%s", (cycle_id,))
    cycle = cursor.fetchone()
    if cycle is None:
        raise Missing("Siklus tidak ditemukan.")
    if cycle["finished_at"] is None:
        raise Conflict("Selesaikan siklus sebelum menghapusnya dari riwayat.")
    if cycle["archived_at"] is None:
        cursor.execute("UPDATE cycles SET archived_at=now() WHERE id=%s", (cycle_id,))


def open_day(cursor, cycle_id, day, *, require_date=True):
    cycle = active_cycle(cursor, cycle_id)
    cursor.execute("SELECT completed_at, operational_date FROM cycle_days WHERE cycle_id = %s AND day = %s", (cycle_id, day))
    record = cursor.fetchone()
    if cycle["current_day"] != day or not record or record["completed_at"]:
        raise Conflict("Hari pencatatan sudah ditutup atau belum dibuka.")
    if require_date and record["operational_date"] is None:
        raise Conflict("Tentukan tanggal operasional hari ini terlebih dahulu.")
    return {**cycle, "operational_date": record["operational_date"]}


def set_operational_date(cursor, cycle_id, day, value, *, confirmed=False):
    cycle = open_day(cursor, cycle_id, day, require_date=False)
    if cycle["operational_date"] == value:
        return
    if day > 1:
        cursor.execute(
            "SELECT operational_date FROM cycle_days WHERE cycle_id=%s AND day=%s",
            (cycle_id, day - 1),
        )
        previous = cursor.fetchone()
        if not previous or previous["operational_date"] is None:
            raise Conflict("Tanggal operasional hari sebelumnya perlu ditinjau terlebih dahulu.")
        if value < previous["operational_date"]:
            raise Conflict("Tanggal operasional tidak boleh lebih awal dari hari sebelumnya.")
    cursor.execute("""
        SELECT EXISTS(SELECT 1 FROM orders WHERE cycle_id=%s AND day=%s)
            OR EXISTS(SELECT 1 FROM stock_losses WHERE cycle_id=%s AND day=%s)
            OR EXISTS(SELECT 1 FROM stock_loss_day_totals WHERE cycle_id=%s AND day=%s)
            AS has_records
    """, (cycle_id, day) * 3)
    if cursor.fetchone()["has_records"] and not confirmed:
        raise Conflict("Konfirmasi diperlukan untuk mengubah tanggal pencatatan hari ini.")
    cursor.execute("UPDATE cycle_days SET operational_date=%s WHERE cycle_id=%s AND day=%s",
                   (value, cycle_id, day))
    cursor.execute("UPDATE orders SET recorded_on=%s WHERE cycle_id=%s AND day=%s",
                   (value, cycle_id, day))
    if day == 1:
        cursor.execute("UPDATE cycles SET started_at=%s WHERE id=%s", (value, cycle_id))


def save_cycle(cursor, data, cycle_id=None):
    values = (data.name, data.startedAt, data.totalKg, data.totalBirds, data.totalCapital)
    if cycle_id is None:
        cursor.execute("""
            INSERT INTO cycles (name, started_at, stock_kg, birds, capital)
            VALUES (%s,%s,%s,%s,%s) RETURNING *
        """, values)
        cycle = cursor.fetchone()
        cursor.execute("INSERT INTO cycle_days (cycle_id, day, operational_date) VALUES (%s, 1, %s)",
                       (cycle["id"], data.startedAt))
        return cycle_view(cycle)
    cycle = active_cycle(cursor, cycle_id)
    if data.startedAt != cycle["started_at"]:
        if cycle["current_day"] != 1:
            raise Conflict("Tanggal mulai siklus terkunci setelah Hari 1 selesai.")
        set_operational_date(cursor, cycle_id, 1, data.startedAt)
    kg, birds = used_stock(cursor, cycle_id)
    if kg > data.totalKg or birds > data.totalBirds:
        raise Conflict("Stok awal tidak boleh lebih kecil dari stok yang telah tercatat.")
    cursor.execute("""
        UPDATE cycles SET name=%s, started_at=%s, stock_kg=%s, birds=%s, capital=%s
        WHERE id=%s RETURNING *
    """, (*values, cycle_id))
    return cycle_view(cursor.fetchone())


def used_stock(cursor, cycle_id):
    cursor.execute("""
        SELECT coalesce(sum(kg),0) AS kg, coalesce(sum(birds),0) AS birds
        FROM (
            SELECT quantity * weight_kg AS kg, quantity AS birds FROM orders WHERE cycle_id=%s
            UNION ALL
            SELECT weight_kg, birds FROM stock_losses_effective WHERE cycle_id=%s
        ) AS movements
    """, (cycle_id, cycle_id))
    row = cursor.fetchone()
    return row["kg"], row["birds"]


def check_stock(cursor, cycle, weight, birds):
    used_kg, used_birds = used_stock(cursor, cycle["id"])
    if used_kg + weight > cycle["stock_kg"] or used_birds + birds > cycle["birds"]:
        raise Conflict("Pencatatan melebihi sisa berat atau jumlah ayam.")


def add_order(cursor, cycle_id, data):
    cursor.execute("SELECT * FROM orders WHERE id=%s", (str(data.id),))
    existing = cursor.fetchone()
    if existing:
        if (existing["cycle_id"], existing["day"], existing["quantity"], existing["weight_kg"],
                existing["customer_name"]) != (cycle_id, data.day, data.quantity, data.weight, data.customerName):
            raise Conflict("ID pesanan sudah digunakan.")
        return False
    cycle = open_day(cursor, cycle_id, data.day)
    cursor.execute("SELECT price_rp FROM price_lists WHERE weight_kg=%s", (data.weight,))
    price = cursor.fetchone()
    if not price:
        raise Conflict("Bobot tidak tersedia dalam daftar harga.")
    check_stock(cursor, cycle, data.quantity * data.weight, data.quantity)
    cursor.execute("""
        INSERT INTO orders (id, cycle_id, day, recorded_on, quantity, weight_kg, price_rp, customer_name)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, (str(data.id), cycle_id, data.day, cycle["operational_date"], data.quantity, data.weight, price["price_rp"], data.customerName))
    return True


def add_loss(cursor, cycle_id, data):
    cursor.execute("SELECT * FROM stock_losses WHERE id=%s", (str(data.id),))
    existing = cursor.fetchone()
    if existing:
        if (existing["cycle_id"], existing["day"], existing["kind"], existing["weight_kg"],
                existing["birds"]) != (cycle_id, data.day, data.kind, data.weight, data.birds):
            raise Conflict("ID susut atau kematian sudah digunakan.")
        return False
    cycle = open_day(cursor, cycle_id, data.day)
    check_stock(cursor, cycle, data.weight, data.birds)
    cursor.execute("""
        INSERT INTO stock_losses (id, cycle_id, day, kind, weight_kg, birds)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, (str(data.id), cycle_id, data.day, data.kind, data.weight, data.birds))
    cursor.execute("""
        UPDATE stock_loss_day_totals SET weight_kg=weight_kg + %s, updated_at=now()
        WHERE (cycle_id, day, kind)=(%s,%s,%s)
    """, (data.weight, cycle_id, data.day, data.kind))
    return True


def set_loss_totals(cursor, cycle_id, data):
    cycle = open_day(cursor, cycle_id, data.day)
    cursor.execute("""
        SELECT kind, day, sum(weight_kg) AS kg FROM stock_losses_effective
        WHERE cycle_id=%s GROUP BY kind, day
    """, (cycle_id,))
    prior = {"shrinkage": Decimal(0), "mortality": Decimal(0)}
    current = prior.copy()
    for row in cursor.fetchall():
        totals = current if row["day"] == data.day else prior
        totals[row["kind"]] += row["kg"]

    targets = {"shrinkage": data.shrinkage_kg, "mortality": data.mortality_kg}
    if any(targets[kind] < prior[kind] for kind in targets):
        raise Conflict("Total tidak boleh lebih kecil dari susut atau kematian yang sudah dicatat pada hari sebelumnya.")
    cursor.execute("SELECT coalesce(sum(quantity * weight_kg),0) AS kg FROM orders WHERE cycle_id=%s", (cycle_id,))
    if cursor.fetchone()["kg"] + sum(targets.values()) > cycle["stock_kg"]:
        raise Conflict("Total susut dan kematian melebihi sisa berat stok.")
    for kind, target in targets.items():
        weight = target - prior[kind]
        if weight == current[kind]:
            continue
        cursor.execute("""
            INSERT INTO stock_loss_day_totals (cycle_id, day, kind, weight_kg)
            VALUES (%s,%s,%s,%s)
            ON CONFLICT (cycle_id, day, kind)
            DO UPDATE SET weight_kg=excluded.weight_kg, updated_at=now()
        """, (cycle_id, data.day, kind, weight))


def complete_day(cursor, cycle_id, day):
    open_day(cursor, cycle_id, day)
    cursor.execute("UPDATE cycle_days SET completed_at=now() WHERE cycle_id=%s AND day=%s", (cycle_id, day))
    if day < 3:
        cursor.execute("INSERT INTO cycle_days (cycle_id, day) VALUES (%s,%s)", (cycle_id, day + 1))
        cursor.execute("UPDATE cycles SET current_day=%s WHERE id=%s", (day + 1, cycle_id))


def finish_cycle(cursor, cycle_id):
    active_cycle(cursor, cycle_id)
    cursor.execute("SELECT completed_at, operational_date FROM cycle_days WHERE cycle_id=%s AND day=3", (cycle_id,))
    last_day = cursor.fetchone()
    if not last_day or not last_day["completed_at"] or not last_day["operational_date"]:
        raise Conflict("Selesaikan pencatatan hari ke-3 terlebih dahulu.")
    cursor.execute("UPDATE cycles SET finished_at=now() WHERE id=%s", (cycle_id,))


def prediction_inputs(cursor, cycle_id, day):
    cycle = active_cycle(cursor, cycle_id)
    cursor.execute("""
        SELECT d.day, d.completed_at, d.operational_date, coalesce(sum(o.quantity * o.weight_kg),0) AS kg,
               coalesce(sum(o.quantity * o.price_rp),0) AS revenue
        FROM cycle_days d LEFT JOIN orders o USING (cycle_id, day)
        WHERE d.cycle_id=%s AND d.day <= %s GROUP BY d.day, d.completed_at, d.operational_date ORDER BY d.day
    """, (cycle_id, day))
    rows = cursor.fetchall()
    if len(rows) != day or any(not row["operational_date"] or (not row["kg"] and not row["completed_at"]) for row in rows):
        raise Conflict("Catat penjualan atau selesaikan input pada setiap hari yang diprediksi.")
    kg = sum(row["kg"] for row in rows)
    revenue = sum(row["revenue"] for row in rows)
    return {
        "total_ayam_kg": float(cycle["stock_kg"]),
        "total_ayam_ekor": int(cycle["birds"]),
        "harga_beli_per_kg": float(cycle["capital"] / cycle["stock_kg"]),
        "harga_jual_per_kg": round(revenue / kg) if kg else 43000,
        "penjualan_kg": [float(row["kg"]) for row in rows] + [None] * (3 - day),
        "hari_mulai": cycle["started_at"].weekday(),
    }


def store_prediction(cursor, cycle_id, day, inputs, result, model_file):
    cursor.execute("""
        INSERT INTO predictions (cycle_id, day, inputs, result, model_file)
        VALUES (%s,%s,%s,%s,%s)
        ON CONFLICT (cycle_id, day, inputs, model_file)
        DO UPDATE SET result=excluded.result, created_at=now()
    """, (cycle_id, day, Json(inputs), Json(result), model_file))


def dashboard(cursor, *, include_prediction_details=False, note_separator=" · "):
    cursor.execute("SELECT * FROM cycles ORDER BY id DESC")
    rows = cursor.fetchall()
    cycles = [row for row in rows if row["archived_at"] is None]
    archived = {row["id"]: row["name"] for row in rows if row["archived_at"] is not None}
    active = next((row for row in cycles if row["finished_at"] is None), None)
    cursor.execute("""
        SELECT o.*, c.name FROM orders o JOIN cycles c ON c.id=o.cycle_id
        WHERE c.archived_at IS NULL
        ORDER BY o.created_at DESC, o.id
    """)
    orders = [{
        "id": str(o["id"]), "cycleName": o["name"], "cycleId": o["cycle_id"],
        "type": "customer", "date": o["recorded_on"].isoformat(), "day": o["day"],
        "quantity": o["quantity"], "weightPerBird": float(o["weight_kg"]),
        "pricePerBird": float(o["price_rp"]), "customerName": o["customer_name"], "unit": "ekor",
        "totalKg": float(o["quantity"] * o["weight_kg"]), "totalPrice": float(o["quantity"] * o["price_rp"]),
    } for o in cursor.fetchall()]
    cursor.execute("""
        SELECT d.cycle_id,c.name,d.day,coalesce(d.operational_date,min(o.recorded_on)) AS date,
               coalesce(sum(o.quantity * o.weight_kg),0) AS kg,
               coalesce(sum(o.quantity * o.price_rp),0) AS revenue,
               string_agg(nullif(o.customer_name,''), %s ORDER BY o.created_at) AS note
        FROM cycle_days d JOIN cycles c ON c.id=d.cycle_id LEFT JOIN orders o USING (cycle_id, day)
        WHERE c.archived_at IS NULL
        GROUP BY d.cycle_id,c.name,d.day,d.completed_at,d.operational_date
        HAVING count(o.id)>0 OR d.completed_at IS NOT NULL
        ORDER BY d.cycle_id,d.day
    """, (note_separator,))
    sales = [{
        "id": f"{s['cycle_id']}:{s['day']}", "cycleName": s["name"], "cycleId": s["cycle_id"],
        "day": s["day"], "date": s["date"].isoformat() if s["date"] else None, "kg": float(s["kg"]),
        "revenue": float(s["revenue"]), "sellPrice": round(s["revenue"] / s["kg"]) if s["kg"] else 0,
        "note": s["note"] or "",
    } for s in cursor.fetchall()]
    cursor.execute("""
        SELECT p.*, c.name, d.operational_date AS date,
               (d.completed_at IS NOT NULL) AS input_day_completed
        FROM predictions p JOIN cycles c ON c.id=p.cycle_id
        LEFT JOIN cycle_days d ON d.cycle_id=p.cycle_id AND d.day=p.day
        WHERE c.archived_at IS NULL ORDER BY p.created_at DESC,p.id DESC
    """)
    predictions = [{
        **p["result"], "id": p["id"], "cycleId": p["cycle_id"], "cycleName": p["name"],
        "date": p["date"].isoformat() if p["date"] else None, "createdAt": p["created_at"].isoformat(),
        "inputDayCompleted": p["input_day_completed"],
        **({"modelArtifact": p["model_file"], "modelInputs": p["inputs"],
            "inputThroughDay": p["day"]} if include_prediction_details else {}),
    } for p in cursor.fetchall()]
    cursor.execute("""
        SELECT l.*, d.operational_date AS recorded_on
        FROM stock_losses_effective l JOIN cycles c ON c.id=l.cycle_id
        JOIN cycle_days d ON d.cycle_id=l.cycle_id AND d.day=l.day
        WHERE c.archived_at IS NULL ORDER BY l.created_at DESC
    """)
    losses = [{
        "id": str(o["id"]), "cycleId": o["cycle_id"], "day": o["day"],
        "kind": o["kind"], "kg": float(o["weight_kg"]), "birds": o["birds"],
        "date": o["recorded_on"].isoformat() if o["recorded_on"] else None,
    } for o in cursor.fetchall()]
    cursor.execute("""
        SELECT c.name,d.day FROM cycle_days d JOIN cycles c ON c.id=d.cycle_id
        WHERE d.completed_at IS NOT NULL AND c.archived_at IS NULL
    """)
    completed = [f"{d['name']}:day:{d['day']}" for d in cursor.fetchall()]
    cursor.execute("SELECT snapshot,active_cycle_id FROM legacy_import WHERE id=1")
    backup = cursor.fetchone()
    if backup:
        snapshot = backup["snapshot"]
        imported_name = snapshot["cycle"]["name"] if backup["active_cycle_id"] else None
        sales = [
            {**item, "id": "legacy:" + str(item.get("id", index)),
             **({"note": (item.get("note") or "").replace(" · ", note_separator)}
                if note_separator != " · " else {})}
            for index, item in enumerate(snapshot.get("sales", []))
            if item.get("cycleName") != imported_name
        ] + sales
        predictions.extend(
            {**item, "id": "legacy:" + str(item.get("id", index)),
             "cycleId": backup["active_cycle_id"] if item.get("cycleName") == imported_name else None,
             **({"modelArtifact": None, "modelInputs": None, "inputThroughDay": item.get("hari_terisi")}
                if include_prediction_details else {})}
            for index, item in enumerate(snapshot.get("predictions", []))
            if item.get("cycleName") != imported_name or backup["active_cycle_id"] not in archived
        )
    cursor.execute("""
        SELECT d.cycle_id,d.day,d.operational_date,d.completed_at,
            EXISTS(SELECT 1 FROM orders o WHERE (o.cycle_id,o.day)=(d.cycle_id,d.day))
            OR EXISTS(SELECT 1 FROM stock_losses l WHERE (l.cycle_id,l.day)=(d.cycle_id,d.day))
            OR EXISTS(SELECT 1 FROM stock_loss_day_totals t WHERE (t.cycle_id,t.day)=(d.cycle_id,d.day))
            AS has_records
        FROM cycle_days d ORDER BY d.day
    """)
    days = {}
    for row in cursor.fetchall():
        value = row["operational_date"]
        days.setdefault(row["cycle_id"], []).append({
            "day": row["day"], "date": value.isoformat() if value else None,
            "completed": row["completed_at"] is not None, "hasRecords": row["has_records"],
        })

    def dashboard_cycle(row):
        view = cycle_view(row)
        records = days.get(row["id"], [])
        known = [item["date"] for item in records if item["date"]
                 and (item["day"] == 1 or item["completed"] or item["hasRecords"])]
        final = next((item["date"] for item in records if item["day"] == 3), None)
        return {
            **view, "days": records,
            "periodEnd": final if row["finished_at"] else (known[-1] if known else None),
            "datesNeedReview": any(not item["date"] and (item["completed"] or item["hasRecords"])
                                   for item in records),
        }

    return {
        "cycle": dashboard_cycle(active) if active else None,
        "cycles": [dashboard_cycle(row) for row in cycles], "currentDay": active["current_day"] if active else 0,
        "orders": orders, "sales": sales, "predictions": predictions, "losses": losses,
        "date": today().isoformat(), "completedDays": completed, "reservedCycleNames": list(archived.values()),
    }


def prices(cursor):
    cursor.execute("SELECT weight_kg,price_rp FROM price_lists ORDER BY weight_kg")
    return [{"weight": float(row["weight_kg"]), "price": float(row["price_rp"])} for row in cursor.fetchall()]


if __name__ == "__main__":
    try:
        migrate()
    except psycopg2.Error as error:
        raise SystemExit(
            f"Migrasi PostgreSQL gagal ({type(error).__name__}, SQLSTATE {error.pgcode or '-'}). "
            "Periksa DATABASE_MIGRATION_URL atau DATABASE_URL, akses database dan izin migrasi."
        ) from None
    print("Migrasi PostgreSQL selesai.")

