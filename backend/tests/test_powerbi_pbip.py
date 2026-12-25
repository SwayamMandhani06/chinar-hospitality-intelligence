"""Structural, semantic, layout, and SQL-contract verification for the Power BI PBIP project."""

import json
import re
from pathlib import Path

from scripts.hospitality.powerbi_pbip import (
    POWERBI_DIR,
    PROJECT_NAME,
    RELATIONSHIPS,
    TABLES_SPEC,
    _parse_dax_measures,
)

ROOT = Path(__file__).resolve().parents[2]
SM_DIR = POWERBI_DIR / f"{PROJECT_NAME}.SemanticModel"
REP_DIR = POWERBI_DIR / f"{PROJECT_NAME}.Report"

REQUIRED_MAIN_PAGES = [
    ("execOverview", "Executive Overview"),
    ("salesRevenue", "Sales and Revenue"),
    ("menuPerformance", "Menu Performance"),
    ("profitability", "Profitability"),
    ("inventoryProcurement", "Inventory and Procurement"),
    ("cateringIntelligence", "Catering Analytics"),
    ("foodWaste", "Food Waste"),
    ("demandForecasting", "Demand Forecasting"),
    ("customerIntelligence", "Customer Intelligence"),
]


def _load_tmdl_symbols() -> tuple[dict[str, set[str]], set[str]]:
    """Parse all table columns and measures directly from SemanticModel/definition/tables/*.tmdl."""
    table_cols: dict[str, set[str]] = {}
    measures: set[str] = set()
    for fp in sorted((SM_DIR / "definition" / "tables").glob("*.tmdl")):
        tname = fp.stem
        cols: set[str] = set()
        for line in fp.read_text(encoding="utf-8").splitlines():
            m_col = re.match(r"^\tcolumn\s+([^\s]+)", line)
            if m_col:
                cols.add(m_col.group(1).strip("'"))
            m_meas = re.match(r"^\tmeasure\s+(.+?)\s*=", line)
            if m_meas:
                measures.add(m_meas.group(1).strip().strip("'"))
        table_cols[tname] = cols
    return table_cols, measures


