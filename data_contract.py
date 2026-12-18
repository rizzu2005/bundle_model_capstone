"""Map the dashboard snapshot to the grouped API contract."""

from decimal import Decimal


def prediction_view(record):
    inputs = record.get("modelInputs")
    return {
        "id": record["id"],
        "cycle_id": record.get("cycleId"),
        "cycle_name": record.get("cycleName"),
        "created_at": record.get("createdAt"),
        "target_period": {"kind": "cycle", "start_day": 1, "end_day": 3},
        "input_through_day": record.get("inputThroughDay"),
        "model_name": record.get("model"),
        "model_artifact": record.get("modelArtifact"),
        "model_version": None,
        "input_source": "postgresql" if inputs is not None else None,
        "inputs": inputs,
        "estimated_profit_rp": record.get("profit_rp"),
        "estimated_profit_pct": record.get("profit_pct"),
        "profit_range_pct": record.get("rentang_pct"),
        "status": record.get("status"),
        "warnings": record.get("peringatan"),
        "loss_estimates": record.get("estimasi_penyusutan"),
    }


def grouped_data(snapshot, prices, used_stock):
    active = snapshot["cycle"]
    stock = None
    if active is not None:
        used_kg, used_birds = used_stock
        stock = {
            "cycle_id": active["id"],
            "book_kg": float(Decimal(str(active["totalKg"])) - used_kg),
            "book_birds": active["totalBirds"] - int(used_birds),
            "source": "stock_ledger",
        }

    return {
        "actual": {
            "as_of_date": next((day["date"] for day in (active or {}).get("days", [])
                                if day["day"] == snapshot["currentDay"] and day["date"]), snapshot["date"]),
            "current_stock": stock,
            "sales": [{
                "id": sale["id"],
                "cycle_id": sale.get("cycleId"),
                "cycle_name": sale.get("cycleName"),
                "day": sale.get("day"),
                "date": sale.get("date"),
                "sold_kg": sale.get("kg"),
                "revenue_rp": sale.get("revenue"),
                "average_sell_price_rp_per_kg": sale.get("sellPrice") if sale.get("kg") else None,
                "source": "legacy_import" if sale.get("cycleId") is None else "postgresql",
            } for sale in snapshot["sales"]],
            "orders": [{
                "id": order["id"],
                "cycle_id": order["cycleId"],
                "day": order["day"],
                "date": order["date"],
                "quantity_birds": order["quantity"],
                "weight_kg_per_bird": order["weightPerBird"],
                "price_rp_per_bird": order["pricePerBird"],
                "total_kg": order["totalKg"],
                "total_rp": order["totalPrice"],
            } for order in snapshot["orders"]],
            "stock_losses": [{
                "id": loss["id"],
                "cycle_id": loss["cycleId"],
                "day": loss["day"],
                "kind": loss["kind"],
                "date": loss.get("date"),
                "weight_kg": loss["kg"],
                "dead_birds": loss["birds"] if loss["kind"] == "mortality" else None,
            } for loss in snapshot["losses"]],
            "operating_expenses": None,
        },
        "predictions": [prediction_view(item) for item in snapshot["predictions"]],
        "business": {
            "active_cycle_id": active["id"] if active else None,
            "current_day": snapshot["currentDay"] if active else None,
            "cycles": [{
                "id": cycle["id"],
                "name": cycle["name"],
                "started_at": cycle["startedAt"],
                "operational_days": cycle.get("days", []),
                "period_end": cycle.get("periodEnd"),
                "dates_need_review": cycle.get("datesNeedReview", False),
                "status": cycle["status"],
                "initial_stock_kg": cycle["totalKg"],
                "initial_stock_birds": cycle["totalBirds"],
                "purchase_capital_rp": cycle["totalCapital"],
                "purchase_price_rp_per_kg": cycle["buyPrice"],
            } for cycle in snapshot["cycles"]],
            "price_list": [{
                "weight_kg_per_bird": price["weight"],
                "price_rp_per_bird": price["price"],
            } for price in prices],
        },
    }
