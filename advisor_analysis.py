"""Resolve Advisor analysis scopes and calculate comparisons from recorded facts."""

import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

from advisor_presentation import cycle_view, sales_view, sum_field


MONTHS = "januari februari maret april mei juni juli agustus september oktober november desember".split()
DAY_WORDS = {"pertama": 1, "satu": 1, "kedua": 2, "dua": 2, "ketiga": 3, "tiga": 3}
DAY_VALUE = r"[1-3]|pertama|satu|kedua|dua|ketiga|tiga"
DAY_PATTERN = re.compile(rf"\b(?:hari\s*(?:ke\s*-?\s*)?|h\s*-?\s*)({DAY_VALUE})\b")
CYCLE_PATTERN = re.compile(r"\bsiklus\s*(?:ke\s*-?\s*)?(\d+)\b")
RANK = re.compile(r"tertinggi|paling tinggi|terbesar|paling banyak|terendah|hari keberapa")
COMPARE = re.compile(r"banding|selisih|meningkat|menurun|perubahan|lebih (?:tinggi|rendah)|perkembangan|berubah")
TREND = re.compile(r"\btren\b|beberapa siklus terakhir|sering mengalami kerugian|perkembangan harga")
FOLLOW = re.compile(r"^(?:kalau|bagaimana dengan|lalu|terus|kenapa|mengapa|bandingkan dengan)\b|\b(?:yang tadi|siklus ini)\b")
DATE_TERMS = re.compile(r"\b(?:hari ini|kemarin|minggu ini)\b|\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{4}|\b\d{1,2}\s+[a-z]+\s+\d{4}\b")
METRICS = ("orders", "birds", "kg", "revenue", "stock_kg", "stock_birds", "profit_rp", "profit_pct", "sell_price", "buy_price")


@dataclass
class Scope:
    kind: str
    cycles: tuple = ()
    days: tuple = ()
    period: tuple = ()
    previous: bool = False
    latest: int = 0
    rank: str | None = None
    lowest: bool = False
    reference: tuple = ()
    only_losses: bool = False


def day_numbers(text):
    values = list(DAY_PATTERN.findall(text))
    continuation = re.search(rf"\bhari\s*({DAY_VALUE})\s*(?:dan|sampai|ke|–|-)\s*({DAY_VALUE})(?:\s*(?:dan|–|-)\s*({DAY_VALUE}))?\b", text)
    if continuation:
        values.extend(value for value in continuation.groups() if value)
    days = tuple(dict.fromkeys(int(value) if value.isdigit() else DAY_WORDS[value] for value in values))
    if len(days) == 2 and re.search(r"\b(?:sampai|hingga)\b", text):
        return tuple(range(min(days), max(days) + 1))
    return days


def date_period(text, today):
    if "kemarin" in text:
        day = today - timedelta(days=1)
    elif "minggu ini" in text:
        return (today - timedelta(days=today.weekday()), today)
    elif "hari ini" in text:
        day = today
    else:
        iso = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", text)
        numeric = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", text)
        words = re.search(r"\b(\d{1,2})\s+([a-z]+)\s+(\d{4})\b", text)
        try:
            if iso:
                day = date(*map(int, iso.groups()))
            elif numeric:
                d, m, y = map(int, numeric.groups())
                day = date(y, m, d)
            elif words:
                d, m, y = words.groups()
                month = next(i for i, name in enumerate(MONTHS, 1) if m in (name, name[:3], "agt" if name == "agustus" else name))
                day = date(int(y), month, int(d))
            else:
                return ()
        except (ValueError, StopIteration):
            return (None, None)
    return (day, day)


def resolve_scope(question, prior_messages, today):
    previous_scope = None
    for text in [*(item.text for item in prior_messages if item.role == "user"), question]:
        current = parse_scope(text, previous_scope, today)
        if current is not None:
            previous_scope = current
    return current


