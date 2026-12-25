"""RFC 4180 analytical CSV encoding with OWASP formula-injection neutralization."""

import csv
import io
from collections.abc import Iterable, Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from ..workspace import safe_excel_text


def _format_csv_value(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        # Preserve exact PostgreSQL numeric precision without scientific notation.
        normalized = format(value, "f")
        return normalized
    if isinstance(value, (int, float)):
        return value
    return safe_excel_text(str(value))


def write_csv_bytes(headers: Sequence[str], rows: Iterable[Sequence[Any]]) -> bytes:
    """Serialize headers and rows into UTF-8 CSV bytes safe against formula injection."""
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow([safe_excel_text(str(h)) for h in headers])
    for row in rows:
        writer.writerow([_format_csv_value(cell) for cell in row])
    return buf.getvalue().encode("utf-8")
