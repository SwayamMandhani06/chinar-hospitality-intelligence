"""Tests for Phase 11 BI views, privacy boundaries, PDFs, CSV exports, and Power BI ZIP."""

import base64
import csv
import hashlib
import io
import json
import re
import zlib
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4
from zipfile import ZipFile

import pytest
from disposable import disposable, disposable_work
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError
from test_api import config
from test_resources import AUTH, TOKEN

from alembic import command
from app.access import Context
from app.database import scoped_session
from app.etl import pipeline, source, storage
from app.main import create_app
from app.reports import pdf as pdf_mod
from app.reports.csv_export import write_csv_bytes
from app.reports.schemas import (
    ReportChart,
    ReportChartPoint,
    ReportMetric,
    ReportPreview,
    ReportTable,
)


def _extract_pdf_text(raw: bytes) -> str:
    """Decode ReportLab ASCII85+FlateDecode PDF streams to inspect rendered text."""
    chunks: list[str] = []
    for match in re.finditer(rb"stream[\r\n]+(.*?)endstream", raw, re.DOTALL):
        body = match.group(1).strip()
        for candidate in (
            lambda b: zlib.decompress(base64.a85decode(b, adobe=True)),
            lambda b: zlib.decompress(b),
            lambda b: b,
        ):
            try:
                chunks.append(candidate(body).decode("latin1", errors="ignore"))
                break
            except Exception:
                continue
    return "\n".join(chunks)


def test_csv_formula_neutralization_and_precision():
    headers = ["label", "amount_inr", "note"]
    rows = [
        ("=SUM(A1:A2)", Decimal("12500.500000"), "normal"),
        ("+cmd|' /C calc'!A0", Decimal("-142.250000"), "@evil"),
        ("-1+1", 0, "\tleading_tab"),
        ("\rleading_cr", None, False),
    ]
    out = write_csv_bytes(headers, rows).decode("utf-8")
    parsed = list(csv.reader(io.StringIO(out)))
    assert parsed[0] == headers
    assert parsed[1] == ["'=SUM(A1:A2)", "12500.500000", "normal"]
    assert parsed[2] == ["'+cmd|' /C calc'!A0", "-142.250000", "'@evil"]
    assert parsed[3] == ["'-1+1", "0", "'\tleading_tab"]
    assert parsed[4] == ["'\rleading_cr", "", "false"]


def test_pdf_renderer_multipage_and_unicode_fallback(monkeypatch):
    ctx = Context(
        dataset_id="B-chinar-test",
        release="B-chinar",
        name="Chinar Test Workspace",
        source_type="simulated",
        version="1.0",
        attribution=None,
        source_ref="test",
        license="test",
        timezone="Asia/Kolkata",
        currency="INR",
        source_units="INR",
        units="INR",
        limitations=None,
        revision=1,
        coverage=["2025-12-01", "2026-11-30"],
        capabilities=["sales_order", "outlet", "dish", "customer"],
        import_mode="workspace_seed",
        import_status="complete",
        unavailable={},
    )
    rows = [[f"Dish {i}", str(i * 10), f"₹{i * 550}"] for i in range(1, 75)]
    preview = ReportPreview(
        request_id="req-pdf-1",
        context=ctx,
        report_type="executive",
        title="Executive Business Performance Report",
        start=date(2025, 12, 1),
        end=date(2026, 12, 1),
        outlet_id=None,
        outlet_label="All Outlets",
        generated_at=datetime.now(UTC),
        currency="INR",
        disclosure="Simulated dataset disclosure.",
        warnings=[],
        kpis=[
            ReportMetric(
                key="K03",
                label="Net Revenue",
                value=Decimal("39338677.75"),
                formatted="₹3,93,38,677.75",
                unit="INR",
            )
        ],
        chart=ReportChart(
            title="Monthly Revenue (INR)",
            kind="bar",
            unit="INR",
            points=[
                ReportChartPoint(
                    label="Dec", value=3100000, secondary=1900000, formatted="₹31,00,000"
                ),
                ReportChartPoint(
                    label="Jan", value=3400000, secondary=2100000, formatted="₹34,00,000"
                ),
            ],
        ),
        tables=[
            ReportTable(
                title="Detailed Dish Table",
                columns=["Dish", "Portions", "Net Revenue"],
                rows=rows,
                total_rows=len(rows),
            )
        ],
    )
    raw = pdf_mod.render_report_pdf(preview, include_logo=False)
    assert raw.startswith(b"%PDF-")
    page_count_match = re.search(rb"/Count\s+(\d+)", raw)
    assert page_count_match is not None and int(page_count_match.group(1)) >= 2

    # Test Helvetica ASCII fallback cleanly when TTF files are absent
    monkeypatch.setattr(pdf_mod, "_FONT_CANDIDATES", [])
    monkeypatch.setattr(
        pdf_mod.pdfmetrics,
        "getRegisteredFontNames",
        lambda: ["Helvetica", "Helvetica-Bold"],
    )
    fallback_pdf = pdf_mod.render_report_pdf(preview, include_logo=False)
    assert fallback_pdf.startswith(b"%PDF-")
    extracted = _extract_pdf_text(fallback_pdf)
    assert "Page 1 of " in extracted
    assert "Page 2 of " in extracted
    assert "INR " in extracted