def parse_scope(question, prior, today):
    text = " ".join(question.casefold().split())
    numbers = [int(n) for n in CYCLE_PATTERN.findall(text)]
    chain = re.search(r"\bsiklus\s+(\d+)\s*(?:dan|,|–|-)\s*(\d+)(?:\s*(?:dan|,)\s*(\d+))?\b", text)
    if chain:
        numbers.extend(int(value) for value in chain.groups() if value)
    cycles = tuple(dict.fromkeys(numbers))
    days = day_numbers(text)
    relative_previous = "siklus sebelumnya" in text
    latest_match = re.search(r"\b(dua|tiga|empat|lima|[2-9]|10)\s+siklus terakhir\b", text)
    latest = 0
    if latest_match:
        count = latest_match[1]
        latest = int(count) if count.isdigit() else {"dua": 2, "tiga": 3, "empat": 4, "lima": 5}[count]
    comparison = bool(COMPARE.search(text))
    lowest = bool(re.search(r"terendah|kerugian terbesar|rugi terbesar|paling rendah", text))
    rank = None
    if RANK.search(text) or lowest:
        rank = ("profit_rp" if re.search(r"rugi|kerugian|profit|keuntungan", text) else
                "orders" if "pesanan" in text else "birds" if "ekor" in text else
                "kg" if "penjualan" in text and not re.search(r"pendapatan|omzet", text) else "revenue")
    period = date_period(text, today) if DATE_TERMS.search(text) and not days else ()
    follow = bool(prior and FOLLOW.search(text))
    reference = prior.reference if follow else ()
    if follow and cycles and prior.cycles and cycles != prior.cycles:
        reference = prior.cycles
    if follow and "lebih" in text and comparison and not days and prior.reference and prior.cycles and not numbers:
        return Scope("cycles", (*prior.reference, *prior.cycles), days=prior.days[:1])
    if follow and not cycles and not relative_previous and not latest:
        cycles = prior.cycles
    if days and prior and not cycles and not relative_previous:
        cycles = prior.cycles
    if days and comparison and len(days) == 1 and prior and prior.days and days[0] not in prior.days:
        days = (*prior.days, *days)
    if follow and not days and not period and (prior.days and not cycles or cycles and prior.kind in {"day", "days"}):
        days = prior.days
    if follow and not days and not cycles and not period:
        return prior
    if period:
        return Scope("date", cycles, period=period)
    if days or re.search(r"antar\s*hari|hari keberapa|(?:seluruh|semua) hari", text) or (
        cycles and "prediksi" in text and comparison and not latest and len(cycles) == 1
    ):
        if not days or comparison and len(days) == 1:
            days = (1, 2, 3)
        return Scope("day" if len(days) == 1 else "days", cycles, days, previous=relative_previous, rank=rank, lowest=lowest, reference=reference)
    if rank and "kapan" in text and not cycles:
        return Scope("date_rank", rank=rank, lowest=lowest)
    if latest or len(cycles) > 1 or rank or comparison and relative_previous:
        return Scope("cycles", cycles, previous=relative_previous, latest=latest, rank=rank, lowest=lowest,
                     only_losses=bool(re.search(r"(?:kerugian|rugi) terbesar", text)))
    if TREND.search(text) or comparison and re.search(r"penjualan|pendapatan|omzet|terjual|harga", text):
        return Scope("trend", latest=5, rank=rank, lowest=lowest)
    if cycles or relative_previous or re.search(r"\b(?:performa|hasil|total pendapatan)\s+(?:usaha )?siklus\b", text):
        return Scope("cycle", cycles, previous=relative_previous, reference=reference)
    return None


def numbered_cycles(cycles):
    result = {}
    for cycle in cycles:
        match = CYCLE_PATTERN.fullmatch(cycle["name"].casefold().strip())
        if match:
            result.setdefault(int(match[1]), []).append(cycle)
    return result


def selected_sales(orders, sales):
    if not orders and sales and all(row.get("sold_kg") == 0 and row.get("revenue_rp") == 0 for row in sales):
        return {"orders": 0, "birds": 0, "kg": 0, "revenue": 0}
    return sales_view(orders, sales)


def prediction_fields(prediction):
    prediction = prediction or {}
    return {
        "profit_rp": prediction.get("estimated_profit_rp"),
        "profit_pct": prediction.get("estimated_profit_pct"),
        "prediction_status": prediction.get("status"),
        "prediction_day": prediction.get("input_through_day"),
        "prediction_model": prediction.get("model_name"),
    }


