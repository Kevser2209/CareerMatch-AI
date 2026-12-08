"""In-memory Turkish PDF and CSV reports.

Reports are built from analysis objects. Uploaded resumes and raw resume text
are not written into the file or onto disk. Charts use only values already
present on those objects. A missing semantic score stays empty.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FONT_CANDIDATES = (
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    Path("/Library/Fonts/Arial.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
)
BOLD_CANDIDATES = (
    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    Path("/Library/Fonts/Arial Bold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
)

NAVY = HexColor("#111827")
ORANGE = HexColor("#FF783E")
BLUE = HexColor("#2855FF")
GREEN = HexColor("#65B86A")
YELLOW = HexColor("#FFBF36")
CREAM = HexColor("#FAF7F2")
MUTED = HexColor("#6B7280")
LINE = HexColor("#E7E1D8")
TRACK = HexColor("#F3EFE9")
ROW = HexColor("#FFF9F5")

LEFT = 1.55 * cm
RIGHT = 1.55 * cm
TOP = 1.95 * cm
BOTTOM = 1.55 * cm
CONTENT_WIDTH = A4[0] - LEFT - RIGHT
MONTHS = (
    "Ocak",
    "Şubat",
    "Mart",
    "Nisan",
    "Mayıs",
    "Haziran",
    "Temmuz",
    "Ağustos",
    "Eylül",
    "Ekim",
    "Kasım",
    "Aralık",
)
UNAVAILABLE = "Hesaplanamadı"
EMPTY = "Kayıt yok."
_SECTION_LABELS = {
    "education": "Eğitim",
    "experience": "Deneyim",
    "skills": "Teknik beceriler",
    "projects": "Projeler",
    "certifications": "Sertifikalar",
    "languages": "Diller",
    "contact": "İletişim",
}

_FONTS_READY = False


class ReportFontError(Exception):
    """Raised when no Turkish-capable font is available."""

    def __init__(self) -> None:
        super().__init__("Türkçe karakterleri destekleyen bir PDF yazı tipi bulunamadı.")
        self.message = "Türkçe karakterleri destekleyen bir PDF yazı tipi bulunamadı."


def sanitize_csv_cell(value: object) -> str:
    """Prevent spreadsheet formulas from executing exported text."""
    if value is None:
        return ""
    text = str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def _register_fonts() -> None:
    global _FONTS_READY
    if _FONTS_READY:
        return
    regular = next((path for path in FONT_CANDIDATES if path.exists()), None)
    if regular is None:
        raise ReportFontError()
    bold = next((path for path in BOLD_CANDIDATES if path.exists()), regular)
    pdfmetrics.registerFont(TTFont("CareerMatch", str(regular)))
    pdfmetrics.registerFont(TTFont("CareerMatch-Bold", str(bold)))
    _FONTS_READY = True


def _styles() -> dict[str, ParagraphStyle]:
    _register_fonts()
    def style(name: str, **options: object) -> ParagraphStyle:
        options.setdefault("fontName", "CareerMatch")
        options.setdefault("textColor", NAVY)
        options.setdefault("alignment", 0)
        return ParagraphStyle(name, **options)

    return {
        "title": style("CareerTitle", fontName="CareerMatch-Bold", fontSize=18, leading=22, spaceAfter=2),
        "date": style("CareerDate", fontSize=9, leading=12, textColor=MUTED, spaceAfter=8),
        "body": style("CareerBody", fontSize=9.5, leading=13, spaceAfter=4),
        "muted": style("CareerMuted", fontSize=8.5, leading=11.5, textColor=MUTED, spaceAfter=6),
        "th": style("CareerTh", fontName="CareerMatch-Bold", fontSize=8, leading=10, textColor=white),
        "td": style("CareerTd", fontSize=8, leading=10.5),
        "card": style("CareerCard", fontSize=7.5, leading=9.5, textColor=MUTED),
    }


def _get(obj: object, key: str, default: object = None) -> object:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _as_list(value: object) -> list:
    return list(value) if isinstance(value, (list, tuple)) else []


def _paragraph(text: object, style: ParagraphStyle) -> Paragraph:
    safe = escape("" if text is None else str(text)).replace("\n", "<br/>")
    return Paragraph(safe or "—", style)


def _fmt_score(value: object) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number:
        return None
    return f"{number:.1f}".replace(".", ",")


def _join(values: list[str]) -> str:
    return ", ".join(values) if values else EMPTY


def _section_labels(names: list[str]) -> list[str]:
    return [_SECTION_LABELS.get(name, name) for name in names]


def _stamp() -> str:
    now = datetime.now()
    return f"{now.day} {MONTHS[now.month - 1]} {now.year}, {now.hour:02d}:{now.minute:02d}"


def _decorate(canvas, doc) -> None:
    _register_fonts()
    canvas.saveState()
    width, height = A4
    canvas.setFillColor(ORANGE)
    canvas.rect(0, height - 24, width, 24, stroke=0, fill=1)
    canvas.setFillColor(white)
    canvas.setFont("CareerMatch-Bold", 9)
    canvas.drawString(LEFT, height - 15.5, "CareerMatch AI")
    canvas.setFont("CareerMatch", 8)
    canvas.drawRightString(width - RIGHT, height - 15.5, getattr(doc, "report_kind", ""))
    canvas.setFillColor(CREAM)
    canvas.rect(0, 0, width, 30, stroke=0, fill=1)
    canvas.setStrokeColor(ORANGE)
    canvas.setLineWidth(1.5)
    canvas.line(0, 30, width, 30)
    canvas.setFillColor(MUTED)
    canvas.setFont("CareerMatch", 8)
    canvas.drawString(LEFT, 12, "Sezgisel özettir. İşe alım olasılığı değildir.")
    canvas.setFont("CareerMatch-Bold", 8)
    canvas.drawRightString(width - RIGHT, 12, f"Sayfa {doc.page}")
    canvas.restoreState()


def _build(kind: str, story: list) -> bytes:
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=LEFT,
        rightMargin=RIGHT,
        topMargin=TOP,
        bottomMargin=BOTTOM,
        title=kind,
    )
    document.report_kind = kind
    document.build(story, onFirstPage=_decorate, onLaterPages=_decorate)
    return buffer.getvalue()


class SectionHeading(Flowable):
    """Short section title with the brand underline."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.text = text
        self.height = 20

    def wrap(self, available_width: float, available_height: float) -> tuple[float, float]:
        self.width = available_width
        return available_width, self.height

    def draw(self) -> None:
        self.canv.setFillColor(NAVY)
        self.canv.setFont("CareerMatch-Bold", 12)
        self.canv.drawString(0, 7, self.text)
        self.canv.setStrokeColor(ORANGE)
        self.canv.setLineWidth(2)
        self.canv.line(0, 2, min(self.width, 78), 2)


