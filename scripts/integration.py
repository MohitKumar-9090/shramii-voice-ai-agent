"""Render the one-page handoff specification. Run from repository root."""

from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

Path("docs").mkdir(exist_ok=True)
c = canvas.Canvas("docs/integration.pdf", pagesize=A4)
W, H = A4
c.setTitle("Repair booking integration | Mohit Kumar")
c.setAuthor("Mohit Kumar")
ink = "#142E36"
teal = "#086451"
sub = "#3F5B63"


def box(x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.roundRect(x, H - y - h, w, h, 8, stroke=0, fill=1)


def label(x, y, s, size=10, bold=False, color=ink):
    c.setFillColor(HexColor(color))
    c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    c.drawString(x, H - y, s)


def rule(y):
    c.setStrokeColor(HexColor("#CEDFDD"))
    c.line(35, H - y, W - 35, H - y)


def paragraph(x, y, s, width=239, size=10.3):
    for line in simpleSplit(s, "Helvetica", size, width):
        label(x, y, line, size, False, sub)
        y += 14
    return y


label(
    35,
    40,
    "SHRAMII    /    ENGINEERING                                     INTEGRATION DESIGN     01",
    10,
    True,
    teal,
)
label(35, 77, "Connecting a repair booking platform", 25, True)
label(
    35,
    99,
    "Proposed interface for existing bookings, simulated calls and dispatcher review",
    11,
    False,
    sub,
)
rule(116)
label(35, 139, "SYSTEM BOUNDARY", 9, True, teal)
for i, (head, a, b, color) in enumerate(
    [
        ("Booking platform", "External visit IDs", "Proposed webhooks", "#E9EFF6"),
        (
            "FastAPI + LangGraph",
            "Call > detail > decision",
            "FAQ or human review",
            "#D9F3E7",
        ),
        ("Data services", "PostgreSQL bookings", "MongoDB workflows", "#EDF1F2"),
    ]
):
    x = 35 + 181 * i
    box(x, 153, 162, 73, color)
    label(x + 11, 174, head, 11, True)
    label(x + 11, 192, a, 9.5, False, sub)
    label(x + 11, 207, b, 9.5, False, sub)
    if i < 2:
        label(x + 163, 193, "<>", 13, True, teal)
label(
    35,
    246,
    "Incoming visit events  >  verify and match  >  run a turn  >  commit  >  send outcome",
    10,
    True,
)
rule(264)


def column(x, title, sections):
    label(x, 290, title, 11, True, teal)
    y = 319
    for h, t in sections:
        label(x, y, h, 12, True)
        y = paragraph(x, y + 18, t) + 19
    return y


a = column(
    35,
    "01    IMPLEMENTED IN THE DEMO",
    [
        (
            "Calls and routing",
            "POST /api/calls accepts a visit ID, event UUID, kind and reply. The graph validates consent, asks for missing facts and checks policy matches. GET /api/schedule lists assignments.",
        ),
        (
            "Transactional record",
            "PostgreSQL joins customers and preferences to visits, technicians, availability, schedule and waitlist. An advisory lock serializes writes. A composite unique key prevents double booking.",
        ),
        (
            "Recovery and traceability",
            "Responses and escalations commit with the booking. A repeated event returns its saved result. MongoDB workflows stores transcripts, JSON, sources and logs by event ID. Unsent rows stay queued for replay.",
        ),
        (
            "Operator decisions",
            "Unknown prices, parsing failures and hazards pause automation. A human records a resolution under /api/escalations/{id}/resolve. Opt-outs remain active after resolution.",
        ),
    ],
)
b = column(
    310,
    "02    PROPOSED PLATFORM ADAPTER",
    [
        (
            "Receive and authenticate",
            "POST /hooks/visits receives visit.created, changed or cancelled. Verify the signed body and timestamp. Map tenant and external visit ID to a local ID. Use scoped OAuth for outbound requests.",
        ),
        (
            "Reconcile and notify",
            "GET /visits/{id} refreshes stale records. PATCH the booking with its version. Publish visit.confirmed, moved, cancelled or review.opened to a signed outcome webhook after commit.",
        ),
        (
            "Deduplicate and retry",
            "Store a unique tenant + event ID and payload digest. Acknowledge duplicates and reject mismatches. On timeout or database failure, retry the same ID with backoff and jitter. Quarantine repeated failures.",
        ),
        (
            "Monitor and recover",
            "Correlate event, visit and trace IDs. Alert on queue age, urgent reviews and model errors. Send malformed output to staff. Redact customer data before exporting traces.",
        ),
    ],
)
assert max(a, b) < 750, (a, b)
box(35, 746, 525, 48, "#E8F5F0")
label(47, 765, "Scope", 10, True, teal)
label(
    47,
    781,
    "The public demo replays mock turns in isolation. Durable writes run in the local deployment.",
    10,
)
label(35, 818, "MOHIT KUMAR    /    VOICE AI AGENT", 9, True, teal)
label(535, 818, "1 / 1", 9, True, teal)
c.save()