def daily_row(contract, cycle, day):
    actual = contract["actual"]
    cycle_id = cycle["id"]
    orders = [row for row in actual["orders"] if row["cycle_id"] == cycle_id and row["day"] == day]
    sales = [row for row in actual["sales"] if row["cycle_id"] == cycle_id and row["day"] == day]
    losses = [row for row in actual["stock_losses"] if row["cycle_id"] == cycle_id and row["day"] == day]
    preds = [row for row in contract["predictions"] if row["cycle_id"] == cycle_id and row.get("input_through_day") == day]
    prediction = max(preds, key=lambda row: row.get("created_at") or "", default=None)
    dated = orders or sales
    operational = next((item["date"] for item in cycle.get("operational_days", [])
                        if item["day"] == day and item["date"]), None)
    dates = [operational] if operational else sorted({row["date"] for row in dated if row.get("date")})
    summary = selected_sales(orders, sales) if dated else dict.fromkeys(("orders", "birds", "kg", "revenue"))
    stock = {"stock_kg": None, "stock_birds": None}
    if cycle_id == contract["business"]["active_cycle_id"] and day == contract["business"]["current_day"] and (dated or losses):
        current = actual["current_stock"] or {}
        stock = {"stock_kg": current.get("book_kg"), "stock_birds": current.get("book_birds")}
    elif dated:
        sales_to_day = [row for row in actual["sales"] if row["cycle_id"] == cycle_id and row["day"] in range(1, day + 1)]
        prior_orders = [row for row in actual["orders"] if row["cycle_id"] == cycle_id and row["day"] in range(1, day + 1)]
        prior_losses = [row for row in actual["stock_losses"] if row["cycle_id"] == cycle_id and row["day"] in range(1, day + 1)]
        if {row["day"] for row in sales_to_day} == set(range(1, day + 1)):
            totals = selected_sales(prior_orders, sales_to_day)
            mortality = [row for row in prior_losses if row["kind"] == "mortality"]
            removed_kg = sum_field(prior_losses, "weight_kg") if prior_losses else 0
            dead = sum_field(mortality, "dead_birds") if mortality else 0
            if None not in (cycle.get("initial_stock_kg"), totals["kg"], removed_kg):
                stock["stock_kg"] = round(cycle["initial_stock_kg"] - totals["kg"] - removed_kg, 3)
            if None not in (cycle.get("initial_stock_birds"), totals["birds"], dead):
                if all(row.get("sold_kg") == 0 or any(order["day"] == row["day"] for order in prior_orders) for row in sales_to_day):
                    stock["stock_birds"] = cycle["initial_stock_birds"] - totals["birds"] - dead
    status = "Tercatat" if dated or losses or prediction else "Belum tercatat"
    return {
        "label": f"Hari {day} · {cycle['name']}", "date": " — ".join(dates) or None,
        "cycle_id": cycle_id, "day": day,
        "status": status, **summary, **stock, **prediction_fields(prediction),
        "shrinkage": sum_field([row for row in losses if row["kind"] == "shrinkage"], "weight_kg"),
        "mortality": sum_field([row for row in losses if row["kind"] == "mortality"], "weight_kg"),
    }


def cycle_row(contract, cycle):
    view = cycle_view(contract, cycle)
    dates = sorted({row["date"] for row in contract["actual"]["orders"] + contract["actual"]["sales"]
                    if row["cycle_id"] == cycle["id"] and row.get("date")})
    end = cycle.get("period_end") if cycle.get("operational_days") else (dates[-1] if dates else None)
    start = cycle.get("started_at")
    period = list(dict.fromkeys(value for value in (start, end) if value and (not start or value >= start)))
    return {
        "label": view["name"], "status": "Berjalan" if view["status"] == "active" else "Selesai",
        "cycle_id": cycle["id"],
        "date": " — ".join(period) or None, **view["total"], **prediction_fields(view["prediction"]),
        **{key: view[key] for key in ("capital", "initial_kg", "initial_birds", "stock_kg", "stock_birds", "shrinkage", "mortality")},
        "sell_price": round(view["total"]["revenue"] / view["total"]["kg"], 2)
        if view["total"]["kg"] and view["total"]["revenue"] is not None else None,
        "buy_price": cycle.get("purchase_price_rp_per_kg"),
    }


def rows_by_date(contract, start, end, cycles):
    actual = contract["actual"]
    by_id = {cycle["id"]: cycle["name"] for cycle in contract["business"]["cycles"]}
    allowed = {cycle["id"] for cycle in cycles} if cycles is not None else set(by_id)
    review = {cycle["id"] for cycle in contract["business"]["cycles"] if cycle.get("dates_need_review")}

    def in_period(row):
        return (row["cycle_id"] in allowed and row["cycle_id"] not in review
                and row.get("date") and start.isoformat() <= row["date"] <= end.isoformat())
    order_days = {(row["cycle_id"], row["day"]) for row in actual["orders"]}
    orders, sales = defaultdict(list), defaultdict(list)
    for row in actual["orders"]:
        if in_period(row):
            orders[(row["date"], row["cycle_id"])].append(row)
    for row in actual["sales"]:
        if in_period(row) and (row["cycle_id"], row["day"]) not in order_days:
            sales[(row["date"], row["cycle_id"])].append(row)
    return [
        {"label": by_id[cycle_id], "cycle_id": cycle_id, "date": day,
         **selected_sales(orders[(day, cycle_id)], sales[(day, cycle_id)])}
        for day, cycle_id in sorted(orders.keys() | sales.keys())
    ]


def compare_rows(rows):
    if len(rows) != 2:
        return {}
    changes = {}
    for key in METRICS:
        before, after = (row.get(key) for row in rows)
        if before is not None and after is not None:
            difference = round(after - before, 3)
            changes[key] = {"difference": difference, "percent": round(100 * difference / abs(before), 2) if before else None}
    return changes


def date_totals(rows):
    return {key: sum_field(rows, key) for key in ("orders", "birds", "kg", "revenue")}