class ScoreCard(Flowable):
    """One score. None stays a dash and is not drawn as zero."""

    def __init__(self, label: str, value: object, note: str, accent: Color) -> None:
        super().__init__()
        self.label = label
        self.value = _fmt_score(value)
        self.note = note
        self.accent = accent
        self.height = 88

    def wrap(self, available_width: float, available_height: float) -> tuple[float, float]:
        self.width = available_width
        return available_width, self.height

    def draw(self) -> None:
        canvas = self.canv
        canvas.setFillColor(CREAM)
        canvas.roundRect(0, 0, self.width, self.height, 7, stroke=0, fill=1)
        canvas.setFillColor(self.accent)
        canvas.rect(0, 0, 4, self.height, stroke=0, fill=1)
        canvas.setFillColor(NAVY)
        canvas.setFont("CareerMatch-Bold", 16)
        canvas.drawString(12, self.height - 22, self.value if self.value is not None else "—")
        styles = _styles()
        label = Paragraph(escape(self.label), styles["card"])
        note = Paragraph(escape(self.note), styles["card"])
        label_width = max(self.width - 22, 20)
        _, label_height = label.wrap(label_width, 24)
        _, note_height = note.wrap(label_width, 22)
        note.drawOn(canvas, 12, 8)
        label.drawOn(canvas, 12, max(12 + note_height, self.height - 38 - label_height))


class BarChart(Flowable):
    """Horizontal bars. A missing value draws no filled bar."""

    def __init__(self, rows: list[tuple[str, object, Color]]) -> None:
        super().__init__()
        self.rows = rows
        self.row_height = 24
        self.height = self.row_height * max(len(rows), 1) + 4

    def wrap(self, available_width: float, available_height: float) -> tuple[float, float]:
        self.width = available_width
        return available_width, self.height

    def draw(self) -> None:
        if not self.rows:
            self.canv.setFillColor(MUTED)
            self.canv.setFont("CareerMatch", 8)
            self.canv.drawString(0, 4, "Gösterilecek skor yok.")
            return
        label_width = min(148, self.width * 0.36)
        value_width = 78
        bar_width = max(self.width - label_width - value_width - 8, 40)
        bar_x = label_width
        for index, (label, value, color) in enumerate(self.rows):
            y = self.height - (index + 1) * self.row_height + 6
            self.canv.setFillColor(NAVY)
            self.canv.setFont("CareerMatch", 8)
            visible = max(8, int(label_width / 4.4))
            self.canv.drawString(0, y + 4, label[:visible])
            self.canv.setFillColor(TRACK)
            self.canv.roundRect(bar_x, y, bar_width, 10, 3, stroke=0, fill=1)
            shown = _fmt_score(value)
            if shown is not None:
                ratio = max(0.0, min(float(value), 100.0)) / 100.0
                if ratio > 0:
                    self.canv.setFillColor(color)
                    self.canv.roundRect(bar_x, y, max(bar_width * ratio, 2), 10, 3, stroke=0, fill=1)
                self.canv.setFillColor(NAVY)
                self.canv.setFont("CareerMatch-Bold", 8)
                self.canv.drawString(bar_x + bar_width + 6, y + 2, shown)
            else:
                self.canv.setFillColor(MUTED)
                self.canv.setFont("CareerMatch", 7.5)
                self.canv.drawString(bar_x + bar_width + 6, y + 2, UNAVAILABLE)


