from collections import defaultdict
from datetime import datetime, timezone
from io import BytesIO
from statistics import mean, median, pstdev
from xml.sax.saxutils import escape

from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Line, Polygon, String
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from circuits.leaderboard import format_ms, get_leaderboard
from laptimes.models import LapTime

# Motorsport editorial palette
INK = colors.HexColor('#0F172A')
SLATE = colors.HexColor('#334155')
MUTED = colors.HexColor('#64748B')
ACCENT = colors.HexColor('#DC2626')
ACCENT_SOFT = colors.HexColor('#FEF2F2')
GREEN = colors.HexColor('#15803D')
SURFACE = colors.HexColor('#F8FAFC')
SURFACE_ALT = colors.HexColor('#F1F5F9')
BORDER = colors.HexColor('#CBD5E1')
BORDER_LIGHT = colors.HexColor('#E2E8F0')
WHITE = colors.white

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 1.6 * cm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN

CATEGORY_ORDER = [choice[0] for choice in LapTime.Category.choices]


class _NumberedCanvas(canvas.Canvas):
    """Canvas that renders 'Page X of Y' footers and subtle page chrome."""

    def __init__(self, *args, report_username: str = '', **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict] = []
        self._report_username = report_username

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(total_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages: int):
        page_num = self._pageNumber
        self.saveState()

        # Subtle top rule on continuation pages
        if page_num > 1:
            self.setStrokeColor(ACCENT)
            self.setLineWidth(1.5)
            self.line(MARGIN, PAGE_HEIGHT - 1.0 * cm, MARGIN + 2.2 * cm, PAGE_HEIGHT - 1.0 * cm)
            self.setStrokeColor(BORDER_LIGHT)
            self.setLineWidth(0.5)
            self.line(MARGIN + 2.2 * cm, PAGE_HEIGHT - 1.0 * cm, PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 1.0 * cm)

        # Footer rule and metadata
        footer_y = 1.0 * cm
        self.setStrokeColor(BORDER_LIGHT)
        self.setLineWidth(0.5)
        self.line(MARGIN, footer_y + 3.5 * mm, PAGE_WIDTH - MARGIN, footer_y + 3.5 * mm)

        self.setFont('Helvetica', 7.5)
        self.setFillColor(MUTED)
        left_text = f'RevLine  ·  Pilot Performance Report  ·  {self._report_username}'
        self.drawString(MARGIN, footer_y, left_text)
        self.drawRightString(PAGE_WIDTH - MARGIN, footer_y, f'Page {page_num} of {total_pages}')
        self.restoreState()


def _format_delta_ms(delta_ms: int) -> str:
    """Format a millisecond delta as '+1.240s', '-2.100s', or '0.000s'."""
    if delta_ms == 0:
        return '0.000s'
    sign = '+' if delta_ms > 0 else '-'
    return f'{sign}{abs(delta_ms) / 1000:.3f}s'


def _avg_speed_kmh(length_km, time_ms: int) -> float:
    """Compute average lap speed in km/h from track length and lap time in ms."""
    hours = time_ms / 3_600_000.0
    return float(length_km) / hours


def _compute_category_metrics(laps: list[LapTime], circuit) -> dict:
    """Compute pace, consistency, speed, and daily average metrics for a lap list."""
    times = [lap.time_ms for lap in laps]
    pb_lap = min(laps, key=lambda lap: lap.time_ms)
    avg_ms = round(mean(times))
    median_ms = round(median(times))
    std_dev_ms = round(pstdev(times)) if len(times) > 1 else 0
    avg_vs_pb_ms = avg_ms - pb_lap.time_ms
    pb_speed_kmh = _avg_speed_kmh(circuit.length_km, pb_lap.time_ms)

    by_day: dict = defaultdict(list)
    for lap in laps:
        by_day[lap.session_date].append(lap.time_ms)

    day_summaries = []
    prev_avg = None
    for session_date in sorted(by_day.keys()):
        day_times = by_day[session_date]
        day_avg = round(mean(day_times))
        day_delta = day_avg - prev_avg if prev_avg is not None else None
        day_summaries.append(
            {
                'session_date': session_date,
                'lap_count': len(day_times),
                'best_ms': min(day_times),
                'avg_ms': day_avg,
                'delta_prev_avg_ms': day_delta,
            }
        )
        prev_avg = day_avg

    return {
        'count': len(laps),
        'pb_lap': pb_lap,
        'avg_ms': avg_ms,
        'median_ms': median_ms,
        'std_dev_ms': std_dev_ms,
        'avg_vs_pb_ms': avg_vs_pb_ms,
        'pb_speed_kmh': pb_speed_kmh,
        'dry_count': sum(1 for lap in laps if lap.track_condition == LapTime.TrackCondition.DRY),
        'wet_count': sum(1 for lap in laps if lap.track_condition == LapTime.TrackCondition.WET),
        'day_summaries': day_summaries,
    }


