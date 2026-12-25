"""Management-grade multi-page PDF renderer for Chinar Hospitality Intelligence."""

import io
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .schemas import ReportChart, ReportPreview

ROOT = Path(__file__).resolve().parents[3]
LOGO_PATH = ROOT / "frontend" / "public" / "chinar-logo.png"

CHINAR_IVORY = colors.HexColor("#F5F1E8")
CHINAR_PORCELAIN = colors.HexColor("#FFFDFA")
CHINAR_BURGUNDY = colors.HexColor("#702B3B")
CHINAR_ESPRESSO = colors.HexColor("#211C1A")
CHINAR_MUTED = colors.HexColor("#5E534D")
CHINAR_BRASS = colors.HexColor("#B49A70")
CHINAR_SAGE = colors.HexColor("#577568")
CHINAR_BORDER = colors.HexColor("#E2D9C8")
CHINAR_ZEBRA = colors.HexColor("#F8F4EC")

_FONT_CANDIDATES: list[tuple[str, str]] = [
    (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
    (r"C:\Windows\Fonts\calibri.ttf", r"C:\Windows\Fonts\calibrib.ttf"),
    (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ),
    (
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ),
]


def _resolve_fonts() -> tuple[str, str, bool]:
    """Register Unicode TTF supporting ₹ when present, else fall back cleanly."""
    if "ChinarSans" in pdfmetrics.getRegisteredFontNames():
        return "ChinarSans", "ChinarSans-Bold", True
    for reg, bold in _FONT_CANDIDATES:
        reg_p, bold_p = Path(reg), Path(bold)
        if reg_p.exists() and bold_p.exists():
            try:
                pdfmetrics.registerFont(TTFont("ChinarSans", str(reg_p)))
                pdfmetrics.registerFont(TTFont("ChinarSans-Bold", str(bold_p)))
                registerFontFamily(
                    "ChinarSans",
                    normal="ChinarSans",
                    bold="ChinarSans-Bold",
                    italic="ChinarSans",
                    boldItalic="ChinarSans-Bold",
                )
                return "ChinarSans", "ChinarSans-Bold", True
            except Exception:
                continue
    return "Helvetica", "Helvetica-Bold", False


def indian_group(integer_part: str) -> str:
    """Apply Indian 3-2-2 digit grouping to an unsigned integer string."""
    if len(integer_part) <= 3:
        return integer_part
    last3 = integer_part[-3:]
    rest = integer_part[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    return ",".join(reversed(groups)) + "," + last3


def format_inr(value: Decimal | int | float | None, *, has_rupee: bool = True) -> str:
    """Format INR quantities with Indian grouping and minimal decimal clutter."""
    if value is None:
        return "Unavailable"
    d = Decimal(str(value))
    sign = "-" if d < 0 else ""
    d = abs(d).quantize(Decimal("0.01"))
    whole, frac = format(d, "f").split(".")
    grouped = indian_group(whole)
    prefix = "₹" if has_rupee else "INR "
    if frac == "00":
        return f"{sign}{prefix}{grouped}"
    return f"{sign}{prefix}{grouped}.{frac}"


def _clean_text(text_val: str, has_rupee: bool) -> str:
    if not has_rupee:
        text_val = text_val.replace("₹", "INR ")
    return escape(text_val)


class NumberedCanvas(canvas.Canvas):
    """Draw consistent running footer and accurate Page X of Y numbering."""

    def __init__(self, *args, footer_left: str = "", font_name: str = "Helvetica", **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict] = []
        self._footer_left = footer_left
        self._font_name = font_name

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(num_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, page_count: int):
        width, _ = A4
        self.saveState()
        self.setStrokeColor(CHINAR_BORDER)
        self.setLineWidth(0.6)
        self.line(36, 30, width - 36, 30)
        self.setFont(self._font_name, 7.5)
        self.setFillColor(CHINAR_MUTED)
        self.drawString(36, 18, self._footer_left)
        self.drawRightString(width - 36, 18, f"Page {self._pageNumber} of {page_count}")
        self.restoreState()


def _chart_drawing(chart: ReportChart, font_reg: str, font_bold: str, has_rupee: bool):
    pts = chart.points[:14]
    if not pts:
        return None
    width = 515
    height = 175
    d = Drawing(width, height)
    title_txt = _clean_text(chart.title, has_rupee)
    d.add(
        String(
            6, height - 14, title_txt, fontName=font_bold, fontSize=10, fillColor=CHINAR_ESPRESSO
        )
    )

    labels = [
        (p.label[:11] + "…" if len(p.label) > 12 else p.label) if has_rupee else p.label[:11]
        for p in pts
    ]

    if chart.kind == "hbar":
        h_labels = [
            (p.label[:17] + "…" if len(p.label) > 18 else p.label)
            if has_rupee
            else p.label[:18]
            for p in pts
        ]
        bar = HorizontalBarChart()
        bar.x = 142
        bar.y = 22
        bar.height = 122
        bar.width = 348
        values = [float(p.value) for p in pts]
        bar.bars[0].fillColor = CHINAR_BURGUNDY
        bar.bars[0].strokeColor = CHINAR_BURGUNDY
        bar.categoryAxis.categoryNames = list(reversed(h_labels))
        bar.data = [list(reversed(values))]
        bar.categoryAxis.labels.fontName = font_reg
        bar.categoryAxis.labels.fontSize = 7.5
        bar.valueAxis.labels.fontName = font_reg
        bar.valueAxis.labels.fontSize = 7.5
        bar.valueAxis.valueMin = min(0.0, min(values) * 1.1)
        d.add(bar)
        return d

    if chart.kind == "line":
        lp = LinePlot()
        lp.x = 55
        lp.y = 28
        lp.height = 118
        lp.width = 435
        series1 = [(idx, float(p.value)) for idx, p in enumerate(pts)]
        data = [series1]
        if any(p.secondary is not None for p in pts):
            data.append([(idx, float(p.secondary or 0.0)) for idx, p in enumerate(pts)])
        lp.data = data
        lp.lines[0].strokeColor = CHINAR_BURGUNDY
        lp.lines[0].strokeWidth = 1.8
        if len(data) > 1:
            lp.lines[1].strokeColor = CHINAR_SAGE
            lp.lines[1].strokeWidth = 1.4
        lp.xValueAxis.labelTextFormat = (
            lambda idx: labels[int(idx)] if 0 <= int(idx) < len(labels) else ""
        )
        lp.xValueAxis.labels.fontName = font_reg
        lp.xValueAxis.labels.fontSize = 7
        lp.yValueAxis.labels.fontName = font_reg
        lp.yValueAxis.labels.fontSize = 7.5
        d.add(lp)
        return d

    bar = VerticalBarChart()
    bar.x = 56
    bar.y = 30
    bar.height = 116
    bar.width = 436
    v1 = [float(p.value) for p in pts]
    data = [v1]
    if any(p.secondary is not None for p in pts):
        data.append([float(p.secondary or 0.0) for p in pts])
    bar.data = data
    bar.bars[0].fillColor = CHINAR_BURGUNDY
    bar.bars[0].strokeColor = CHINAR_BURGUNDY
    if len(data) > 1:
        bar.bars[1].fillColor = CHINAR_SAGE
        bar.bars[1].strokeColor = CHINAR_SAGE
    bar.categoryAxis.categoryNames = labels
    bar.categoryAxis.labels.fontName = font_reg
    bar.categoryAxis.labels.fontSize = 7
    bar.categoryAxis.labels.angle = 18 if len(labels) > 7 else 0
    bar.categoryAxis.labels.boxAnchor = "ne" if len(labels) > 7 else "n"
    bar.valueAxis.labels.fontName = font_reg
    bar.valueAxis.labels.fontSize = 7.5
    flat = [x for row in data for x in row]
    bar.valueAxis.valueMin = min(0.0, min(flat) * 1.1)
    d.add(bar)
    return d


def render_report_pdf(preview: ReportPreview, *, include_logo: bool = True) -> bytes:
    """Render an audited ReportPreview payload into a clean multi-page A4 PDF."""
    font_reg, font_bold, has_rupee = _resolve_fonts()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=32,
        bottomMargin=44,
        title=preview.title,
        author="Chinar Hospitality Intelligence",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ChinarTitle",
        parent=styles["Heading1"],
        fontName=font_bold,
        fontSize=17,
        leading=21,
        textColor=CHINAR_BURGUNDY,
        spaceAfter=2,
    )
    meta_style = ParagraphStyle(
        "ChinarMeta",
        parent=styles["Normal"],
        fontName=font_reg,
        fontSize=8.5,
        leading=12,
        textColor=CHINAR_MUTED,
    )
    section_style = ParagraphStyle(
        "ChinarSection",
        parent=styles["Heading2"],
        fontName=font_bold,
        fontSize=11,
        leading=14,
        textColor=CHINAR_ESPRESSO,
        spaceBefore=8,
        spaceAfter=5,
    )
    kpi_label_style = ParagraphStyle(
        "ChinarKpiLabel",
        parent=styles["Normal"],
        fontName=font_reg,
        fontSize=7.5,
        leading=10,
        textColor=CHINAR_MUTED,
    )
    kpi_val_style = ParagraphStyle(
        "ChinarKpiVal",
        parent=styles["Normal"],
        fontName=font_bold,
        fontSize=11.5,
        leading=15,
        textColor=CHINAR_ESPRESSO,
    )
    th_style = ParagraphStyle(
        "ChinarTh",
        parent=styles["Normal"],
        fontName=font_bold,
        fontSize=8,
        leading=10,
        textColor=colors.white,
    )
    td_style = ParagraphStyle(
        "ChinarTd",
        parent=styles["Normal"],
        fontName=font_reg,
        fontSize=7.8,
        leading=10,
        textColor=CHINAR_ESPRESSO,
    )
    note_style = ParagraphStyle(
        "ChinarNote",
        parent=styles["Normal"],
        fontName=font_reg,
        fontSize=7.8,
        leading=11,
        textColor=CHINAR_MUTED,
    )

    story = []
    # Brand header row
    period_meta = (
        f"Chinar Hospitality Intelligence  ·  {preview.start.isoformat()} to "
        f"{preview.end.isoformat()} (exclusive)  ·  "
        f"{preview.outlet_label}  ·  Revision {preview.context.revision}"
    )
    gen_meta = (
        f"Generated {preview.generated_at.strftime('%d %b %Y %H:%M IST')}  ·  "
        f"Currency: {preview.currency or 'N/A'}"
    )
    left_cells = [
        Paragraph(_clean_text(preview.title, has_rupee), title_style),
        Paragraph(_clean_text(period_meta, has_rupee), meta_style),
        Paragraph(_clean_text(gen_meta, has_rupee), meta_style),
    ]
    logo_cell = ""
    if include_logo and LOGO_PATH.exists():
        try:
            logo_cell = Image(str(LOGO_PATH), width=46, height=46, kind="proportional")
        except Exception:
            logo_cell = ""
    header_tbl = Table([[left_cells, logo_cell]], colWidths=[455, 68])
    header_tbl.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LINEBELOW", (0, 0), (-1, -1), 1.2, CHINAR_BURGUNDY),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(header_tbl)
    story.append(Spacer(1, 10))

    # KPI Summary Grid (3 columns)
    if preview.kpis:
        kpi_rows = []
        chunk: list = []
        for metric in preview.kpis:
            box = [
                Paragraph(_clean_text(metric.label, has_rupee), kpi_label_style),
                Paragraph(_clean_text(metric.formatted, has_rupee), kpi_val_style),
            ]
            chunk.append(box)
            if len(chunk) == 3:
                kpi_rows.append(chunk)
                chunk = []
        if chunk:
            while len(chunk) < 3:
                chunk.append("")
            kpi_rows.append(chunk)
        kpi_tbl = Table(kpi_rows, colWidths=[171, 171, 171])
        kpi_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), CHINAR_PORCELAIN),
                    ("BOX", (0, 0), (-1, -1), 0.7, CHINAR_BORDER),
                    ("INNERGRID", (0, 0), (-1, -1), 0.7, CHINAR_BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(kpi_tbl)
        story.append(Spacer(1, 10))

    for ch in (preview.chart, preview.secondary_chart):
        if ch and ch.points:
            drawing = _chart_drawing(ch, font_reg, font_bold, has_rupee)
            if drawing is not None:
                story.append(drawing)
                story.append(Spacer(1, 8))

    # Detailed Tables with automatic wrapped text and repeat header rows
    usable_width = 523.0
    for tbl in preview.tables:
        story.append(Paragraph(_clean_text(tbl.title, has_rupee), section_style))
        if not tbl.rows:
            story.append(Paragraph("No records in selected scope.", note_style))
            continue
        ncols = max(1, len(tbl.columns))
        col_w = usable_width / ncols
        if ncols >= 4 and tbl.columns[0] == "Rank":
            rank_w = 34.0
            dish_w = round(usable_width * 0.28, 1)
            other_w = round((usable_width - rank_w - dish_w) / (ncols - 2), 1)
            widths = [rank_w, dish_w] + [other_w] * (ncols - 2)
        elif ncols >= 4:
            first_w = round(usable_width * 0.24, 1)
            other_w = round((usable_width - first_w) / (ncols - 1), 1)
            widths = [first_w] + [other_w] * (ncols - 1)
        else:
            widths = [round(col_w, 1)] * ncols

        data = [[Paragraph(_clean_text(c, has_rupee), th_style) for c in tbl.columns]]
        for r in tbl.rows:
            data.append([Paragraph(_clean_text(str(c), has_rupee), td_style) for c in r])

        pdf_table = Table(data, colWidths=widths, repeatRows=1)
        pdf_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), CHINAR_BURGUNDY),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [CHINAR_PORCELAIN, CHINAR_ZEBRA]),
                    ("GRID", (0, 0), (-1, -1), 0.45, CHINAR_BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(pdf_table)
        story.append(Spacer(1, 6))

    story.append(Spacer(1, 4))
    story.append(Paragraph(_clean_text(preview.disclosure, has_rupee), note_style))

    footer_raw = (
        f"Chinar Hospitality Intelligence · {preview.context.name} · "
        f"Rev {preview.context.revision} · Simulated operational dataset"
    )

    def _make_canvas(*args, **kwargs):
        return NumberedCanvas(*args, footer_left=footer_raw, font_name=font_reg, **kwargs)

    doc.build(story, canvasmaker=_make_canvas)
    return buf.getvalue()
