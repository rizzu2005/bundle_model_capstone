import os
import unittest
from io import BytesIO
from unittest.mock import patch
from uuid import uuid4

import psycopg2
from openpyxl import load_workbook
from psycopg2 import sql

import operations
from api import app


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_invalid_prediction_is_rejected(self):
        result = self.client.post("/api/predict", json={"penjualan_kg": [0, None, 1]})
        self.assertEqual(result.status_code, 400)
        self.assertIn("detail", result.json)

    def test_analytics_uses_team_dataset(self):
        result = self.client.get("/api/v1/analytics")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json["source"], "dashboard/dash/data")
        self.assertTrue(result.json["daily"])

    def test_prediction_preserves_legacy_contract(self):
        selected_models = {
            1: "Linear Regression (terpisah) hari 1",
            2: "Random Forest (terpisah) hari 2",
            3: "Linear Regression (terpisah) hari 3",
        }
        for day in range(1, 4):
            result = self.client.post("/api/predict", json={
                "total_ayam_kg": 1800,
                "harga_beli_per_kg": 35000,
                "harga_jual_per_kg": 40000,
                "penjualan_kg": [600] * day + [None] * (3 - day),
                "hari_mulai": 0,
            })
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json["hari_terisi"], day)
            self.assertEqual(result.json["model"], selected_models[day])
            self.assertAlmostEqual(
                result.json["profit_rp"],
                result.json["profit_pct"] / 100 * 1800 * 35000,
            )
            self.assertIn("rentang_pct", result.json)