class DonutChart(Flowable):
    """Matched and undetected skill counts. Both zero leaves the ring empty."""

    def __init__(self, matched: int, undetected: int) -> None:
        super().__init__()
        self.matched = max(0, matched)
        self.undetected = max(0, undetected)
        self.height = 128

    def wrap(self, available_width: float, available_height: float) -> tuple[float, float]:
        self.width = available_width
        return available_width, self.height

    def draw(self) -> None:
        canvas = self.canv
        radius = 42
        center_x = 58
        center_y = 64
        total = self.matched + self.undetected
        if total == 0:
            canvas.setStrokeColor(LINE)
            canvas.setLineWidth(10)
            canvas.circle(center_x, center_y, radius, stroke=1, fill=0)
            canvas.setFillColor(MUTED)
            canvas.setFont("CareerMatch", 8)
            canvas.drawString(110, 70, "Katalog eşleşmesi yok.")
            canvas.drawString(110, 56, "Halka, sıfır skor olarak çizilmedi.")
            return
        start = 90
        parts = ((self.matched, GREEN), (self.undetected, ORANGE))
        for count, color in parts:
            if count == 0:
                continue
            extent = -360 * count / total
            canvas.setFillColor(color)
            canvas.wedge(
                center_x - radius,
                center_y - radius,
                center_x + radius,
                center_y + radius,
                start,
                extent,
                stroke=0,
                fill=1,
            )
            start += extent
        canvas.setFillColor(white)
        canvas.circle(center_x, center_y, 24, stroke=0, fill=1)
        canvas.setFillColor(NAVY)
        canvas.setFont("CareerMatch-Bold", 11)
        canvas.drawCentredString(center_x, center_y - 3, str(total))
        legend = (
            (GREEN, f"Eşleşen: {self.matched}"),
            (ORANGE, f"CV'de tespit edilmedi: {self.undetected}"),
        )
        y = 78
        for color, label in legend:
            canvas.setFillColor(color)
            canvas.circle(124, y + 3, 4, stroke=0, fill=1)
            canvas.setFillColor(NAVY)
            canvas.setFont("CareerMatch", 9)
            canvas.drawString(134, y, label)
            y -= 18
        canvas.setFillColor(MUTED)
        canvas.setFont("CareerMatch", 8)
        canvas.drawString(110, 28, "Tespit edilemeyen bir yetenek,")
        canvas.drawString(110, 16, "adayda olmadığı anlamına gelmez.")


class GroupedBars(Flowable):
    """One horizontal bar group per compared job."""

    def __init__(self, groups: list[tuple[str, list[tuple[str, object, Color]]]]) -> None:
        super().__init__()
        self.groups = groups
        self.block = 16 + 24 * 4 + 10
        self.height = self.block * max(len(groups), 1) + 4

    def wrap(self, available_width: float, available_height: float) -> tuple[float, float]:
        self.width = available_width
        return available_width, self.height

    def draw(self) -> None:
        if not self.groups:
            self.canv.setFillColor(MUTED)
            self.canv.setFont("CareerMatch", 8)
            self.canv.drawString(0, 4, "Karşılaştırılacak skor yok.")
            return
        top = self.height - 4
        for title, rows in self.groups:
            self.canv.setFillColor(NAVY)
            self.canv.setFont("CareerMatch-Bold", 8.5)
            self.canv.drawString(0, top - 12, title[:78])
            chart = BarChart(rows)
            chart.width = self.width
            chart.height = chart.row_height * len(rows)
            chart.canv = self.canv
            self.canv.saveState()
            self.canv.translate(0, top - 18 - chart.height)
            chart.draw()
            self.canv.restoreState()
            top -= self.block


