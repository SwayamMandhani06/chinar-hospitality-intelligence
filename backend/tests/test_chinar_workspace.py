"""Tests for the 1-year Chinar dataset, operational writes, workbook export, and imports."""

import io
import json
from decimal import Decimal
from uuid import uuid4

import pytest
from disposable import disposable, disposable_work
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from scripts.hospitality.chinar_menu import DISHES_SPEC, build_catalogue
from scripts.hospitality.chinar_simulate import ChinarConfig
from scripts.hospitality.chinar_validate import validate_chinar
from scripts.hospitality.files import DATA
from test_api import config
from test_resources import AUTH, TOKEN

from alembic import command
from app.etl import pipeline, source, storage
from app.main import create_app
from app.workspace import safe_excel_text


def test_chinar_menu_and_excel_safety():
    categories, ingredients, dishes = build_catalogue()
    assert len(categories) == 6
    assert len(ingredients) == 46
    assert len(dishes) == 28
    verified = [d for d in dishes.values() if d["provenance"] == "verified_dinein"]
    assert len(verified) == 10
    assert dishes[1]["name"] == "Mutton Seekh Kebabs" and dishes[1]["price_paise"] == 55000
    assert dishes[10]["name"] == "Nadroo Monj" and dishes[10]["price_paise"] == 45000
    assert len(DISHES_SPEC) == 28
    assert safe_excel_text("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert safe_excel_text("+1+1") == "'+1+1"
    assert safe_excel_text("Chinar Kitchen") == "Chinar Kitchen"
    with pytest.raises(ValueError, match="Invalid Chinar"):
        ChinarConfig(profile="other")


def test_generated_chinar_dataset_reconciles():
    chinar_dir = DATA / "generated" / "chinar"
    if not (chinar_dir / "manifest.json").exists():
        pytest.skip("Generated Chinar dataset not present locally")
    report = validate_chinar(chinar_dir)
    assert report["ok"] is True, report["critical"]
    manifest = json.loads((chinar_dir / "manifest.json").read_text(encoding="utf8"))
    assert manifest["date_coverage"] == ["2025-12-01", "2026-11-30"]


@pytest.mark.integration
def test_chinar_operational_writes_export_and_import(tmp_path):
    import hashlib

    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        runtime = engines["runtime"]
        work = disposable_work(tmp_path)
        storage.register(engines["owner"], work, runtime.url.username)
        assert pipeline.run(runtime, work)["status"] == "committed"

        app = create_app(
            config(
                app_env="development",
                operator_sha256=hashlib.sha256(TOKEN.encode()).hexdigest(),
                operator_releases=[source.WORK],
            ),
            lambda _: runtime,
        )
        base = f"/api/v1/datasets/{work.scope}"
        rev = 1
        day = "2024-01-28"
        with TestClient(app, headers=AUTH) as client:
            # 1. Add customer
            c_res = client.post(
                f"{base}/customers",
                headers={"Idempotency-Key": uuid4().hex},
                json={"expected_revision": rev, "business_date": day, "pseudonym": "C-NEW-01"},
            )
            assert c_res.status_code == 200
            rev += 1
            cust_id = c_res.json()["affected"]["customer"][0]

            # 2. Record atomic sales order with automatic FIFO inventory deduction
            before_stock = Decimal(
                client.get(f"{base}/inventory", params={"ingredient_id": 1}).json()["items"][0][
                    "closing"
                ]
            )
            sale_res = client.post(
                f"{base}/orders/record",
                headers={"Idempotency-Key": uuid4().hex},
                json={
                    "expected_revision": rev,
                    "business_date": day,
                    "outlet_id": 1,
                    "customer_id": cust_id,
                    "channel": "dine_in",
                    "payment_method": "upi",
                    "discount": "10",
                    "lines": [{"dish_id": 1, "qty": 2}],
                },
            )
            assert sale_res.status_code == 200, sale_res.text
            rev += 1
            after_stock = Decimal(
                client.get(f"{base}/inventory", params={"ingredient_id": 1}).json()["items"][0][
                    "closing"
                ]
            )
            assert after_stock < before_stock

            # 3. Add a new menu item with recipe
            dish_res = client.post(
                f"{base}/dishes",
                headers={"Idempotency-Key": uuid4().hex},
                json={
                    "expected_revision": rev,
                    "business_date": day,
                    "name": "Kashmiri Kahwa Special",
                    "category_id": 1,
                    "unit_price": "180.00",
                    "yield_portions": 1,
                    "parts": [{"ingredient_id": 1, "unit_id": 1, "input_qty": "10"}],
                },
            )
            assert dish_res.status_code == 200
            rev += 1

            # 4. Import expenses CSV: reject formula injection, then commit valid rows
            bad_csv = "outlet_id,incurred_on,kind,amount\n1,2024-01-28,utilities,=CMD()\n"
            bad_imp = client.post(
                f"{base}/imports/expenses?commit=true",
                headers={"Idempotency-Key": uuid4().hex, "Content-Type": "text/csv"},
                content=bad_csv,
            )
            assert bad_imp.status_code == 200
            assert bad_imp.json()["committed"] is False and bad_imp.json()["rejected"] == 1

            good_csv = "outlet_id,incurred_on,kind,amount\n1,2024-01-28,utilities,1250.50\n"
            good_imp = client.post(
                f"{base}/imports/expenses?commit=true",
                headers={"Idempotency-Key": uuid4().hex, "Content-Type": "text/csv"},
                content=good_csv,
            )
            assert good_imp.status_code == 200
            assert good_imp.json()["committed"] is True
            rev += 1
            assert good_imp.json()["revision"] == rev

            # 5. Activity log reflects recent operations
            act = client.get(f"{base}/activity")
            assert act.status_code == 200
            ops = [item["operation"] for item in act.json()["items"]]
            assert "record_sale" in ops and "import_expenses" in ops

            # 6. Export live workbook and verify contents parse with openpyxl
            exp = client.get(f"{base}/export/workbook")
            assert exp.status_code == 200
            assert "spreadsheetml" in exp.headers["content-type"]
            wb = load_workbook(io.BytesIO(exp.content), read_only=True)
            assert "Reconciliation_Summary" in wb.sheetnames
            assert "Sales_Orders" in wb.sheetnames
            wb.close()