def _build_progression_chart(laps: list[LapTime], pb_lap: LapTime) -> Drawing:
    """Build a compact horizontal progression chart (lower = faster) in pure ReportLab."""
    width = CONTENT_WIDTH
    height = 128
    drawing = Drawing(width, height)

    # Subtle background panel
    drawing.add(
        Line(0, height - 1, width, height - 1, strokeColor=BORDER_LIGHT, strokeWidth=0.5)
    )

    series_points = [(idx, lap.time_ms / 1000.0) for idx, lap in enumerate(laps)]
    pb_index = next(idx for idx, lap in enumerate(laps) if lap.pk == pb_lap.pk)
    pb_seconds = pb_lap.time_ms / 1000.0

    y_values = [pt[1] for pt in series_points]
    y_min = min(y_values)
    y_max = max(y_values)
    if y_max - y_min < 0.2:
        y_pad = 0.5
    else:
        y_pad = max((y_max - y_min) * 0.2, 0.25)

    plot = LinePlot()
    plot.x = 50
    plot.y = 26
    plot.width = width - 66
    plot.height = 78
    plot.data = [series_points, [(pb_index, pb_seconds)]]

    # Main trend line
    plot.lines[0].strokeColor = INK
    plot.lines[0].strokeWidth = 1.6
    plot.lines[0].symbol = makeMarker('FilledCircle')
    plot.lines[0].symbol.fillColor = INK
    plot.lines[0].symbol.strokeColor = WHITE
    plot.lines[0].symbol.strokeWidth = 0.6
    plot.lines[0].symbol.size = 4.2

    # Highlight PB marker in racing red
    plot.lines[1].strokeColor = colors.transparent
    plot.lines[1].strokeWidth = 0
    plot.lines[1].symbol = makeMarker('FilledDiamond')
    plot.lines[1].symbol.fillColor = ACCENT
    plot.lines[1].symbol.strokeColor = WHITE
    plot.lines[1].symbol.strokeWidth = 0.7
    plot.lines[1].symbol.size = 7.0

    plot.xValueAxis.valueMin = -0.25 if len(laps) > 1 else -1
    plot.xValueAxis.valueMax = (len(laps) - 1) + 0.25
    plot.xValueAxis.valueStep = max(1, (len(laps) - 1) // 6) if len(laps) > 7 else 1
    plot.xValueAxis.strokeColor = BORDER
    plot.xValueAxis.tickDown = 3
    plot.xValueAxis.labels.fontName = 'Helvetica'
    plot.xValueAxis.labels.fontSize = 6.5
    plot.xValueAxis.labels.fillColor = MUTED
    plot.xValueAxis.labelTextFormat = lambda val: (
        laps[int(round(val))].session_date.strftime('%b %d')
        if abs(val - round(val)) < 0.01 and 0 <= int(round(val)) < len(laps)
        else ''
    )

    plot.yValueAxis.valueMin = max(0, y_min - y_pad)
    plot.yValueAxis.valueMax = y_max + y_pad
    plot.yValueAxis.visibleGrid = 1
    plot.yValueAxis.gridStrokeColor = BORDER_LIGHT
    plot.yValueAxis.gridStrokeWidth = 0.4
    plot.yValueAxis.strokeColor = BORDER
    plot.yValueAxis.tickLeft = 3
    plot.yValueAxis.labels.fontName = 'Helvetica'
    plot.yValueAxis.labels.fontSize = 6.5
    plot.yValueAxis.labels.fillColor = MUTED
    plot.yValueAxis.labelTextFormat = lambda val: format_ms(round(val * 1000))

    drawing.add(plot)

    # Chart title & legend
    drawing.add(
        String(
            50,
            height - 15,
            'LAP PROGRESSION (lower is faster)',
            fontName='Helvetica-Bold',
            fontSize=6.5,
            fillColor=MUTED,
        )
    )
    legend_text = f'PB: {pb_lap.formatted()}'
    drawing.add(
        String(
            width - 16,
            height - 15,
            legend_text,
            fontName='Helvetica-Bold',
            fontSize=6.8,
            fillColor=ACCENT,
            textAnchor='end',
        )
    )
    diamond_x = width - 16 - (len(legend_text) * 4.0) - 6
    diamond_y = height - 12.6
    drawing.add(
        Polygon(
            points=[
                diamond_x, diamond_y + 3.0,
                diamond_x + 3.0, diamond_y,
                diamond_x, diamond_y - 3.0,
                diamond_x - 3.0, diamond_y,
            ],
            fillColor=ACCENT,
            strokeColor=ACCENT,
            strokeWidth=0,
        )
    )

    return drawing


def _build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        'brand': ParagraphStyle(
            'Brand',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=20,
            leading=22,
            textColor=WHITE,
        ),
        'brand_sub': ParagraphStyle(
            'BrandSub',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor('#CBD5E1'),
        ),
        'banner_meta': ParagraphStyle(
            'BannerMeta',
            parent=base['Normal'],
            fontName='Helvetica',
            fontSize=8,
            leading=11.5,
            textColor=colors.HexColor('#E2E8F0'),
            alignment=TA_RIGHT,
        ),
        'kpi_label': ParagraphStyle(
            'KpiLabel',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=6.5,
            leading=8.5,
            textColor=MUTED,
        ),
        'kpi_value': ParagraphStyle(
            'KpiValue',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=15,
            leading=18,
            textColor=INK,
        ),
        'kpi_value_accent': ParagraphStyle(
            'KpiValueAccent',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=15,
            leading=18,
            textColor=ACCENT,
        ),
        'kpi_sub': ParagraphStyle(
            'KpiSub',
            parent=base['Normal'],
            fontName='Helvetica',
            fontSize=7.2,
            leading=9.5,
            textColor=MUTED,
        ),
        'section_title': ParagraphStyle(
            'SectionTitle',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=15,
            textColor=INK,
        ),
        'section_meta': ParagraphStyle(
            'SectionMeta',
            parent=base['Normal'],
            fontName='Helvetica',
            fontSize=8,
            leading=10,
            textColor=MUTED,
        ),
        'cat_title': ParagraphStyle(
            'CatTitle',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9.5,
            leading=12,
            textColor=INK,
        ),
        'cat_metrics': ParagraphStyle(
            'CatMetrics',
            parent=base['Normal'],
            fontName='Helvetica',
            fontSize=7.6,
            leading=10,
            textColor=SLATE,
        ),
        'cell': ParagraphStyle(
            'Cell',
            parent=base['Normal'],
            fontName='Helvetica',
            fontSize=7.6,
            leading=9.8,
            textColor=INK,
            alignment=TA_LEFT,
        ),
        'cell_muted': ParagraphStyle(
            'CellMuted',
            parent=base['Normal'],
            fontName='Helvetica',
            fontSize=7.4,
            leading=9.5,
            textColor=MUTED,
            alignment=TA_LEFT,
        ),
        'cell_bold': ParagraphStyle(
            'CellBold',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=7.6,
            leading=9.8,
            textColor=INK,
            alignment=TA_LEFT,
        ),
        'cell_pb': ParagraphStyle(
            'CellPB',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=7.4,
            leading=9.5,
            textColor=ACCENT,
            alignment=TA_CENTER,
        ),
        'cell_green': ParagraphStyle(
            'CellGreen',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=7.4,
            leading=9.5,
            textColor=GREEN,
            alignment=TA_RIGHT,
        ),
        'th': ParagraphStyle(
            'TH',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=7,
            leading=9,
            textColor=WHITE,
            alignment=TA_LEFT,
        ),
        'th_center': ParagraphStyle(
            'THCenter',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=7,
            leading=9,
            textColor=WHITE,
            alignment=TA_CENTER,
        ),
        'th_right': ParagraphStyle(
            'THRight',
            parent=base['Normal'],
            fontName='Helvetica-Bold',
            fontSize=7,
            leading=9,
            textColor=WHITE,
            alignment=TA_RIGHT,
        ),
        'empty': ParagraphStyle(
            'Empty',
            parent=base['Normal'],
            fontName='Helvetica',
            fontSize=9.5,
            leading=14,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
    }


def _build_header_banner(user, circuit, generated_at: datetime, styles: dict) -> Table:
    scope_label = circuit.name if circuit else 'All Circuits'
    email_line = f'<br/>{escape(user.email)}' if user.email else ''
    right_html = (
        f'<b>{escape(scope_label)}</b><br/>'
        f'Pilot: {escape(user.username)}{email_line}<br/>'
        f'Generated: {generated_at.strftime("%Y-%m-%d %H:%M UTC")}'
    )
    banner = Table(
        [
            [
                [
                    Paragraph('REVLINE', styles['brand']),
                    Spacer(1, 2),
                    Paragraph('PILOT PERFORMANCE REPORT', styles['brand_sub']),
                ],
                Paragraph(right_html, styles['banner_meta']),
            ]
        ],
        colWidths=[CONTENT_WIDTH * 0.52, CONTENT_WIDTH * 0.48],
    )
    banner.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, -1), INK),
                ('LINEBEFORE', (0, 0), (0, -1), 4, ACCENT),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (0, -1), 14),
                ('RIGHTPADDING', (1, 0), (1, -1), 14),
                ('TOPPADDING', (0, 0), (-1, -1), 14),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 14),
            ]
        )
    )
    return banner