def analysis_view(contract, scope, previous_id, named_ids=()):
    business = contract["business"]
    ordered = sorted(business["cycles"], key=lambda row: (row.get("started_at") or "", row["id"]))
    numbers = numbered_cycles(ordered)
    missing = [number for number in scope.cycles if len(numbers.get(number, [])) != 1]
    named = [numbers[number][0] for number in scope.cycles if number not in missing]
    if not scope.cycles and not scope.previous:
        named = [cycle for cycle in ordered if str(cycle["id"]) in named_ids]
    explicit = bool(scope.cycles or named)
    active = next((cycle for cycle in ordered if cycle["id"] == business["active_cycle_id"]), None)
    previous = next((cycle for cycle in ordered if str(cycle["id"]) == previous_id), None)
    kind = scope.kind
    titles = {"day": "Analisis harian", "days": "Perbandingan antarhari", "cycle": "Analisis siklus",
              "cycles": "Perbandingan antarsiklus", "date": "Analisis tanggal pencatatan", "trend": "Tren usaha",
              "date_rank": "Peringkat tanggal pencatatan"}
    notes = []
    if kind in {"date", "date_rank"} and any(cycle.get("dates_need_review") for cycle in contract["business"]["cycles"]):
        notes.append("Analisis tanggal belum mencakup siklus yang tanggalnya perlu diverifikasi.")
    if missing:
        notes.append("Siklus berikut tidak ditemukan atau namanya tidak unik: " + ", ".join(map(str, missing)) + ".")
    if scope.previous and previous is None:
        notes.append("Belum ada siklus selesai sebelumnya yang sesuai.")
    if kind == "date_rank":
        by_date = defaultdict(list)
        for row in rows_by_date(contract, date.min, date.max, None):
            by_date[row["date"]].append(row)
        rows = [{"label": day, **date_totals(group)} for day, group in by_date.items()]
    elif kind == "date":
        if None in scope.period:
            rows = []
            notes.append("Tanggal tidak valid. Gunakan format seperti 10 Desember 2026.")
        else:
            start, end = scope.period
            rows = rows_by_date(contract, start, end, named if explicit else None)
            titles[kind] += f" · {start.isoformat()}" + (f" — {end.isoformat()}" if start != end else "")
    elif kind in {"day", "days", "cycle"}:
        chosen = named if explicit else [previous] if scope.previous else [active]
        if not any(chosen) and not missing:
            notes.append("Sebutkan nomor siklus yang ingin dianalisis karena belum ada siklus aktif yang sesuai.")
        rows = [
            row for cycle in chosen if cycle
            for row in ([daily_row(contract, cycle, day) for day in scope.days] if scope.days else [cycle_row(contract, cycle)])
        ]
    else:
        chosen = named if explicit else [item for item in (previous, active) if item] if scope.previous else ordered
        if scope.latest:
            chosen = chosen[-scope.latest:]
        elif not explicit and not scope.previous and not scope.rank:
            chosen = chosen[-5:]
        rows = [daily_row(contract, cycle, scope.days[0]) if scope.days else cycle_row(contract, cycle) for cycle in chosen]
    if kind in {"cycle", "cycles", "trend"} and any(row.get("status") == "Berjalan" for row in rows):
        notes.append("Siklus berjalan masih sementara. Lama pencatatannya dapat berbeda dari siklus selesai.")
    if kind in {"day", "days"} and any(row["status"] == "Belum tercatat" for row in rows):
        notes.append("Hari yang belum dicatat tidak dihitung sebagai nol atau dipakai dalam selisih.")
    ranked = [row for row in rows if scope.rank and row.get(scope.rank) is not None
              and (not scope.only_losses or row["prediction_status"] == "Rugi")]
    leader = (min if scope.lowest else max)(ranked, key=lambda row: row[scope.rank], default=None) if scope.rank else None
    leaders = [row["label"] for row in ranked if leader and row[scope.rank] == leader[scope.rank]]
    if scope.only_losses and not leader:
        notes.append("Belum ada prediksi Rugi dalam cakupan yang diminta.")
    displayed = rows[:12]
    if len(rows) > len(displayed):
        notes.append(f"Tabel menampilkan {len(displayed)} dari {len(rows)} baris yang cocok.")
    if not rows and not notes:
        notes.append("Belum ada pencatatan pada cakupan yang diminta.")
    return {
        "topic": "analysis", "kind": kind, "title": titles[kind], "rows": displayed, "notes": notes,
        "total": date_totals(rows) if kind == "date" and rows else None,
        "changes": compare_rows(rows) if kind in {"days", "cycles"} else {},
        "ranking": {"labels": leaders[:12], "metric": scope.rank, "value": leader[scope.rank], "lowest": scope.lowest}
        if leader else None,
    }
