"""Only generated or deliberately minimal examples. No third-party rows."""

import csv
import json
from zipfile import ZipFile

import pytest
from scripts.hospitality.schema import Config
from scripts.hospitality.simulate import generate
from scripts.hospitality.validate import Invalid

from app.etl import cli, public
from app.etl.source import records, release
from app.etl.template import FIELDS, inspect_template

GOOD = ["2024-01-01", *map(str, range(7))]


def write_csv(tmp_path, rows):
    path = tmp_path / "s.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        csv.writer(stream).writerows(rows)
    return path


def write_book(tmp_path, formula="", part=None):
    path = tmp_path / "sample.xlsx"
    xml = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with ZipFile(path, "w") as book:
        book.writestr("[Content_Types].xml", "<Types/>")
        book.writestr("_rels/.rels", "<Relationships/>")
        book.writestr(
            "xl/_rels/workbook.xml.rels",
            '<Relationships><Relationship Id="rId1" '
            'Target="worksheets/sheet1.xml"/></Relationships>',
        )
        book.writestr(
            "xl/workbook.xml",
            f'<workbook xmlns="{xml}" xmlns:r="{rel}"><sheets>'
            '<sheet name="Demand" r:id="rId1"/></sheets></workbook>',
        )
        rows = ""
        for n, values in enumerate([FIELDS, GOOD], 1):
            cells = "".join(
                f'<c r="{chr(65 + i)}{n}" t="inlineStr">{formula}<is><t>{v}</t></is></c>'
                for i, v in enumerate(values)
            )
            rows += f'<row r="{n}">{cells}</row>'
        book.writestr(
            "xl/worksheets/sheet1.xml",
            f'<worksheet xmlns="{xml}"><sheetData>{rows}</sheetData></worksheet>',
        )
        if part:
            book.writestr(part, "<x/>")
    return path


def test_format_equivalence(tmp_path):
    first = inspect_template(write_csv(tmp_path, [FIELDS[::-1], GOOD[::-1]]))
    assert first == inspect_template(write_book(tmp_path))
    assert first["normalized_servings"] == 21


@pytest.mark.parametrize(
    "part",
    [
        "../escape",
        "xl/vbaProject.bin",
        "xl/embeddings/archive.zip",
        "xl/externalLinks/externalLink1.xml",
        "xl/worksheets/sheet2.xml",
    ],
)
def test_unsafe_workbook(tmp_path, part):
    with pytest.raises(Invalid):
        inspect_template(write_book(tmp_path, part=part))


def test_formula(tmp_path):
    with pytest.raises(Invalid):
        inspect_template(write_book(tmp_path, "<f>1+1</f>"))


@pytest.mark.parametrize("header", [["x"], ["date", "date"], [], ["date", *FIELDS[2:]]])
def test_bad_headers(tmp_path, header):
    with pytest.raises(Invalid):
        inspect_template(write_csv(tmp_path, [header, GOOD]))


@pytest.mark.parametrize("value", ["-1", "1.2", "1e9", "", "NaN", "1" * 19, "=2"])
def test_counts(value):
    with pytest.raises(Invalid):
        public.count(value)


@pytest.mark.parametrize("value", ["1.0000001", "1e8", "NaN", "", "1" * 15])
def test_precision(value):
    with pytest.raises(Invalid):
        public.number(value)


def test_rejection_summary_and_duplicate(tmp_path, capsys):
    file = write_csv(
        tmp_path, [FIELDS, GOOD, GOOD, [*GOOD[:-1], "99"], ["2024-02-30", "secret", *GOOD[2:]]]
    )
    assert cli.main(["template", str(file)]) == 1
    out = capsys.readouterr().out
    assert "secret" not in out
    summary = json.loads(out)
    assert summary["rejected"] == 2 and summary["duplicates"] == 1 and summary["accepted"] == 1
    assert summary["problems"] == {
        "invalid_date": 1,
        "invalid_count": 1,
        "conflicting_observation": 1,
    }


def test_invalid_format_and_encoding(tmp_path):
    path = tmp_path / "unsafe.xls"
    path.write_bytes(b"\xff")
    assert cli.main(["template", str(path)]) == 1
    with pytest.raises(UnicodeDecodeError):
        list(records(path.rename(tmp_path / "unsafe.csv"), FIELDS))


def test_public_item_policy():
    row = {"Count": "2", "Price": "1.50", "Sales_Total": "3"}
    outcome, flags = public.classify_item(row, True, True, True)
    assert outcome == "accepted" and flags[0][0] == "possible_repeat"
    for menu, receipt in ((False, True), (True, False)):
        assert public.classify_item(row, menu, receipt, False)[0] == "quarantined"
    assert public.classify_item(dict(row, Price="-1"), True, True, False)[0] == "quarantined"


def test_observation_duplicates_and_zero():
    seen = {}
    data = dict.fromkeys(FIELDS[1:], "0")
    assert public.observation("day", data, seen) == (0,) * 7
    assert public.observation("day", data, seen) is None
    with pytest.raises(Invalid):
        public.observation("day", dict(data, STEAK="1"), seen)


@pytest.mark.parametrize(
    "defect", ["missing", "checksum", "version", "license", "count", "duplicate", "size"]
)
def test_integrity(tmp_path, defect):
    root = tmp_path / "small"
    generate(Config(), root)
    path = root / "manifest.json"
    doc = json.loads(path.read_text())
    csv_path = root / "unit.csv"
    if defect == "missing":
        csv_path.unlink()
    elif defect == "checksum":
        csv_path.write_bytes(csv_path.read_bytes().replace(b"mL", b"ml"))
    elif defect == "size":
        csv_path.write_bytes(b"")
    elif defect == "duplicate":
        (root / "again.csv").write_bytes(csv_path.read_bytes())
    else:
        if defect == "count":
            doc["files"]["unit.csv"]["rows"] += 1
        else:
            doc[defect] = "changed"
        path.write_text(json.dumps(doc))
    with pytest.raises(Invalid):
        release("B-small", root).verify()


def test_preview_only(tmp_path, monkeypatch, capsys):
    root = tmp_path / "small"
    generate(Config(), root)
    capsys.readouterr()
    monkeypatch.setattr(cli, "open_engine", lambda _: pytest.fail("database touched"))
    assert cli.main(["preview", "B-small", "--root", str(root)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["read"] == result["outcomes"]["accepted"]
    assert result["mapped"]["purchase_line"] == result["files"]["purchase.csv"]
    assert result["controls"]["totals"]["gross"] > 0
    with pytest.raises(SystemExit) as exc:
        cli.main(["import", "unknown"])
    assert exc.value.code == 2
