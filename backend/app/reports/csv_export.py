"""RFC 4180 analytical CSV encoding with OWASP formula-injection neutralization."""

import csv
import io
from collections.abc import Iterable, Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from ..workspace import safe_excel_text

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _format_csv_value(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    text = str(value)
    return "'" + text if text and text[0] in _FORMULA_PREFIXES else text


def write_csv_bytes(headers: Sequence[str], rows: Iterable[Sequence[Any]]) -> bytes:
    """Serialize headers and rows into UTF-8 CSV bytes safe against formula injection."""
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow([safe_excel_text(str(h)) for h in headers])
    fmt = _format_csv_value
    writer.writerows([[fmt(cell) for cell in row] for row in rows])
    return buf.getvalue().encode("utf-8")