def _build_kpi_strip(all_laps: list[LapTime], circuit, styles: dict) -> Table:
    total = len(all_laps)
    dry_count = sum(1 for lap in all_laps if lap.track_condition == LapTime.TrackCondition.DRY)
    wet_count = total - dry_count
    best_lap = min(all_laps, key=lambda lap: lap.time_ms) if all_laps else None

    by_day: dict = defaultdict(list)
    for lap in all_laps:
        by_day[lap.session_date].append(lap.time_ms)

    if by_day:
        latest_day = max(by_day.keys())
        latest_avg = format_ms(round(mean(by_day[latest_day])))
        day_lap_count = len(by_day[latest_day])
        latest_sub = f'{latest_day.isoformat()} ({day_lap_count} lap{"s" if day_lap_count != 1 else ""})'
    else:
        latest_avg = '—'
        latest_sub = 'No sessions yet'

    circuits_count = len({lap.circuit_id for lap in all_laps})
    track_days_count = len(by_day)

    if circuit:
        card4_label = 'TRACK DAYS'
        card4_value = str(track_days_count)
        card4_sub = f'{dry_count} dry · {wet_count} wet'
    else:
        card4_label = 'CIRCUITS RIDDEN'
        card4_value = str(circuits_count)
        card4_sub = f'{track_days_count} track day' + ('s' if track_days_count != 1 else '')

    best_value = best_lap.formatted() if best_lap else '—'
    best_sub = (
        f'{escape(best_lap.circuit.name)} · {escape(best_lap.category)}'
        if best_lap
        else 'No laps recorded'
    )

    cards = [
        [
            [
                Paragraph('TOTAL LAPS', styles['kpi_label']),
                Spacer(1, 2),
                Paragraph(str(total), styles['kpi_value']),
                Spacer(1, 2),
                Paragraph(f'{dry_count} dry · {wet_count} wet', styles['kpi_sub']),
            ],
            [
                Paragraph('PERSONAL BEST', styles['kpi_label']),
                Spacer(1, 2),
                Paragraph(best_value, styles['kpi_value_accent']),
                Spacer(1, 2),
                Paragraph(best_sub, styles['kpi_sub']),
            ],
            [
                Paragraph('LATEST DAY AVG', styles['kpi_label']),
                Spacer(1, 2),
                Paragraph(latest_avg, styles['kpi_value']),
                Spacer(1, 2),
                Paragraph(latest_sub, styles['kpi_sub']),
            ],
            [
                Paragraph(card4_label, styles['kpi_label']),
                Spacer(1, 2),
                Paragraph(card4_value, styles['kpi_value']),
                Spacer(1, 2),
                Paragraph(card4_sub, styles['kpi_sub']),
            ],
        ]
    ]

    col_w = CONTENT_WIDTH / 4.0
    table = Table(cards, colWidths=[col_w] * 4)
    table.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, -1), SURFACE),
                ('BOX', (0, 0), (-1, -1), 0.6, BORDER),
                ('INNERGRID', (0, 0), (-1, -1), 0.6, BORDER_LIGHT),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
                ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
            ]
        )
    )
    return table