def _iter_field_refs(obj):
    """Yield ('Column'|'Measure', entity, property) anywhere in a PBIR JSON structure."""
    if isinstance(obj, dict):
        for kind in ("Column", "Measure"):
            if kind in obj and isinstance(obj[kind], dict):
                node = obj[kind]
                expr = node.get("Expression") or {}
                src = expr.get("SourceRef") or {}
                ent = src.get("Entity")
                prop = node.get("Property")
                if ent and prop:
                    yield kind, ent, prop
        for v in obj.values():
            yield from _iter_field_refs(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from _iter_field_refs(item)


def test_pbip_project_and_semantic_model_structure():
    pbip = json.loads((POWERBI_DIR / f"{PROJECT_NAME}.pbip").read_text(encoding="utf-8"))
    assert pbip["version"] == "1.0"
    assert pbip["artifacts"] == [{"report": {"path": f"{PROJECT_NAME}.Report"}}]

    pbism = json.loads((SM_DIR / "definition.pbism").read_text(encoding="utf-8"))
    assert pbism["version"] == "4.2"

    pbir = json.loads((REP_DIR / "definition.pbir").read_text(encoding="utf-8"))
    assert pbir["version"] == "4.0"
    assert pbir["datasetReference"]["byPath"]["path"] == f"../{PROJECT_NAME}.SemanticModel"

    db_tmdl = (SM_DIR / "definition" / "database.tmdl").read_text(encoding="utf-8")
    assert any(f"compatibilityLevel: {lvl}" in db_tmdl for lvl in ("1567", "1606"))

    expr_tmdl = (SM_DIR / "definition" / "expressions.tmdl").read_text(encoding="utf-8")
    for param in (
        "PgHost",
        "PgDatabase",
        "DatasetScope",
        "ConnectionMode",
        "SnapshotFolder",
        "LoadChinarTable",
    ):
        assert f"expression {param}" in expr_tmdl
    assert "PostgreSQL.Database" in expr_tmdl
    assert "Folder.Files" in expr_tmdl
    assert "chinar.dataset_id" in expr_tmdl
    # Private customer tables must never appear in the BI semantic model
    assert "v_bi_dim_customer" not in expr_tmdl
    assert "v_bi_fact_customer_rfm" not in expr_tmdl
    # Multi-line M body in LoadChinarTable must be indented deeper than sibling lineageTag
    assert "\n\t\t(TableName as text) as table =>\n" in expr_tmdl
    assert "\n\t\t        Loaded\n\tlineageTag:" in expr_tmdl

    model_tmdl = (SM_DIR / "definition" / "model.tmdl").read_text(encoding="utf-8")
    assert "culture: en-IN" in model_tmdl
    assert "ref table _Measures" in model_tmdl
    # Regression guard: Microsoft's TmdlSerializer rejects indented `ref table` / `ref expression`
    # inside `model.tmdl` with InvalidLineType (Unexpected line type: ReferenceObject!).
    ref_lines = [ln for ln in model_tmdl.splitlines() if ln.lstrip().startswith("ref ")]
    assert len(ref_lines) >= 1 + len(TABLES_SPEC) + 6
    for ln in ref_lines:
        assert ln.startswith("ref "), f"ref declaration in model.tmdl must start at col 0: {ln!r}"
    for tbl in TABLES_SPEC:
        assert f"\nref table {tbl['name']}" in model_tmdl
    for tmdl_fp in sorted((SM_DIR / "definition").rglob("*.tmdl")):
        raw = tmdl_fp.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"Unexpected UTF-8 BOM in {tmdl_fp}"

    meas_tmdl = (SM_DIR / "definition" / "tables" / "_Measures.tmdl").read_text(encoding="utf-8")
    assert "\n\tmeasure 'Revenue Growth MoM %' =\n\t\t\tVAR " in meas_tmdl
    assert "\n\t\tformatString: " in meas_tmdl


def test_tmdl_matches_sql_views_and_relationships():
    sql_text = (
        ROOT / "backend" / "alembic" / "versions" / "0007_bi_reporting_views.sql"
    ).read_text(encoding="utf-8")
    table_cols, measures = _load_tmdl_symbols()

    for tbl in TABLES_SPEC:
        assert f"CREATE VIEW {tbl['name']} WITH (security_invoker = true)" in sql_text
        expected_cols = {c[0] for c in tbl["cols"]}
        assert table_cols[tbl["name"]] == expected_cols

    expected_measures = {m[0] for m in _parse_dax_measures()}
    assert expected_measures <= measures
    assert len(expected_measures) >= 50

    rel_text = (SM_DIR / "definition" / "relationships.tmdl").read_text(encoding="utf-8")
    assert rel_text.count("relationship ") >= len(RELATIONSHIPS)
    for _, src, dst, _ in RELATIONSHIPS:
        s_tbl, s_col = src.split(".")
        d_tbl, d_col = dst.split(".")
        assert s_col in table_cols[s_tbl]
        assert d_col in table_cols[d_tbl]
        assert f"fromColumn: {src}" in rel_text
        assert f"toColumn: {dst}" in rel_text


def test_pbir_9_pages_theme_bindings_and_no_overlaps():
    rep_json = json.loads((REP_DIR / "definition" / "report.json").read_text(encoding="utf-8"))
    assert rep_json["themeCollection"]["customTheme"]["name"] == "Chinar_Theme.json"
    theme_file = REP_DIR / "StaticResources" / "RegisteredResources" / "Chinar_Theme.json"
    assert theme_file.is_file()
    theme_data = json.loads(theme_file.read_text(encoding="utf-8"))
    assert theme_data["background"] == "#F5F1E8"
    assert theme_data["tableAccent"] == "#702B3B"

    pages_meta = json.loads(
        (REP_DIR / "definition" / "pages" / "pages.json").read_text(encoding="utf-8")
    )
    order = pages_meta["pageOrder"]
    for pid, _ in REQUIRED_MAIN_PAGES:
        assert pid in order
    assert "dishDrillthrough" in order
    assert "tooltipSummary" in order

    table_cols, measures = _load_tmdl_symbols()

    for pid, title in REQUIRED_MAIN_PAGES:
        pg = json.loads(
            (REP_DIR / "definition" / "pages" / pid / "page.json").read_text(encoding="utf-8")
        )
        assert pg["displayName"] == title
        assert pg["width"] == 1280 and pg["height"] == 720
        assert pg.get("visibility", "AlwaysVisible") == "AlwaysVisible"

        visuals = [
            json.loads(vp.read_text(encoding="utf-8"))
            for vp in sorted(
                (REP_DIR / "definition" / "pages" / pid / "visuals").rglob("visual.json")
            )
        ]
        assert len(visuals) >= 10
        types = {v["visual"]["visualType"] for v in visuals}
        assert {"textbox", "slicer", "card", "tableEx", "pageNavigator"}.issubset(types)

        # Ensure simulated-data disclosure textbox is present
        assert any(
            "Simulated academic business dataset"
            in json.dumps(v["visual"].get("objects", {}), ensure_ascii=False)
            for v in visuals
            if v["visual"]["visualType"] == "textbox"
        )

        # Verify every visual bounding box fits canvas cleanly and has zero overlaps
        boxes = []
        for v in visuals:
            pos = v["position"]
            x, y, w, h = pos["x"], pos["y"], pos["width"], pos["height"]
            assert 0 <= x and x + w <= pg["width"], (pid, v["name"], pos)
            assert 0 <= y and y + h <= pg["height"], (pid, v["name"], pos)
            boxes.append((v["name"], x, y, x + w, y + h))
            for kind, ent, prop in _iter_field_refs(v):
                if kind == "Column":
                    assert prop in table_cols[ent], (pid, v["name"], ent, prop)
                else:
                    assert ent == "_Measures" and prop in measures, (pid, v["name"], ent, prop)

        for i in range(len(boxes)):
            n1, x1a, y1a, x1b, y1b = boxes[i]
            for j in range(i + 1, len(boxes)):
                n2, x2a, y2a, x2b, y2b = boxes[j]
                overlap_x = min(x1b, x2b) - max(x1a, x2a)
                overlap_y = min(y1b, y2b) - max(y1a, y2a)
                assert not (overlap_x > 0 and overlap_y > 0), (
                    f"Overlapping visuals on {pid}: {n1} vs {n2}"
                )

    # Verify Drillthrough & Tooltip pages
    drill = json.loads(
        (REP_DIR / "definition" / "pages" / "dishDrillthrough" / "page.json").read_text(
            encoding="utf-8"
        )
    )
    assert drill["type"] == "Drillthrough" and drill["visibility"] == "HiddenInViewMode"
    for kind, ent, prop in _iter_field_refs(drill):
        if kind == "Column":
            assert prop in table_cols[ent]

    tooltip = json.loads(
        (REP_DIR / "definition" / "pages" / "tooltipSummary" / "page.json").read_text(
            encoding="utf-8"
        )
    )
    assert tooltip["type"] == "Tooltip" and tooltip["visibility"] == "HiddenInViewMode"