def _heading(text: str) -> list:
    return [Spacer(1, 8), SectionHeading(text), Spacer(1, 6)]


def _table(headers: list[str], rows: list[list[str]], widths: list[float], styles: dict[str, ParagraphStyle]) -> Table:
    head = [_paragraph(item, styles["th"]) for item in headers]
    body = [[_paragraph(cell, styles["td"]) for cell in row] for row in rows]
    table = Table([head, *body], colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("FONTNAME", (0, 0), (-1, -1), "CareerMatch"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, ROW]),
                ("GRID", (0, 0), (-1, -1), 0.3, LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def _card_grid(cards: list[ScoreCard]) -> Table:
    width = CONTENT_WIDTH / 2
    padded = cards + [Spacer(1, 1)] * ((2 - len(cards) % 2) % 2)
    rows = [padded[index : index + 2] for index in range(0, len(padded), 2)]
    table = Table(rows, colWidths=[width, width], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("BACKGROUND", (0, 0), (-1, -1), white),
            ]
        )
    )
    return table


def _opening(kind: str, styles: dict[str, ParagraphStyle]) -> list:
    return [
        _paragraph(kind, styles["title"]),
        _paragraph(f"Oluşturulma: {_stamp()}", styles["date"]),
    ]


def _bullets(items: list[str], styles: dict[str, ParagraphStyle], empty: str) -> list:
    if not items:
        return [_paragraph(empty, styles["muted"])]
    return [_paragraph(f"• {item}", styles["body"]) for item in items]


def _bar_note(styles: dict[str, ParagraphStyle]) -> Paragraph:
    return _paragraph(
        "Çubuklar 0-100 ölçeğindedir. Hesaplanamayan skor boş bırakılır ve 0 olarak çizilmez.",
        styles["muted"],
    )