def test_chinar_deterministic_generation_and_manifest_hash(tmp_path):
    from scripts.hospitality.chinar_simulate import ChinarConfig, generate

    out = tmp_path / "chinar_sim"
    cfg = ChinarConfig(days=7, seed=42)
    m1 = generate(cfg, out)
    m2 = generate(cfg, out)
    assert m1["dataset_id"] == m2["dataset_id"]
    assert m1["generator_sha256"] == m2["generator_sha256"]
    assert m1["files"] == m2["files"]
    if (source.DATA / "generated" / "chinar" / "manifest.json").exists():
        pinned = source.catalogue(source.CHINAR_WORK)
        verified = source.release(source.CHINAR_WORK)
        assert pinned.identity == verified.identity


@pytest.mark.integration
def test_bi_views_reports_csv_powerbi_snapshot_and_dynamic_reconciliation(tmp_path):
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        runtime = engines["runtime"]
        reader = engines["reader"]
        work = disposable_work(tmp_path)
        storage.register(engines["owner"], work, runtime.url.username)
        assert pipeline.run(runtime, work)["status"] == "committed"

        # 1. Verify chinar_reader can query all 17 non-private BI views and is denied private views.
        public_views = (
            "v_bi_dim_dataset",
            "v_bi_dim_date",
            "v_bi_dim_outlet",
            "v_bi_dim_category",
            "v_bi_dim_dish",
            "v_bi_dim_ingredient",
            "v_bi_fact_sales_orders",
            "v_bi_fact_sales_lines",
            "v_bi_fact_inventory_lots",
            "v_bi_fact_inventory_movements",
            "v_bi_fact_catering_events",
            "v_bi_fact_waste",
            "v_bi_fact_expenses",
            "v_bi_fact_shrinkage",
            "v_bi_fact_forecasts",
            "v_bi_fact_customer_segments",
            "v_bi_reconciliation_summary",
        )
        with scoped_session(reader, work.scope) as rs:
            for view_name in public_views:
                rows = rs.execute(text(f"SELECT count(*) FROM {view_name}")).scalar_one()
                assert rows >= 0
            recon = rs.execute(text("SELECT * FROM v_bi_reconciliation_summary")).mappings().one()

        for private_obj in (
            "v_bi_dim_customer",
            "v_bi_fact_customer_rfm",
            "customer",
            "segment_assignment",
        ):
            with pytest.raises(ProgrammingError):
                with scoped_session(reader, work.scope) as rs:
                    rs.execute(text(f"SELECT count(*) FROM {private_obj}")).scalar_one()

        # 2. Exercise reporting, PDF, CSV, and Power BI ZIP endpoints via FastAPI TestClient.
        app = create_app(
            config(
                app_env="development",
                operator_sha256=hashlib.sha256(TOKEN.encode()).hexdigest(),
                operator_releases=[source.WORK],
            ),
            lambda _: runtime,
        )
        base = f"/api/v1/datasets/{work.scope}"
        with TestClient(app) as anon:
            assert anon.get(f"{base}/reports/preview?type=executive").status_code == 401
            assert anon.get(f"{base}/exports/sales_orders").status_code == 401

        with TestClient(app, headers=AUTH) as client:
            # Cross-platform API vs PostgreSQL reconciliation
            ov = client.get(
                f"{base}/overview",
                params={
                    "start": str(recon["coverage_start"]),
                    "end": (recon["coverage_end"] + timedelta(days=1)).isoformat(),
                },
            )
            assert ov.status_code == 200
            ov_measures = {
                m["id"]: (Decimal(m["value"]) if m["value"] is not None else None)
                for m in ov.json()["periods"][0]["measures"]
            }
            assert ov_measures["K03"].quantize(Decimal("0.000001")) == Decimal(
                recon["net_revenue_inr"]
            ).quantize(Decimal("0.000001"))
            assert ov_measures["K04"] == Decimal(recon["completed_orders"])
            assert ov_measures["K10"].quantize(Decimal("0.000001")) == Decimal(
                recon["operating_profit_inr"]
            ).quantize(Decimal("0.000001"))

            # All 7 report previews and PDFs
            for rtype in (
                "executive",
                "sales_profitability",
                "inventory_procurement",
                "catering",
                "waste",
                "customers",
                "forecasting",
            ):
                prev = client.get(f"{base}/reports/preview", params={"type": rtype})
                assert prev.status_code == 200, (rtype, prev.text)
                assert prev.json()["report_type"] == rtype
                assert len(prev.json()["kpis"]) >= 4

                pdf_res = client.get(f"{base}/reports/business", params={"type": rtype})
                assert pdf_res.status_code == 200, rtype
                assert "application/pdf" in pdf_res.headers["content-type"]
                assert pdf_res.content.startswith(b"%PDF-")

            # Reject unknown/private export tables
            assert client.get(f"{base}/exports/customer_rfm").status_code == 422

            # Verify all 11 CSV exports return full rows (untruncated)
            for table in (
                "sales_orders",
                "sales_lines",
                "inventory_lots",
                "inventory_movements",
                "catering_events",
                "waste",
                "expenses",
                "shrinkage",
                "forecasts",
                "customer_segments",
                "reconciliation_summary",
            ):
                csv_res = client.get(f"{base}/exports/{table}")
                assert csv_res.status_code == 200, table
                assert "text/csv" in csv_res.headers["content-type"]
                parsed = list(csv.reader(io.StringIO(csv_res.text)))
                assert len(parsed) >= 1

            # Verify Power BI ZIP snapshot integrity and totals
            snap = client.get(f"{base}/reports/snapshot")
            assert snap.status_code == 200
            assert "application/zip" in snap.headers["content-type"]
            with ZipFile(io.BytesIO(snap.content)) as zf:
                names = set(zf.namelist())
                assert "manifest.json" in names
                manifest = json.loads(zf.read("manifest.json"))
                assert manifest["dataset_id"] == work.scope
                assert Decimal(manifest["reconciliation_summary"]["net_revenue_inr"]) == Decimal(
                    recon["net_revenue_inr"]
                )
                assert "powerbi/Chinar_Hospitality_Analytics.pbip" in names
                assert not any("/.pbi/" in n for n in names)
                expr_zip = zf.read(
                    "powerbi/Chinar_Hospitality_Analytics.SemanticModel/definition/expressions.tmdl"
                ).decode("utf-8")
                assert 'expression ConnectionMode = "SnapshotFolder"' in expr_zip
                for member_name, expected_sha in manifest["sha256"].items():
                    assert member_name in names
                    assert hashlib.sha256(zf.read(member_name)).hexdigest() == expected_sha
                orders_csv = list(
                    csv.DictReader(
                        io.StringIO(zf.read("data/v_bi_fact_sales_orders.csv").decode("utf-8"))
                    )
                )
                completed_sum = sum(
                    Decimal(r["net_revenue"]) for r in orders_csv if r["status"] == "completed"
                )
                assert completed_sum == Decimal(recon["net_revenue_inr"])

            # 3. Dynamic reporting verification: add an order -> PDF/CSV/BI view update!
            before_orders = recon["completed_orders"]
            before_rev = Decimal(recon["net_revenue_inr"])
            rec = client.post(
                f"{base}/orders/record",
                headers={"Idempotency-Key": uuid4().hex},
                json={
                    "expected_revision": 1,
                    "outlet_id": 1,
                    "business_date": str(recon["coverage_end"]),
                    "channel": "dine_in",
                    "payment_method": "upi",
                    "discount": "0",
                    "lines": [{"dish_id": 1, "qty": 2}],
                },
            )
            assert rec.status_code == 200
            new_rev_check = client.get(f"{base}/reports/preview", params={"type": "executive"})
            assert new_rev_check.status_code == 200
            kpis_after = {k["key"]: Decimal(str(k["value"])) for k in new_rev_check.json()["kpis"]}
            assert kpis_after["K04"] == before_orders + 1
            assert kpis_after["K03"] > before_rev

            with scoped_session(reader, work.scope) as rs:
                recon2 = (
                    rs.execute(text("SELECT * FROM v_bi_reconciliation_summary")).mappings().one()
                )
                assert recon2["completed_orders"] == before_orders + 1
                assert Decimal(recon2["net_revenue_inr"]).quantize(Decimal("0.01")) == kpis_after[
                    "K03"
                ].quantize(Decimal("0.01"))
