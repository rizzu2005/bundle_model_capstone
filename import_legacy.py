"""Import a browser export into an empty APM database without modifying the source."""

import argparse
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from psycopg2 import Error as DatabaseError
from psycopg2.extras import Json

import operations as db
from schemas import Cycle, Order


def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"))


def kg(value):
    return Decimal(str(value)).quantize(Decimal("0.001"))


def import_snapshot(snapshot):
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("cycle"), dict):
        raise ValueError("Format cadangan localStorage tidak dikenali.")
    for field in ("sales", "orders", "predictions", "losses", "completedDays"):
        if not isinstance(snapshot.get(field, []), list):
            raise ValueError(f"Field {field} pada cadangan tidak valid.")
    for field in ("sales", "orders", "predictions", "losses"):
        if any(not isinstance(row, dict) for row in snapshot.get(field, [])):
            raise ValueError(f"Format detail {field} pada cadangan tidak valid.")

    with db.transaction(write=True) as cursor:
        cursor.execute("SELECT 1 FROM legacy_import UNION ALL SELECT 1 FROM cycles LIMIT 1")
        if cursor.fetchone():
            raise db.Conflict("Impor hanya dapat dijalankan pada database operasional kosong.")
        cycle_id = import_active_cycle(cursor, snapshot)
        cursor.execute("INSERT INTO legacy_import (id,snapshot,active_cycle_id) VALUES (1,%s,%s)",
                       (Json(snapshot), cycle_id))
    return cycle_id


def import_active_cycle(cursor, snapshot):
    source = snapshot["cycle"]
    day = snapshot.get("currentDay")
    name = source["name"]
    if type(day) is not int or day not in (0, 1, 2, 3):
        raise ValueError("Hari siklus pada cadangan perlu direkonsiliasi sebelum impor.")
    if day == 0:
        return None
    if any(row.get("cycleName") == name for row in snapshot.get("losses", [])):
        raise ValueError("Cadangan memuat susut atau kematian yang perlu direkonsiliasi sebelum impor.")

    data = Cycle(
        name=name, startedAt=source["startedAt"], totalKg=kg(source["totalKg"]),
        totalBirds=source["totalBirds"], totalCapital=money(source["totalCapital"]),
    )
    cycle_id = db.save_cycle(cursor, data)["id"]
    completed = set(snapshot.get("completedDays", []))
    orders = [row for row in snapshot.get("orders", []) if row.get("cycleName") == name]
    sales = [row for row in snapshot.get("sales", []) if row.get("cycleName") == name]
    if any(row.get("day") not in range(1, day + 1) for row in orders + sales):
        raise ValueError("Hari transaksi aktif di cadangan tidak konsisten.")
    if any(row.get("type") != "customer" for row in orders):
        raise ValueError("Catatan pembelian lama perlu direkonsiliasi sebelum impor.")
    order_totals = defaultdict(lambda: (Decimal(0), Decimal(0)))
    sale_totals = defaultdict(lambda: (Decimal(0), Decimal(0)))
    for row in sales:
        weight = kg(row["kg"])
        revenue = money(row["revenue"]) if "revenue" in row else weight * money(row["sellPrice"])
        total_weight, total_revenue = sale_totals[row["day"]]
        sale_totals[row["day"]] = total_weight + weight, total_revenue + revenue

    for index in range(1, day + 1):
        day_orders = [item for item in orders if item["day"] == index]
        evidence = {date.fromisoformat(item["date"])
                    for item in day_orders + [sale for sale in sales if sale["day"] == index]
                    if item.get("date")}
        is_complete = f"{name}:day:{index}" in completed
        if index == 1:
            if evidence - {date.fromisoformat(snapshot["cycle"]["startedAt"])}:
                raise ValueError("Tanggal Hari 1 pada cadangan perlu direkonsiliasi.")
        elif len(evidence) == 1:
            db.set_operational_date(cursor, cycle_id, index, next(iter(evidence)))
        elif evidence or is_complete or day_orders:
            raise ValueError(f"Tanggal Hari {index} pada cadangan perlu direkonsiliasi.")
        for row in day_orders:
            record = Order(
                id=uuid5(NAMESPACE_URL, "apm-legacy-order:" + str(row["id"])),
                day=index, quantity=row["quantity"], weight=kg(row["weightPerBird"]),
                customerName=row.get("customerName") or "",
            )
            sale_date = date.fromisoformat(row["date"])
            price = money(row["pricePerBird"])
            if price <= 0 or kg(row["totalKg"]) != record.weight * record.quantity or money(row["totalPrice"]) != price * record.quantity:
                raise ValueError("Total harga atau bobot pesanan lama tidak konsisten.")
            cycle = db.open_day(cursor, cycle_id, index)
            db.check_stock(cursor, cycle, record.weight * record.quantity, record.quantity)
            cursor.execute("""
                INSERT INTO orders (id,cycle_id,day,recorded_on,quantity,weight_kg,price_rp,customer_name,created_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,coalesce(%s::timestamptz,now()))
            """, (str(record.id), cycle_id, index, sale_date, record.quantity, record.weight, price,
                  record.customerName, row.get("createdAt")))
            weight, revenue = order_totals[index]
            order_totals[index] = weight + record.weight * record.quantity, revenue + price * record.quantity

        if order_totals[index] != sale_totals[index]:
            raise ValueError("Rekap penjualan aktif berbeda dari pesanan. Rekonsiliasi cadangan sebelum impor.")
        if index < day and not is_complete:
            raise ValueError("Hari sebelumnya belum lengkap pada cadangan.")
        if is_complete:
            db.complete_day(cursor, cycle_id, index)

    return cycle_id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path)
    args = parser.parse_args()
    db.load_database_environment()
    try:
        cycle_id = import_snapshot(json.loads(args.backup.read_text(encoding="utf-8-sig")))
    except DatabaseError as error:
        parser.exit(1, f"Impor gagal ({type(error).__name__}, SQLSTATE {error.pgcode or '-'}). Periksa konfigurasi database.\n")
    except (ValueError, KeyError, ArithmeticError, db.Conflict) as error:
        parser.exit(1, f"Impor dibatalkan: {error}\n")
    print(f"Cadangan disimpan di PostgreSQL. ID siklus aktif: {cycle_id or '-'}.")


if __name__ == "__main__":
    main()