@unittest.skipUnless(os.getenv("APM_TEST_DATABASE_URL"), "Atur APM_TEST_DATABASE_URL untuk uji PostgreSQL.")
class OperationalTest(unittest.TestCase):
    def setUp(self):
        database = os.environ["APM_TEST_DATABASE_URL"]
        schema = f"apm_test_{uuid4().hex}"
        admin = psycopg2.connect(database)
        self.addCleanup(admin.close)
        admin.autocommit = True
        with admin.cursor() as cursor:
            cursor.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))

        def drop_schema():
            with admin.cursor() as cursor:
                cursor.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))

        self.addCleanup(drop_schema)
        config = patch.dict(os.environ, {
            "DATABASE_URL": psycopg2.extensions.make_dsn(database, options=f"-c search_path={schema}"),
            "DATABASE_MIGRATION_URL": "",  # Tests must never use an administrator URL from .env.
        })
        config.start()
        self.addCleanup(config.stop)
        operations.migrate()
        operations.migrate()
        self.client = app.test_client()

    def test_chat_history_replay_isolation_pagination_and_clear(self):
        path = "/api/v1/chat/history"
        headers = {"Authorization": f"Bearer {'a' * 64}"}
        other = {"Authorization": f"Bearer {'b' * 64}"}
        self.assertEqual(self.client.get(path).status_code, 401)
        self.assertEqual(self.client.get(path, headers=headers).json["messages"], [])

        def send(question, revision, request_id=None):
            return self.client.post("/api/v1/chat", json={"message": question}, headers={
                **headers, "X-Chat-Turn": f"{revision}:{request_id or uuid4()}",
            })

        card = {"topic": "analysis", "rows": [{"label": "Siklus 10", "revenue": 56000}]}
        answer = {"success": True, "reply": "Ringkasan usaha", "presentation": card}
        request_id = uuid4()
        with patch("chatbot.answer_chat", return_value=answer) as model:
            self.assertEqual(send("Rangkum Siklus 10", 0, request_id).status_code, 200)
            self.assertEqual(send("Rangkum Siklus 10", 0, request_id).json["presentation"], card)
            self.assertEqual(model.call_count, 1)
            self.assertEqual(send("Kalau Hari 2?", 1).status_code, 200)
            self.assertEqual(model.call_args.args[0].history[0].text, "Rangkum Siklus 10")
            self.assertEqual(send("password=example", 2).status_code, 400)
            self.assertEqual(self.client.get(path, headers=other).json["messages"], [])
            self.assertEqual(self.client.get(path, headers=headers).json["messages"][1]["presentation"], card)
            first_cycle = self.create("Siklus Uji 1")
            for day in range(1, 4):
                self.assertEqual(self.client.post(first_cycle + "/days/complete", json={"day": day}).status_code, 200)
            self.assertEqual(self.client.post(first_cycle + "/rollover").status_code, 200)
            self.create("Siklus Uji 2")
            self.assertEqual(self.client.get(path, headers=headers).json["messages"][1]["presentation"], card)
            with patch("chat_history.PAGE_SIZE", 1):
                page = self.client.get(path, headers=headers).json
                older = self.client.get(path, headers=headers, query_string={"before": page["before"]}).json
                self.assertEqual(page["messages"][0]["text"], "Kalau Hari 2?")
                self.assertEqual(older["messages"][0]["text"], "Rangkum Siklus 10")

        def clear_while_answering(_payload):
            self.assertEqual(self.client.delete(path, headers=headers).status_code, 200)
            return answer

        with patch("chatbot.answer_chat", side_effect=clear_while_answering):
            self.assertEqual(send("Stok terbaru?", 2).status_code, 409)
        self.assertEqual(self.client.get(path, headers=headers).json["messages"], [])
        self.assertEqual(send("Permintaan lama", 2).status_code, 409)
        with patch("chatbot.answer_chat", return_value=answer) as model:
            self.assertEqual(send("Percakapan baru", 3).status_code, 200)
            self.assertEqual(model.call_args.args[0].history, [])

    def create(self, name="Uji 1"):
        response = self.client.post("/api/v1/cycles", json={
            "name": name, "startedAt": "2026-12-05", "totalKg": 10,
            "totalBirds": 10, "totalCapital": 350000,
        })
        self.assertEqual(response.status_code, 201, response.json)
        return f"/api/v1/cycles/{response.json['id']}"

    def test_excel_export_keeps_customer_names_on_separate_lines_in_one_cell(self):
        cycle = self.create("Excel A")
        names = ("qq", "ss", "Rizky Farizi", "A · B")
        for name in names:
            result = self.client.post(cycle + "/orders", json={
                "id": str(uuid4()), "day": 1, "quantity": 1, "weight": 0.65, "customerName": name,
            })
            self.assertEqual(result.status_code, 201, result.json)
        for day in range(1, 4):
            self.assertEqual(self.client.post(cycle + "/days/complete", json={"day": day}).status_code, 200)
        self.assertEqual(self.client.post(cycle + "/rollover").status_code, 200)
        other = self.create("Excel B")
        for customer in ("Budi Santoso", ""):
            result = self.client.post(other + "/orders", json={
                "id": str(uuid4()), "day": 1, "quantity": 1, "weight": 0.65, "customerName": customer,
            })
            self.assertEqual(result.status_code, 201, result.json)
        self.assertEqual(self.client.post(other + "/days/complete", json={"day": 1}).status_code, 200)
        self.assertEqual(self.client.post(other + "/days/complete", json={"day": 2}).status_code, 200)
        sales = self.client.get("/api/v1/dashboard").json["sales"]
        for ids, notes in (
            ([sale["id"] for sale in sales if sale["cycleName"] == "Excel A"], ["\n".join(names), None, None]),
            ([sale["id"] for sale in sales], ["\n".join(names), None, None, "Budi Santoso", None]),
        ):
            with self.subTest(ids=ids):
                result = self.client.post("/api/v1/history/export/xlsx", json={"sale_ids": ids})
                self.assertEqual(result.status_code, 200)
                sheet = load_workbook(BytesIO(result.data)).active
                self.assertEqual([cell.value for cell in sheet["F"][1:]], notes)
                self.assertEqual(sheet["F2"].alignment.vertical, "top")
                self.assertTrue(sheet["F2"].alignment.wrap_text)
                self.assertGreaterEqual(sheet.row_dimensions[2].height, 60)
                self.assertEqual(sheet.auto_filter.ref, sheet.dimensions)

    def test_three_days_stock_and_history(self):
        cycle = self.create()
        self.assertEqual(self.client.get("/api/v1/health").json["database"], "ready")
        state = self.client.get("/api/v1/data").json
        self.assertEqual(state["actual"]["sales"], [])
        self.assertEqual(state["actual"]["current_stock"]["book_kg"], 10)
        self.assertIsNone(state["actual"]["operating_expenses"])
        self.assertEqual(state["business"]["price_list"][1]["price_rp_per_bird"], 28000)
        incomplete = self.client.post(cycle + "/predictions", json={"day": 1})
        self.assertEqual(incomplete.status_code, 409)
        order = {"id": str(uuid4()), "day": 1, "quantity": 2, "weight": 0.65, "customerName": "Uji"}
        result = self.client.post(cycle + "/orders", json=order)
        self.assertEqual(result.status_code, 201, result.json)
        self.assertEqual(result.json["sales"][0]["revenue"], 56000)
        self.assertEqual(result.json["sales"][0]["kg"], 1.3)
        self.assertEqual(self.client.post(cycle + "/orders", json=order).status_code, 200)
        excess = {**order, "id": str(uuid4()), "quantity": 9}
        self.assertEqual(self.client.post(cycle + "/orders", json=excess).status_code, 409)
        loss = {"id": str(uuid4()), "day": 1, "kind": "mortality", "weight": 0.7, "birds": 1}
        self.assertEqual(self.client.post(cycle + "/losses", json=loss).status_code, 201)
        self.assertEqual(self.client.post(cycle + "/losses", json=loss).status_code, 200)
        self.assertEqual(self.client.post(cycle + "/complete").status_code, 409)
        for day in range(1, 4):
            path = cycle + "/days/complete"
            self.assertEqual(self.client.post(path, json={"day": day}).status_code, 200)
            self.assertEqual(self.client.post(path, json={"day": day}).status_code, 409)
            result = self.client.post(cycle + "/predictions", json={"day": day})
            self.assertEqual(result.status_code, 200, result.json)
            self.assertEqual(result.json["predictions"][0]["hari_terisi"], day)
            self.assertEqual(result.json["sales"][day - 1]["kg"], 1.3 if day == 1 else 0)
        response = self.client.get("/api/v1/data")
        self.assertEqual(response.status_code, 200, response.json)
        state = response.json
        self.assertEqual(state["actual"]["current_stock"]["book_kg"], 8)
        self.assertEqual(state["actual"]["current_stock"]["book_birds"], 7)
        self.assertEqual(state["actual"]["orders"][0]["price_rp_per_bird"], 28000)
        self.assertEqual(state["actual"]["stock_losses"][0]["dead_birds"], 1)
        self.assertEqual(state["actual"]["sales"][1]["revenue_rp"], 0)
        self.assertIsNone(state["actual"]["sales"][1]["average_sell_price_rp_per_kg"])
        forecast = state["predictions"][0]
        self.assertEqual(forecast["cycle_id"], state["business"]["active_cycle_id"])
        self.assertEqual(forecast["input_source"], "postgresql")
        self.assertEqual(forecast["target_period"], {"kind": "cycle", "start_day": 1, "end_day": 3})
        self.assertEqual(forecast["input_through_day"], 3)
        self.assertEqual(forecast["inputs"]["penjualan_kg"], [1.3, 0, 0])
        self.assertEqual(state["predictions"][-1]["inputs"]["penjualan_kg"], [1.3, None, None])
        self.assertEqual(forecast["model_artifact"], "model_hari3.joblib")
        self.assertIsNone(forecast["model_version"])
        self.assertTrue(forecast["created_at"])
        self.assertEqual(self.client.post(cycle + "/complete").status_code, 200)
        self.create("Uji 2")
        dashboard = app.test_client().get("/api/v1/dashboard").json
        self.assertEqual(dashboard["cycle"]["name"], "Uji 2")
        self.assertEqual(len(dashboard["orders"]), 1)
        self.assertEqual(len(dashboard["losses"]), 1)
        self.assertEqual(len(dashboard["sales"]), 3)
        self.assertEqual(len(dashboard["predictions"]), 3)
        self.assertNotIn("modelInputs", dashboard["predictions"][0])
        self.assertTrue(all(item["inputDayCompleted"] for item in dashboard["predictions"]))

    def test_database_failure_is_json(self):
        with patch.dict(os.environ, {"DATABASE_URL": ""}):
            response = self.client.get("/api/v1/dashboard")
        self.assertEqual(response.status_code, 503)
        self.assertIn("detail", response.json)

    def test_legacy_import_preserves_history_and_current_stock(self):
        from import_legacy import import_snapshot

        snapshot = {
            "cycle": {"name": "Aktif", "startedAt": "2026-12-04", "totalKg": 10,
                      "totalBirds": 10, "totalCapital": 350000},
            "currentDay": 2,
            "completedDays": ["Aktif:day:1"],
            "orders": [{
                "id": "pesanan-1", "type": "customer", "cycleName": "Aktif", "day": 1,
                "date": "2026-12-04", "quantity": 2, "weightPerBird": 0.65,
                "pricePerBird": 28000, "totalKg": 1.3, "totalPrice": 56000,
            }],
            "sales": [
                {"id": "lama", "cycleName": "Lampau", "day": 1, "date": "2026-11-01", "kg": 2},
                {"id": "pesanan-1", "cycleName": "Aktif", "day": 1, "date": "2026-12-04",
                 "kg": 1.3, "revenue": 56000},
            ],
        }
        invalid = {**snapshot, "sales": snapshot["sales"][:1]}
        with self.assertRaises(ValueError):
            import_snapshot(invalid)
        self.assertIsNone(self.client.get("/api/v1/dashboard").json["cycle"])
        imported = import_snapshot(snapshot)
        result = self.client.get("/api/v1/dashboard").json
        self.assertEqual(result["cycle"]["id"], imported)
        self.assertEqual(result["currentDay"], 2)
        self.assertEqual(result["orders"][0]["date"], "2026-12-04")
        self.assertEqual(len(result["sales"]), 2)
        self.assertEqual(result["sales"][1]["revenue"], 56000)
        legacy = self.client.get("/api/v1/data").json["actual"]["sales"][0]
        self.assertEqual(legacy["source"], "legacy_import")
        self.assertIsNone(legacy["revenue_rp"])
        with self.assertRaises(operations.Conflict):
            import_snapshot(snapshot)

    def test_cycle_loss_totals_replace_weights_without_double_counting(self):
        cycle = self.create()
        legacy = {"id": str(uuid4()), "day": 1, "kind": "mortality", "weight": 0.5, "birds": 1}
        self.assertEqual(self.client.post(cycle + "/losses", json=legacy).status_code, 201)
        payload = {"day": 1, "shrinkage_kg": 0.75, "mortality_kg": 1.25}
        for _ in range(2):
            response = self.client.patch(cycle + "/losses", json=payload)
            self.assertEqual(response.status_code, 200, response.json)
            losses = {item["kind"]: item for item in response.json["losses"]}
            self.assertEqual(losses["shrinkage"]["kg"], 0.75)
            self.assertEqual(losses["mortality"]["kg"], 1.25)
            self.assertEqual(losses["mortality"]["birds"], 1)
        self.assertEqual(self.client.post(cycle + "/losses", json=legacy).status_code, 200)
        self.assertEqual(self.client.get("/api/v1/data").json["actual"]["current_stock"]["book_kg"], 8)
        self.assertEqual(self.client.patch(cycle + "/losses", json={**payload, "mortality_kg": 10}).status_code, 409)
        self.assertEqual(self.client.post(cycle + "/days/complete", json={"day": 1}).status_code, 200)
        self.assertEqual(self.client.patch(cycle + "/losses", json={**payload, "day": 2, "shrinkage_kg": 0}).status_code, 409)
        updated = self.client.patch(cycle + "/losses", json={"day": 2, "shrinkage_kg": 1, "mortality_kg": 2})
        self.assertEqual(updated.status_code, 200, updated.json)
        new_loss = next(row for row in updated.json["losses"] if row["day"] == 2 and row["kind"] == "mortality")
        self.assertEqual(new_loss["kg"], 0.75)
        self.assertIsNone(new_loss["birds"])
        self.assertEqual(self.client.get("/api/v1/data").json["actual"]["current_stock"]["book_kg"], 7)

    def test_history_rename_and_archive_keep_recorded_orders(self):
        cycle = self.create("Siklus untuk riwayat")
        self.assertEqual(self.client.delete(cycle).status_code, 409)
        change = self.client.patch(cycle + "/name", json={"name": "Siklus aktif diperbarui"})
        self.assertEqual(change.status_code, 200, change.json)
        self.assertEqual(change.json["cycle"]["name"], "Siklus aktif diperbarui")
        order = {"id": str(uuid4()), "day": 1, "quantity": 2, "weight": 0.65}
        self.assertEqual(self.client.post(cycle + "/orders", json=order).status_code, 201)
        for day in range(1, 4):
            self.assertEqual(self.client.post(cycle + "/days/complete", json={"day": day}).status_code, 200)
        self.assertEqual(self.client.post(cycle + "/complete").status_code, 200)
        change = self.client.patch(cycle + "/name", json={"name": "Riwayat diperbarui"})
        self.assertEqual(change.status_code, 200, change.json)
        self.assertEqual(change.json["orders"][0]["cycleName"], "Riwayat diperbarui")
        for _ in range(2):
            archived = self.client.delete(cycle)
            self.assertEqual(archived.status_code, 200, archived.json)
            self.assertEqual(archived.json["cycles"], [])
            self.assertEqual(archived.json["sales"], [])
            self.assertEqual(archived.json["orders"], [])
            self.assertEqual(archived.json["reservedCycleNames"], ["Riwayat diperbarui"])
        with operations.transaction() as cursor:
            cursor.execute("SELECT count(*) AS count FROM orders WHERE id=%s", (order["id"],))
            self.assertEqual(cursor.fetchone()["count"], 1)

    def test_rollover_keeps_history_and_waits_for_fresh_cycle_settings(self):
        cycle = self.create("Siklus 1")
        self.assertEqual(self.client.post(cycle + "/rollover").status_code, 409)
        self.assertEqual(self.client.post(cycle + "/orders", json={
            "id": str(uuid4()), "day": 1, "quantity": 2, "weight": 1,
        }).status_code, 201)
        self.assertEqual(self.client.post(cycle + "/losses", json={
            "id": str(uuid4()), "day": 1, "kind": "mortality", "weight": 1, "birds": 1,
        }).status_code, 201)
        for day in range(1, 4):
            self.assertEqual(self.client.post(cycle + "/days/complete", json={"day": day}).status_code, 200)
        self.assertEqual(self.client.post(cycle + "/predictions", json={"day": 3}).status_code, 200)
        response = self.client.post(cycle + "/rollover")
        self.assertEqual(response.status_code, 200, response.json)
        dashboard = response.json
        self.assertIsNone(dashboard["rolloverCycleId"])
        self.assertIsNone(dashboard["cycle"])
        self.assertEqual(dashboard["currentDay"], 0)
        self.assertEqual(dashboard["cycles"][0]["status"], "completed")
        self.assertEqual(self.client.post(cycle + "/rollover").status_code, 409)
        settings = {
            "name": "Siklus 2", "startedAt": "2026-12-18",
            "totalKg": 136.569, "totalBirds": 150, "totalCapital": 2500000,
        }
        new_cycle = self.client.post("/api/v1/cycles", json=settings)
        self.assertEqual(new_cycle.status_code, 201)
        previous_id = int(cycle.rsplit("/", 1)[1])
        new_id = new_cycle.json["id"]
        self.assertNotEqual(new_id, previous_id)
        dashboard = self.client.get("/api/v1/dashboard").json
        self.assertEqual(dashboard["currentDay"], 1)
        for key, value in settings.items():
            self.assertEqual(dashboard["cycle"][key], value)
        for collection in ("orders", "sales", "losses", "predictions"):
            self.assertEqual({item["cycleId"] for item in dashboard[collection]}, {previous_id})
        settings["startedAt"] = "2026-12-19"
        self.assertEqual(self.client.patch(f"/api/v1/cycles/{new_id}", json=settings).status_code, 200)
        reloaded = self.client.get("/api/v1/dashboard").json
        for key, value in settings.items():
            self.assertEqual(reloaded["cycle"][key], value)
        self.assertEqual(reloaded["orders"], dashboard["orders"])
        self.assertEqual(reloaded["predictions"], dashboard["predictions"])
        for number in (3, 4):
            current = f"/api/v1/cycles/{new_id}"
            for day in range(1, 4):
                self.assertEqual(self.client.post(current + "/days/complete", json={"day": day}).status_code, 200)
            closed = self.client.post(current + "/rollover")
            self.assertEqual(closed.status_code, 200)
            self.assertIsNone(closed.json["cycle"])
            self.assertIsNone(closed.json["rolloverCycleId"])
            self.assertEqual(closed.json["currentDay"], 0)
            self.assertEqual(len(closed.json["cycles"]), number - 1)
            settings.update(name=f"Siklus {number}", totalKg=number * 10, totalBirds=number * 11, totalCapital=number * 100000)
            created = self.client.post("/api/v1/cycles", json=settings)
            self.assertEqual(created.status_code, 201)
            self.assertNotEqual(created.json["id"], new_id)
            new_id = created.json["id"]
            persisted = self.client.get("/api/v1/dashboard").json
            self.assertEqual(persisted["currentDay"], 1)
            for key, value in settings.items():
                self.assertEqual(persisted["cycle"][key], value)
            self.assertEqual(persisted["orders"], dashboard["orders"])
            self.assertEqual(persisted["predictions"], dashboard["predictions"])