def render_resume_pdf(profile: dict[str, object]) -> bytes:
    """Render a resume-structure report without the source text."""
    styles = _styles()
    contact = _get(profile, "contact", {}) or {}
    education = _get(profile, "education", {}) or {}
    experience = _get(profile, "experience", {}) or {}
    reading = _get(profile, "readability", {}) or {}
    ats = _get(profile, "ats", {}) or {}
    skills = [str(item) for item in _as_list(_get(profile, "technical_skills"))]
    categories = _as_list(_get(profile, "skill_categories"))
    frequencies = _as_list(_get(profile, "skill_frequencies"))
    checks = _as_list(_get(ats, "checks"))
    recommendations = [str(item) for item in _as_list(_get(profile, "recommendations"))]
    warnings = [str(item) for item in _as_list(_get(profile, "warnings"))]
    present = [str(item) for item in _as_list(_get(_get(profile, "completeness", {}), "present_sections"))]
    missing = [str(item) for item in _as_list(_get(_get(profile, "completeness", {}), "missing_sections"))]
    levels = [str(item) for item in _as_list(_get(education, "explicit_levels"))]
    phrases = [str(item) for item in _as_list(_get(experience, "explicit_phrases"))]
    page_count = _get(profile, "page_count")
    score = _get(ats, "formatting_score")
    years = _get(experience, "years")
    passed = [str(_get(item, "label")) for item in checks if _get(item, "passed") is True]
    failed = [f"{_get(item, 'label')}: {_get(item, 'detail')}" for item in checks if _get(item, "passed") is False]

    story = _opening("Özgeçmiş analiz raporu", styles)
    story.extend(_heading("Yönetici özeti"))
    summary = [
        ["Yöntem", str(_get(profile, "method") or "kural tabanlı")],
        ["Sayfa sayısı", str(page_count) if page_count is not None else "Bilinmiyor"],
        ["Biçim skoru", _fmt_score(score) or UNAVAILABLE],
        ["Teknik yetenek sayısı", str(len(skills))],
        ["Tespit edilen bölümler", _join(_section_labels(present))],
        ["Bulunamayan başlıklar", _join(_section_labels(missing))],
        ["Açık eğitim düzeyleri", _join(levels)],
        ["Açık deneyim ifadeleri", _join(phrases)],
        ["Açık deneyim yılı", str(years) if isinstance(years, int) else "Açık yıl sayısı yok"],
        [
            "İletişim deseni",
            "e-posta var" if _get(contact, "email_present") else "e-posta yok",
        ],
        ["Telefon deseni", "var" if _get(contact, "phone_present") else "yok"],
        ["LinkedIn deseni", "var" if _get(contact, "linkedin_present") else "yok"],
        ["Sözcük sayısı", str(_get(reading, "word_count", "—"))],
    ]
    story.append(_table(["Alan", "Değer"], summary, [CONTENT_WIDTH * 0.38, CONTENT_WIDTH * 0.62], styles))
    story.append(Spacer(1, 8))
    story.append(ScoreCard("Biçim skoru", score, "Sezgisel ATS kontrolü. Sertifika değildir.", ORANGE))
    story.extend(_heading("ATS değerlendirme kriterleri"))
    if checks:
        story.append(
            _table(
                ["Kriter", "Sonuç", "Açıklama"],
                [
                    [
                        str(_get(item, "label")),
                        "Geçti" if _get(item, "passed") else "Geçmedi",
                        str(_get(item, "detail")),
                    ]
                    for item in checks
                ],
                [CONTENT_WIDTH * 0.34, CONTENT_WIDTH * 0.16, CONTENT_WIDTH * 0.50],
                styles,
            )
        )
    else:
        story.append(_paragraph("ATS kontrolü iletilmedi.", styles["muted"]))
    story.extend(_heading("Teknik yetenekler ve kategoriler"))
    if categories:
        story.append(
            _table(
                ["Kategori", "Yetenekler"],
                [[str(_get(item, "category")), _join([str(skill) for skill in _as_list(_get(item, "skills"))])] for item in categories],
                [CONTENT_WIDTH * 0.32, CONTENT_WIDTH * 0.68],
                styles,
            )
        )
    elif skills:
        story.append(_paragraph(_join(skills), styles["body"]))
    else:
        story.append(_paragraph("Katalogda teknik yetenek tespit edilmedi.", styles["muted"]))
    if frequencies:
        story.append(Spacer(1, 6))
        story.append(_paragraph("Metinde görülme sayısı yeterlilik puanı değildir.", styles["muted"]))
        story.append(
            _table(
                ["Yetenek", "Kategori", "Görülme"],
                [
                    [str(_get(item, "skill")), str(_get(item, "category")), str(_get(item, "count"))]
                    for item in frequencies
                ],
                [CONTENT_WIDTH * 0.42, CONTENT_WIDTH * 0.38, CONTENT_WIDTH * 0.20],
                styles,
            )
        )
    story.extend(_heading("Güçlü yönler"))
    story.append(
        _paragraph(
            "Bu liste yalnızca geçen biçim kontrolleridir. Yetkinlik iddiası değildir.",
            styles["muted"],
        )
    )
    story.extend(_bullets(passed, styles, "Geçen biçim kontrolü yok."))
    story.extend(_heading("Geliştirilmesi gereken alanlar"))
    story.extend(_bullets(failed, styles, "Geçmeyen biçim kontrolü yok."))
    story.extend(_heading("CV iyileştirme önerileri"))
    story.extend(_bullets(recommendations, styles, "Öneri üretilmedi."))
    story.extend(_heading("Metodoloji"))
    story.append(_paragraph(str(_get(ats, "disclaimer") or "Biçim skoru sezgisel bir analizdir."), styles["body"]))
    story.extend(_bullets(warnings, styles, "Ek uyarı yok."))
    story.append(
        _paragraph(
            "Bu rapor sezgisel bir özettir. İşe alım olasılığı değildir.",
            styles["muted"],
        )
    )
    return _build("Özgeçmiş analiz raporu", story)


def _requirement_group(skill: str, match: dict[str, object], analysis: object) -> str:
    if skill in _as_list(_get(match, "required_skills")):
        return "Zorunlu"
    if skill in _as_list(_get(match, "preferred_skills")):
        return "Tercih edilen"
    if skill in _as_list(_get(match, "uncertain_requirements")):
        return "Belirsiz"
    if skill in _as_list(_get(analysis, "additional_skills")):
        return "Yalnızca özgeçmişte"
    return "İlan kataloğu"


def _skill_result(skill: str, analysis: object) -> str:
    if skill in _as_list(_get(analysis, "matched_skills")):
        return "Eşleşti"
    if skill in _as_list(_get(analysis, "missing_skills")):
        return "CV'de tespit edilmedi"
    if skill in _as_list(_get(analysis, "additional_skills")):
        return "İlanda istenmedi"
    return "CV'de tespit edilmedi"


