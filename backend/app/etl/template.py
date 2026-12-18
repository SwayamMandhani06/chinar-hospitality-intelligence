"""Narrow, read-only interchange format for a future authorized demand series."""

from collections import Counter
from datetime import date
from time import monotonic
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from defusedxml.ElementTree import fromstring
from scripts.hospitality.profile import PRODUCTS
from scripts.hospitality.validate import Invalid, require

from .public import count
from .source import records

FIELDS = ("date", *PRODUCTS)
ALLOWED = {
    "[Content_Types].xml",
    "_rels/.rels",
    "docProps/core.xml",
    "docProps/app.xml",
    "xl/styles.xml",
    "xl/theme/theme1.xml",
    "xl/workbook.xml",
    "xl/_rels/workbook.xml.rels",
    "xl/sharedStrings.xml",
    "xl/worksheets/sheet1.xml",
}
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def workbook(path, deadline):
    with ZipFile(path) as book:
        files = book.infolist()
        names = {x.filename for x in files}
        require(
            len(names) == len(files)
            and names <= ALLOWED
            and {
                "[Content_Types].xml",
                "xl/workbook.xml",
                "xl/worksheets/sheet1.xml",
                "xl/_rels/workbook.xml.rels",
                "_rels/.rels",
            }
            <= names,
            "unsupported workbook parts",
        )
        require(sum(x.file_size for x in files) <= 8_000_000, "expanded workbook limit")
        parts = {}
        for member in files:
            require(
                member.compress_type in (ZIP_STORED, ZIP_DEFLATED)
                and not member.flag_bits & 1
                and monotonic() < deadline,
                "unsafe archive",
            )
            xml = fromstring(book.read(member), forbid_dtd=True)
            for node in xml.iter():
                tag = node.tag.split("}")[-1]
                require(
                    tag not in {"f", "definedName", "hyperlink", "externalReferences", "oleObject"}
                    and node.get("TargetMode", "Internal") == "Internal"
                    and ":" not in node.get("Target", "")
                    and ".." not in node.get("Target", "")
                    and "macro" not in node.get("ContentType", "").lower(),
                    "active workbook content",
                )
            parts[member.filename] = xml
    sheets = parts["xl/workbook.xml"].findall(f"{NS}sheets/{NS}sheet")
    require(
        len(sheets) == 1
        and sheets[0].get("name") == "Demand"
        and sheets[0].get("state", "visible") == "visible",
        "expected one visible Demand sheet",
    )
    sheet_id = sheets[0].get(
        "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    )
    require(
        sheet_id
        and [
            r.get("Target") for r in parts["xl/_rels/workbook.xml.rels"] if r.get("Id") == sheet_id
        ]
        in (["/xl/worksheets/sheet1.xml"], ["worksheets/sheet1.xml"]),
        "sheet relationship",
    )
    shared = ["".join(x.itertext()) for x in parts.get("xl/sharedStrings.xml", [])]
    sheet = parts["xl/worksheets/sheet1.xml"]
    for i, row in enumerate(sheet.findall(f"{NS}sheetData/{NS}row"), 1):
        require(
            row.get("r") == str(i)
            and len(row) == len(FIELDS)
            and row.get("hidden", "0") == "0"
            and monotonic() < deadline,
            "row structure or timeout",
        )
        values = []
        for j, cell in enumerate(row):
            require(cell.tag == NS + "c" and cell.get("r") == f"{chr(65 + j)}{i}", "cell address")
            kind = cell.get("t", "n")
            require(kind in {"n", "s", "inlineStr"}, "unsupported cell")
            value = cell.findtext(NS + "v", "")
            if kind == "inlineStr":
                value = "".join(cell.itertext())
            if kind == "s":
                index = count(value)
                require(index < len(shared), "shared string index")
                value = shared[index]
            values.append(value)
        if i == 1:
            require(
                len(set(values)) == len(FIELDS) and set(values) == set(FIELDS), "invalid header"
            )
            header = values
        else:
            yield i, dict(zip(header, values, strict=True))


def read_template(path):
    require(
        path.is_file() and not path.is_symlink() and path.stat().st_size <= 2_000_000,
        "missing or large template",
    )
    deadline = monotonic() + 15
    suffix = path.suffix.lower()
    require(suffix in (".csv", ".xlsx"), "expected CSV or XLSX")
    rows = workbook(path, deadline) if suffix == ".xlsx" else records(path, FIELDS)
    seen = {}
    issues = Counter()
    examples = []
    duplicate = invalid = total = 0
    for n, row in rows:
        require(n <= 10001 and monotonic() < deadline, "template size or time limit")
        total += 1
        errors = []
        try:
            day = date.fromisoformat(row["date"])
            require(day.isoformat() == row["date"], "date")
        except ValueError:
            errors.append(("date", "invalid_date"))
        values = []
        for field in PRODUCTS:
            try:
                values.append(count(row[field]))
            except Invalid:
                errors.append((field, "invalid_count"))
        if not errors:
            if day not in seen:
                seen[day] = values
            elif seen[day] == values:
                duplicate += 1
            else:
                errors.append(("date", "conflicting_observation"))
        invalid += bool(errors)
        for field, code in errors:
            issues[code] += 1
            if len(examples) < 20:
                examples.append(dict(row=n, field=field, code=code))
    require(total > 0, "empty template")
    return seen, dict(
        read=total,
        accepted=len(seen),
        duplicates=duplicate,
        rejected=invalid,
        problems=dict(issues),
        examples=examples,
        preview_only=True,
        normalized_servings=sum(map(sum, seen.values())),
    )


def inspect_template(path):
    return read_template(path)[1]