def _get_rank_label(user, circuit_obj, category: str) -> str:
    board = get_leaderboard(circuit_obj, category)
    if not board:
        return '—'
    for entry in board:
        if entry['user'].pk == user.pk:
            return f"#{entry['rank']}/{len(board)}"
    return '—'


def _build_overview_table(user, grouped_entries: list[dict], styles: dict) -> Table:
    rows = [
        [
            Paragraph('CIRCUIT', styles['th']),
            Paragraph('CATEGORY', styles['th']),
            Paragraph('LAPS', styles['th_center']),
            Paragraph('PB', styles['th_right']),
            Paragraph('AVG', styles['th_right']),
            Paragraph('STD DEV', styles['th_right']),
            Paragraph('PB SPEED', styles['th_right']),
            Paragraph('RANK', styles['th_center']),
        ]
    ]

    for item in grouped_entries:
        m = item['metrics']
        std_text = f'±{m["std_dev_ms"] / 1000:.2f}s' if m['count'] > 1 else '—'
        speed_text = f'{m["pb_speed_kmh"]:.1f} km/h'

        rows.append(
            [
                Paragraph(escape(item['circuit'].name), styles['cell_bold']),
                Paragraph(escape(item['category']), styles['cell']),
                Paragraph(str(m['count']), ParagraphStyle('Center', parent=styles['cell'], alignment=TA_CENTER)),
                Paragraph(m['pb_lap'].formatted(), ParagraphStyle('RPB', parent=styles['cell_bold'], textColor=ACCENT, alignment=TA_RIGHT)),
                Paragraph(format_ms(m['avg_ms']), ParagraphStyle('RAvg', parent=styles['cell'], alignment=TA_RIGHT)),
                Paragraph(std_text, ParagraphStyle('RStd', parent=styles['cell_muted'], alignment=TA_RIGHT)),
                Paragraph(speed_text, ParagraphStyle('RSpd', parent=styles['cell'], alignment=TA_RIGHT)),
                Paragraph(item['rank_label'], ParagraphStyle('Rank', parent=styles['cell_bold'], alignment=TA_CENTER)),
            ]
        )

    col_widths = [
        CONTENT_WIDTH * 0.29,
        CONTENT_WIDTH * 0.15,
        CONTENT_WIDTH * 0.065,
        CONTENT_WIDTH * 0.095,
        CONTENT_WIDTH * 0.095,
        CONTENT_WIDTH * 0.095,
        CONTENT_WIDTH * 0.125,
        CONTENT_WIDTH * 0.085,
    ]
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ('BACKGROUND', (0, 0), (-1, 0), SLATE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 5.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5.5),
        ('LINEBELOW', (0, 0), (-1, -1), 0.4, BORDER_LIGHT),
        ('BOX', (0, 0), (-1, -1), 0.5, BORDER),
    ]
    for r_idx in range(1, len(rows)):
        if r_idx % 2 == 0:
            style_cmds.append(('BACKGROUND', (0, r_idx), (-1, r_idx), SURFACE))
    table.setStyle(TableStyle(style_cmds))
    return table