def render_match_pdf(match: dict[str, object]) -> bytes:
    """Render one job-match report from the public analysis object."""
    styles = _styles()
    analysis = match["analysis"]
    semantic = _get(match, "semantic_similarity")
    skill_score = _get(analysis, "skill_match_score")
    company = _get(analysis, "company") or "Belirtilmedi"
    position = _get(analysis, "position") or "Belirtilmedi"
    story = _opening("İş eşleştirme raporu", styles)
    story.extend(_heading("İlan bilgisi"))
    story.append(
        _table(
            ["Alan", "Değer"],
            [
                ["Şirket", str(company)],
                ["Pozisyon", str(position)],
                ["Benzerlik yöntemi", str(_get(match, "similarity_method") or "—")],
            ],
            [CONTENT_WIDTH * 0.32, CONTENT_WIDTH * 0.68],
            styles,
        )
    )
    story.append(Spacer(1, 8))
    story.append(
        _card_grid(
            [
                ScoreCard("Genel uyum", _get(analysis, "overall_score"), "İşe alım olasılığı değildir.", ORANGE),
                ScoreCard(
                    "Teknik yetenek uyumu",
                    skill_score,
                    "Katalog kapsamı yok." if skill_score is None else "Eşleşen / tespit edilen.",
                    BLUE,
                ),
                ScoreCard("TF-IDF metinsel benzerlik", _get(analysis, "textual_similarity"), "Metin örtüşmesi.", GREEN),
                ScoreCard(
                    "Anlamsal benzerlik",
                    semantic,
                    "Ayrı metrik. Genel skora katılmaz." if semantic is not None else UNAVAILABLE,
                    YELLOW,
                ),
            ]
        )
    )
    story.extend(_heading("Skor dağılımı"))
    story.append(
        BarChart(
            [
                ("Genel uyum", _get(analysis, "overall_score"), ORANGE),
                ("Teknik yetenek uyumu", skill_score, BLUE),
                ("TF-IDF metinsel benzerlik", _get(analysis, "textual_similarity"), GREEN),
                ("Anlamsal benzerlik", semantic, YELLOW),
            ]
        )
    )
    story.append(_bar_note(styles))
    if semantic is None and _get(match, "semantic_warning"):
        story.append(_paragraph(str(_get(match, "semantic_warning")), styles["body"]))
    story.extend(_heading("Yetenek dağılımı"))
    story.append(
        DonutChart(
            len(_as_list(_get(analysis, "matched_skills"))),
            len(_as_list(_get(analysis, "missing_skills"))),
        )
    )
    seen: list[str] = []
    skill_rows: list[list[str]] = []
    for skill in _as_list(_get(analysis, "job_skills")) + _as_list(_get(analysis, "additional_skills")):
        name = str(skill)
        if name in seen:
            continue
        seen.append(name)
        skill_rows.append([name, _requirement_group(name, match, analysis), _skill_result(name, analysis)])
    story.extend(_heading("Yetenek değerlendirmesi"))
    if skill_rows:
        story.append(
            _table(
                ["Yetenek", "Grup", "Sonuç"],
                skill_rows,
                [CONTENT_WIDTH * 0.42, CONTENT_WIDTH * 0.28, CONTENT_WIDTH * 0.30],
                styles,
            )
        )
    else:
        story.append(_paragraph("Katalog kapsamında yetenek satırı yok.", styles["muted"]))
    for title, key in (
        ("Zorunlu gereksinimler", "required_skills"),
        ("Tercih edilen gereksinimler", "preferred_skills"),
        ("Belirsiz gereksinimler", "uncertain_requirements"),
    ):
        story.extend(_heading(title))
        values = [str(item) for item in _as_list(_get(match, key))]
        story.extend(_bullets(values, styles, "Bu grupta katalog yeteneği yok."))
    for title, key in (
        ("Deneyim gereksinimleri", "experience_requirements"),
        ("Eğitim gereksinimleri", "education_requirements"),
        ("Sertifika gereksinimleri", "certification_requirements"),
    ):
        values = [str(item) for item in _as_list(_get(match, key))]
        story.extend(_heading(title))
        story.extend(_bullets(values, styles, "Açık ifade tespit edilmedi."))
    story.extend(_heading("Gelişim alanları"))
    story.extend(
        _bullets(
            [str(item) for item in _as_list(_get(analysis, "recommendations"))],
            styles,
            "Analiz önerisi üretilmedi.",
        )
    )
    story.extend(_heading("Öğrenme öncelikleri"))
    plan = _as_list(_get(match, "learning_plan"))
    if plan:
        story.append(
            _table(
                ["Sıra", "Konu", "Gerekçe"],
                [
                    [str(_get(item, "sequence")), str(_get(item, "topic")), str(_get(item, "reason"))]
                    for item in plan
                ],
                [CONTENT_WIDTH * 0.12, CONTENT_WIDTH * 0.28, CONTENT_WIDTH * 0.60],
                styles,
            )
        )
        for item in plan:
            activities = [str(step) for step in _as_list(_get(item, "activities"))]
            if activities:
                story.append(_paragraph(str(_get(item, "topic")), styles["body"]))
                story.extend(_bullets(activities, styles, ""))
    else:
        story.append(_paragraph("Öğrenme önceliği üretilmedi.", styles["muted"]))
    story.extend(_heading("Analiz metodolojisi ve sınırlamalar"))
    notes = [str(item) for item in _as_list(_get(match, "method_notes"))]
    notes.extend(str(item) for item in _as_list(_get(analysis, "warnings")))
    story.append(
        _paragraph(
            "Anlamsal benzerlik genel skora dahil edilmez. Skor yoksa yerine değer üretilmez.",
            styles["body"],
        )
    )
    story.extend(_bullets(notes, styles, "Ek metodoloji notu yok."))
    return _build("İş eşleştirme raporu", story)