def _build_laps_table(laps: list[LapTime], pb_lap: LapTime, styles: dict) -> Table:
    rows = [
        [
            Paragraph('#', styles['th_center']),
            Paragraph('DATE', styles['th']),
            Paragraph('TIME', styles['th_right']),
            Paragraph('GAP TO PB', styles['th_center']),
            Paragraph('COND.', styles['th_center']),
            Paragraph('BIKE', styles['th']),
            Paragraph('TECHNICAL NOTES', styles['th']),
        ]
    ]

    pb_row_indices: list[int] = []
    for idx, lap in enumerate(laps, start=1):
        is_pb = lap.pk == pb_lap.pk
        if is_pb:
            pb_row_indices.append(idx)
            delta_cell = Paragraph('PB', styles['cell_pb'])
            time_cell = Paragraph(
                lap.formatted(),
                ParagraphStyle('TimePB', parent=styles['cell_bold'], textColor=ACCENT, alignment=TA_RIGHT),
            )
        else:
            delta_cell = Paragraph(
                _format_delta_ms(lap.time_ms - pb_lap.time_ms),
                ParagraphStyle('Delta', parent=styles['cell_muted'], alignment=TA_CENTER),
            )
            time_cell = Paragraph(
                lap.formatted(),
                ParagraphStyle('TimeNorm', parent=styles['cell_bold'], alignment=TA_RIGHT),
            )

        notes_text = escape(lap.notes).replace('\n', '<br/>') if lap.notes else '—'
        bike_text = escape(lap.bike_model) if lap.bike_model else '—'

        rows.append(
            [
                Paragraph(str(idx), ParagraphStyle('Idx', parent=styles['cell_muted'], alignment=TA_CENTER)),
                Paragraph(lap.session_date.isoformat(), styles['cell']),
                time_cell,
                delta_cell,
                Paragraph(lap.get_track_condition_display(), ParagraphStyle('Cond', parent=styles['cell'], alignment=TA_CENTER)),
                Paragraph(bike_text, styles['cell']),
                Paragraph(notes_text, styles['cell'] if lap.notes else styles['cell_muted']),
            ]
        )

    col_widths = [
        CONTENT_WIDTH * 0.05,
        CONTENT_WIDTH * 0.13,
        CONTENT_WIDTH * 0.115,
        CONTENT_WIDTH * 0.11,
        CONTENT_WIDTH * 0.085,
        CONTENT_WIDTH * 0.18,
        CONTENT_WIDTH * 0.33,
    ]
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ('BACKGROUND', (0, 0), (-1, 0), INK),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 4.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
        ('LINEBELOW', (0, 0), (-1, -1), 0.4, BORDER_LIGHT),
        ('BOX', (0, 0), (-1, -1), 0.5, BORDER),
    ]
    for r_idx in range(1, len(rows)):
        if r_idx in pb_row_indices:
            style_cmds.append(('BACKGROUND', (0, r_idx), (-1, r_idx), ACCENT_SOFT))
        elif r_idx % 2 == 0:
            style_cmds.append(('BACKGROUND', (0, r_idx), (-1, r_idx), SURFACE))
    table.setStyle(TableStyle(style_cmds))
    return table


def _build_track_day_table(day_summaries: list[dict], styles: dict) -> Table:
    rows = [
        [
            Paragraph('TRACK DAY', styles['th']),
            Paragraph('LAPS', styles['th_center']),
            Paragraph('BEST OF DAY', styles['th_right']),
            Paragraph('DAY AVERAGE', styles['th_right']),
            Paragraph('VS PREV. DAY AVG', styles['th_right']),
        ]
    ]
    for day in day_summaries:
        delta = day['delta_prev_avg_ms']
        if delta is None:
            delta_para = Paragraph('Baseline', ParagraphStyle('Base', parent=styles['cell_muted'], alignment=TA_RIGHT))
        elif delta < 0:
            delta_para = Paragraph(_format_delta_ms(delta), styles['cell_green'])
        else:
            delta_para = Paragraph(_format_delta_ms(delta), ParagraphStyle('Slow', parent=styles['cell_muted'], alignment=TA_RIGHT))

        rows.append(
            [
                Paragraph(day['session_date'].isoformat(), styles['cell_bold']),
                Paragraph(str(day['lap_count']), ParagraphStyle('DLaps', parent=styles['cell'], alignment=TA_CENTER)),
                Paragraph(format_ms(day['best_ms']), ParagraphStyle('DBest', parent=styles['cell'], alignment=TA_RIGHT)),
                Paragraph(format_ms(day['avg_ms']), ParagraphStyle('DAvg', parent=styles['cell_bold'], alignment=TA_RIGHT)),
                delta_para,
            ]
        )

    col_widths = [
        CONTENT_WIDTH * 0.24,
        CONTENT_WIDTH * 0.12,
        CONTENT_WIDTH * 0.20,
        CONTENT_WIDTH * 0.20,
        CONTENT_WIDTH * 0.24,
    ]
    table = Table(rows, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ('BACKGROUND', (0, 0), (-1, 0), SLATE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LINEBELOW', (0, 0), (-1, -1), 0.4, BORDER_LIGHT),
        ('BOX', (0, 0), (-1, -1), 0.5, BORDER),
    ]
    for r_idx in range(1, len(rows)):
        if r_idx % 2 == 0:
            style_cmds.append(('BACKGROUND', (0, r_idx), (-1, r_idx), SURFACE))
    table.setStyle(TableStyle(style_cmds))
    return table


def build_pilot_report(user, circuit=None) -> bytes:
    """Generate a downloadable PDF performance report for a pilot."""
    qs = (
        LapTime.objects.filter(user=user)
        .select_related('circuit')
        .order_by('circuit__name', 'session_date', 'id')
    )
    if circuit is not None:
        qs = qs.filter(circuit=circuit)

    all_laps = list(qs)
    generated_at = datetime.now(timezone.utc)
    styles = _build_styles()

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=1.4 * cm,
        bottomMargin=1.8 * cm,
        title=f'RevLine Pilot Report - {user.username}',
        author='RevLine',
    )

    story = [
        _build_header_banner(user, circuit, generated_at, styles),
        Spacer(1, 12),
        _build_kpi_strip(all_laps, circuit, styles),
        Spacer(1, 16),
    ]

    if not all_laps:
        empty_box = Table(
            [
                [
                    Paragraph(
                        'No lap times recorded yet for this selection.<br/>'
                        'Add laps in RevLine to unlock performance analysis, progression charts, and track-day trends.',
                        styles['empty'],
                    )
                ]
            ],
            colWidths=[CONTENT_WIDTH],
        )
        empty_box.setStyle(
            TableStyle(
                [
                    ('BACKGROUND', (0, 0), (-1, -1), SURFACE),
                    ('BOX', (0, 0), (-1, -1), 0.6, BORDER),
                    ('TOPPADDING', (0, 0), (-1, -1), 28),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 28),
                    ('LEFTPADDING', (0, 0), (-1, -1), 20),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 20),
                ]
            )
        )
        story.append(empty_box)
    else:
        # Group laps by circuit -> category
        circuits_map: dict = {}
        laps_by_circuit_cat: dict = defaultdict(lambda: defaultdict(list))
        for lap in all_laps:
            circuits_map[lap.circuit_id] = lap.circuit
            laps_by_circuit_cat[lap.circuit_id][lap.category].append(lap)

        grouped_entries = []
        for circuit_id in sorted(circuits_map.keys(), key=lambda cid: circuits_map[cid].name):
            c_obj = circuits_map[circuit_id]
            for cat in CATEGORY_ORDER:
                cat_laps = laps_by_circuit_cat[circuit_id].get(cat)
                if not cat_laps:
                    continue
                grouped_entries.append(
                    {
                        'circuit': c_obj,
                        'category': cat,
                        'laps': cat_laps,
                        'metrics': _compute_category_metrics(cat_laps, c_obj),
                        'rank_label': _get_rank_label(user, c_obj, cat),
                    }
                )

        # Performance overview table
        story.append(Paragraph('Performance Overview', styles['section_title']))
        story.append(Spacer(1, 5))
        story.append(_build_overview_table(user, grouped_entries, styles))
        story.append(Spacer(1, 18))

        # Detailed circuit sections
        current_circuit_id = None
        for entry in grouped_entries:
            c_obj = entry['circuit']
            cat = entry['category']
            cat_laps = entry['laps']
            m = entry['metrics']

            if c_obj.pk != current_circuit_id:
                current_circuit_id = c_obj.pk
                story.append(
                    KeepTogether(
                        [
                            Paragraph(escape(c_obj.name), styles['section_title']),
                            Paragraph(
                                f'{escape(c_obj.country)}  ·  {c_obj.length_km} km  ·  '
                                f'Coords: {c_obj.latitude:.4f}, {c_obj.longitude:.4f}',
                                styles['section_meta'],
                            ),
                            Spacer(1, 3),
                            HRFlowable(width='100%', thickness=1.2, color=ACCENT, spaceAfter=8),
                        ]
                    )
                )

            # Category analytics bar
            if m['count'] >= 2:
                metrics_html = (
                    f'PB: <b><font color="#DC2626">{m["pb_lap"].formatted()}</font></b>  ·  '
                    f'Avg: <b>{format_ms(m["avg_ms"])}</b>  ·  '
                    f'Median: <b>{format_ms(m["median_ms"])}</b>  ·  '
                    f'Std Dev: <b>±{m["std_dev_ms"] / 1000:.2f}s</b>  ·  '
                    f'Avg vs PB: <b>{_format_delta_ms(m["avg_vs_pb_ms"])}</b>  ·  '
                    f'PB Speed: <b>{m["pb_speed_kmh"]:.1f} km/h</b>'
                )
            else:
                metrics_html = (
                    f'PB: <b><font color="#DC2626">{m["pb_lap"].formatted()}</font></b>  ·  '
                    f'PB Speed: <b>{m["pb_speed_kmh"]:.1f} km/h</b>  ·  '
                    f'1 lap recorded'
                )

            rank_html = f'Leaderboard: <b>{escape(entry["rank_label"])}</b>'
            cat_header = Table(
                [
                    [
                        Paragraph(escape(cat), styles['cat_title']),
                        Paragraph(rank_html, ParagraphStyle('RankRight', parent=styles['cat_metrics'], alignment=TA_RIGHT)),
                    ],
                    [
                        Paragraph(metrics_html, styles['cat_metrics']),
                        Paragraph('', styles['cat_metrics']),
                    ],
                ],
                colWidths=[CONTENT_WIDTH * 0.78, CONTENT_WIDTH * 0.22],
            )
            cat_header.setStyle(
                TableStyle(
                    [
                        ('SPAN', (0, 1), (1, 1)),
                        ('BACKGROUND', (0, 0), (-1, -1), SURFACE_ALT),
                        ('LINEBEFORE', (0, 0), (0, -1), 3, SLATE),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('LEFTPADDING', (0, 0), (-1, -1), 8),
                        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                        ('TOPPADDING', (0, 0), (-1, 0), 5),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 1),
                        ('TOPPADDING', (0, 1), (-1, 1), 1),
                        ('BOTTOMPADDING', (0, 1), (-1, 1), 5),
                    ]
                )
            )

            header_block = [cat_header, Spacer(1, 6)]
            if m['count'] >= 2:
                header_block.append(_build_progression_chart(cat_laps, m['pb_lap']))
                header_block.append(Spacer(1, 6))

            story.append(KeepTogether(header_block))
            story.append(_build_laps_table(cat_laps, m['pb_lap'], styles))
            story.append(Spacer(1, 8))

            if len(m['day_summaries']) >= 2:
                story.append(
                    KeepTogether(
                        [
                            Paragraph(
                                'TRACK-DAY PROGRESSION',
                                ParagraphStyle('SubLabel', parent=styles['kpi_label'], spaceAfter=3),
                            ),
                            _build_track_day_table(m['day_summaries'], styles),
                        ]
                    )
                )
                story.append(Spacer(1, 10))

            story.append(Spacer(1, 8))

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: _NumberedCanvas(
            *args,
            report_username=user.username,
            **kwargs,
        ),
    )
    return buffer.getvalue()