def _job_label(rank: object, analysis: object) -> str:
    position = _get(analysis, "position") or "Pozisyon belirtilmedi"
    company = _get(analysis, "company") or "Şirket belirtilmedi"
    return f"{rank}. {position} / {company}"


def render_comparison_pdf(comparison: dict[str, object]) -> bytes:
    """Render a ranked multi-job report."""
    styles = _styles()
    results = _as_list(_get(comparison, "results"))
    metrics = _get(comparison, "metrics", {}) or {}
    common = [str(item) for item in _as_list(_get(comparison, "common_requested_skills"))]
    story = _opening("İlan karşılaştırma raporu", styles)
    story.extend(_heading("Karşılaştırma özeti"))
    story.append(
        _table(
            ["Alan", "Değer"],
            [
                ["İlan sayısı", str(_get(metrics, "job_count", len(results)))],
                ["En yüksek genel skor", _fmt_score(_get(metrics, "best_overall_score")) or UNAVAILABLE],
                ["En düşük genel skor", _fmt_score(_get(metrics, "lowest_overall_score")) or UNAVAILABLE],
                ["Skor farkı", _fmt_score(_get(metrics, "score_spread")) or UNAVAILABLE],
            ],
            [CONTENT_WIDTH * 0.42, CONTENT_WIDTH * 0.58],
            styles,
        )
    )
    story.append(
        _paragraph(
            "Sıralama mevcut genel örtüşme skoruna göredir. Anlamsal skor sıralamaya katılmaz.",
            styles["muted"],
        )
    )
    story.extend(_heading("Sıralama"))
    ranking = []
    groups = []
    score_rows = []
    for item in results:
        match = _get(item, "match", {}) or {}
        analysis = _get(match, "analysis")
        rank = _get(item, "rank")
        label = _job_label(rank, analysis)
        ranking.append(
            [
                str(rank),
                str(_get(analysis, "company") or "Belirtilmedi"),
                str(_get(analysis, "position") or "Belirtilmedi"),
                _fmt_score(_get(analysis, "overall_score")) or UNAVAILABLE,
            ]
        )
        semantic = _get(match, "semantic_similarity")
        groups.append(
            (
                label,
                [
                    ("Genel uyum", _get(analysis, "overall_score"), ORANGE),
                    ("Teknik yetenek", _get(analysis, "skill_match_score"), BLUE),
                    ("TF-IDF", _get(analysis, "textual_similarity"), GREEN),
                    ("Anlamsal", semantic, YELLOW),
                ],
            )
        )
        score_rows.append(
            [
                str(rank),
                str(_get(analysis, "company") or "Belirtilmedi"),
                str(_get(analysis, "position") or "Belirtilmedi"),
                _fmt_score(_get(analysis, "overall_score")) or UNAVAILABLE,
                _fmt_score(_get(analysis, "skill_match_score")) or UNAVAILABLE,
                _fmt_score(_get(analysis, "textual_similarity")) or UNAVAILABLE,
                _fmt_score(semantic) or UNAVAILABLE,
            ]
        )
    if ranking:
        story.append(
            _table(
                ["Sıra", "Şirket", "Pozisyon", "Genel uyum"],
                ranking,
                [CONTENT_WIDTH * 0.12, CONTENT_WIDTH * 0.30, CONTENT_WIDTH * 0.36, CONTENT_WIDTH * 0.22],
                styles,
            )
        )
    else:
        story.append(_paragraph("Karşılaştırılacak ilan yok.", styles["muted"]))
    story.extend(_heading("Karşılaştırmalı skorlar"))
    story.append(GroupedBars(groups))
    story.append(_bar_note(styles))
    story.extend(_heading("Skor tablosu"))
    if score_rows:
        story.append(
            _table(
                ["Sıra", "Şirket", "Pozisyon", "Genel", "Teknik", "TF-IDF", "Anlamsal"],
                score_rows,
                [CONTENT_WIDTH * width for width in (0.08, 0.18, 0.22, 0.13, 0.13, 0.13, 0.13)],
                styles,
            )
        )
    story.extend(_heading("Ortak ve pozisyona özgü yetenekler"))
    story.append(
        _paragraph(
            "Ortak istenen yetenekler: "
            + (_join(common) if common else "Tüm ilanlarda ortak bir yetenek yok."),
            styles["body"],
        )
    )
    common_set = set(common)
    specific_rows = []
    for item in results:
        match = _get(item, "match", {}) or {}
        analysis = _get(match, "analysis")
        own = [str(skill) for skill in _as_list(_get(analysis, "job_skills")) if str(skill) not in common_set]
        specific_rows.append([_job_label(_get(item, "rank"), analysis), _join(own)])
    if specific_rows:
        story.append(
            _table(
                ["İlan", "Ortak liste dışındaki istekler"],
                specific_rows,
                [CONTENT_WIDTH * 0.42, CONTENT_WIDTH * 0.58],
                styles,
            )
        )
    story.extend(_heading("Yetenek karşılaştırma matrisi"))
    skill_names: list[str] = []
    for item in results:
        analysis = _get(_get(item, "match", {}) or {}, "analysis")
        for skill in _as_list(_get(analysis, "job_skills")):
            name = str(skill)
            if name not in skill_names:
                skill_names.append(name)
    if skill_names and results:
        headers = ["Yetenek", *[str(_get(item, "rank")) for item in results]]
        matrix = []
        for skill in skill_names:
            row = [skill]
            for item in results:
                analysis = _get(_get(item, "match", {}) or {}, "analysis")
                requested = {str(name) for name in _as_list(_get(analysis, "job_skills"))}
                matched = {str(name) for name in _as_list(_get(analysis, "matched_skills"))}
                if skill not in requested:
                    row.append("İstenmedi")
                elif skill in matched:
                    row.append("Eşleşti")
                else:
                    row.append("Tespit edilmedi")
            matrix.append(row)
        remaining = CONTENT_WIDTH * 0.34
        share = (CONTENT_WIDTH - remaining) / len(results)
        story.append(_paragraph("Sütun numaraları sıralama tablosundaki sıra ile aynıdır.", styles["muted"]))
        story.append(_table(headers, matrix, [remaining, *([share] * len(results))], styles))
    else:
        story.append(_paragraph("Matris için katalog yeteneği yok.", styles["muted"]))
    frequent = _as_list(_get(comparison, "frequent_undetected_skills"))
    if frequent:
        story.extend(_heading("Sık tespit edilemeyen gereksinimler"))
        story.append(
            _table(
                ["Yetenek", "İlan sayısı"],
                [[str(_get(item, "skill")), str(_get(item, "count"))] for item in frequent],
                [CONTENT_WIDTH * 0.72, CONTENT_WIDTH * 0.28],
                styles,
            )
        )
    story.extend(_heading("Değerlendirme özeti"))
    story.extend(_bullets([str(item) for item in _as_list(_get(comparison, "notes"))], styles, "Özet notu yok."))
    priorities = _as_list(_get(comparison, "development_priorities"))
    if priorities:
        story.append(
            _table(
                ["Sıra", "Konu", "Gerekçe"],
                [
                    [str(_get(item, "sequence")), str(_get(item, "topic")), str(_get(item, "reason"))]
                    for item in priorities
                ],
                [CONTENT_WIDTH * 0.12, CONTENT_WIDTH * 0.28, CONTENT_WIDTH * 0.60],
                styles,
            )
        )
    return _build("İlan karşılaştırma raporu", story)


def render_comparison_csv(comparison: dict[str, object]) -> bytes:
    """Export ranked comparison rows with formula-injection protection."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "rank",
            "company",
            "position",
            "overall_score",
            "textual_similarity",
            "skill_match_score",
            "semantic_similarity",
            "similarity_method",
            "matched_skills",
            "undetected_requirements",
        ]
    )
    for item in comparison["results"]:
        match = item["match"]
        analysis = match["analysis"]
        writer.writerow(
            [
                sanitize_csv_cell(item["rank"]),
                sanitize_csv_cell(analysis.company),
                sanitize_csv_cell(analysis.position),
                sanitize_csv_cell(analysis.overall_score),
                sanitize_csv_cell(analysis.textual_similarity),
                sanitize_csv_cell(analysis.skill_match_score),
                sanitize_csv_cell(match["semantic_similarity"]),
                sanitize_csv_cell(match["similarity_method"]),
                sanitize_csv_cell(", ".join(analysis.matched_skills)),
                sanitize_csv_cell(", ".join(match["undetected_requirements"])),
            ]
        )
    return buffer.getvalue().encode("utf-8")
