"""Generates the CT Intake Platform demo PowerPoint presentation.

Creates an executive-level slide deck with diagrams, workflow visuals,
and technical architecture details for the AI-powered intake system.

Usage:
    python generate_pptx.py
    # Output: ct-intake-demo.pptx in the same directory
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import os

# ── Brand Colors ──
WF_RED = RGBColor(0xCC, 0x00, 0x00)
WF_DARK_RED = RGBColor(0xA3, 0x00, 0x00)
WF_GOLD = RGBColor(0xFF, 0xCD, 0x41)
DARK_BG = RGBColor(0x1A, 0x1A, 0x2E)
DARKER_BG = RGBColor(0x0F, 0x0F, 0x1A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_GRAY = RGBColor(0xE0, 0xE0, 0xE0)
MUTED = RGBColor(0x88, 0x92, 0xA0)
CARD_BG = RGBColor(0x24, 0x24, 0x3A)
CARD_BORDER = RGBColor(0x33, 0x33, 0x50)
BLUE = RGBColor(0x3B, 0x82, 0xF6)
GREEN = RGBColor(0x22, 0xC5, 0x5E)
PURPLE = RGBColor(0xA8, 0x55, 0xF7)
YELLOW = RGBColor(0xFB, 0xBF, 0x24)
RED_ERROR = RGBColor(0xEF, 0x44, 0x44)
PINK = RGBColor(0xEC, 0x48, 0x99)
TRANSPARENT_RED = RGBColor(0x2E, 0x1A, 0x1A)
TRANSPARENT_BLUE = RGBColor(0x1A, 0x22, 0x2E)
TRANSPARENT_GREEN = RGBColor(0x1A, 0x2E, 0x1E)
TRANSPARENT_YELLOW = RGBColor(0x2E, 0x2A, 0x1A)
TRANSPARENT_PURPLE = RGBColor(0x24, 0x1A, 0x2E)

SLIDE_WIDTH = Inches(13.333)
SLIDE_HEIGHT = Inches(7.5)


def set_slide_bg(slide, color=DARK_BG):
    """Sets the background color of a slide."""
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_accent_bar(slide, left=Inches(0.7), top=Inches(0.6), width=Inches(0.8)):
    """Adds a small red accent bar at the top of a content slide."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, left, top, width, Pt(4),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = WF_RED
    shape.line.fill.background()


def add_text_box(slide, left, top, width, height, text, font_size=14,
                 color=LIGHT_GRAY, bold=False, alignment=PP_ALIGN.LEFT,
                 font_name="Segoe UI"):
    """Adds a text box with a single styled text run."""
    txbox = slide.shapes.add_textbox(left, top, width, height)
    tf = txbox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = alignment
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.name = font_name
    return txbox


def add_rounded_rect(slide, left, top, width, height,
                     fill_color=CARD_BG, border_color=CARD_BORDER):
    """Adds a rounded rectangle card shape."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height,
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1)
    # Adjust corner rounding
    shape.adjustments[0] = 0.05
    return shape


def add_circle(slide, left, top, size, fill_color=WF_RED, text="",
               text_color=WHITE, font_size=14):
    """Adds a circle with centered text."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, left, top, size, size,
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    if text:
        tf = shape.text_frame
        tf.word_wrap = False
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = text
        run.font.size = Pt(font_size)
        run.font.color.rgb = text_color
        run.font.bold = True
        run.font.name = "Segoe UI"
        tf.paragraphs[0].space_before = Pt(0)
        tf.paragraphs[0].space_after = Pt(0)
    return shape


def add_arrow(slide, start_left, start_top, end_left, end_top, color=MUTED):
    """Adds a connector arrow between two points."""
    connector = slide.shapes.add_connector(
        1,  # straight connector
        start_left, start_top, end_left, end_top,
    )
    connector.line.color.rgb = color
    connector.line.width = Pt(1.5)
    # Add arrowhead
    connector.end_style = 2  # triangle arrowhead
    return connector


def build_rich_text(tf, items, default_size=12):
    """Builds a text frame with multiple styled runs.

    Args:
        tf: The text frame to populate.
        items: List of tuples (text, color, bold, font_size) or dicts.
    """
    tf.word_wrap = True
    for i, item in enumerate(items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()

        if isinstance(item, dict):
            p.alignment = item.get("align", PP_ALIGN.LEFT)
            p.space_before = Pt(item.get("space_before", 2))
            p.space_after = Pt(item.get("space_after", 2))
            for run_data in item.get("runs", []):
                run = p.add_run()
                run.text = run_data.get("text", "")
                run.font.size = Pt(run_data.get("size", default_size))
                run.font.color.rgb = run_data.get("color", LIGHT_GRAY)
                run.font.bold = run_data.get("bold", False)
                run.font.name = run_data.get("font", "Segoe UI")
        elif isinstance(item, tuple):
            text, color, bold = item[0], item[1], item[2] if len(item) > 2 else False
            size = item[3] if len(item) > 3 else default_size
            p.space_before = Pt(2)
            p.space_after = Pt(2)
            run = p.add_run()
            run.text = text
            run.font.size = Pt(size)
            run.font.color.rgb = color
            run.font.bold = bold
            run.font.name = "Segoe UI"


# ═══════════════════════════════════════════════════════════════════
# SLIDE BUILDERS
# ═══════════════════════════════════════════════════════════════════


def slide_title(prs):
    """Slide 1: Title slide."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    set_slide_bg(slide, DARKER_BG)

    # Red accent bar centered
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(6.15), Inches(2.0), Inches(1.0), Pt(4),
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = WF_RED
    bar.line.fill.background()

    add_text_box(
        slide, Inches(1), Inches(1.5), Inches(11.3), Inches(0.4),
        "WELLS FARGO  \u00b7  CORPORATE TECHNOLOGY",
        font_size=11, color=MUTED, bold=True, alignment=PP_ALIGN.CENTER,
    )

    add_text_box(
        slide, Inches(1), Inches(2.4), Inches(11.3), Inches(1.2),
        "CT Intake Platform",
        font_size=44, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER,
    )

    add_text_box(
        slide, Inches(2.5), Inches(3.5), Inches(8.3), Inches(0.6),
        "AI-Powered Conversational Intake System",
        font_size=20, color=MUTED, alignment=PP_ALIGN.CENTER,
    )

    # Pill badges
    pills = [
        ("Agentic AI", WF_RED),
        ("Google Gemini", WF_GOLD),
        ("Real-Time Streaming", BLUE),
    ]
    pill_start = Inches(3.8)
    for i, (label, color) in enumerate(pills):
        left = pill_start + Inches(i * 2.1)
        shape = add_rounded_rect(
            slide, left, Inches(4.5), Inches(1.9), Inches(0.45),
            fill_color=CARD_BG, border_color=CARD_BORDER,
        )
        # Dot
        dot = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, left + Inches(0.2), Inches(4.62), Pt(8), Pt(8),
        )
        dot.fill.solid()
        dot.fill.fore_color.rgb = color
        dot.line.fill.background()
        # Label
        add_text_box(
            slide, left + Inches(0.45), Inches(4.52), Inches(1.4), Inches(0.35),
            label, font_size=11, color=LIGHT_GRAY,
        )


def slide_problem_solution(prs):
    """Slide 2: Problem & Solution."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, DARK_BG)
    add_accent_bar(slide)

    add_text_box(slide, Inches(0.7), Inches(0.75), Inches(5), Inches(0.3),
                 "THE OPPORTUNITY", font_size=11, color=WF_GOLD, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.05), Inches(10), Inches(0.5),
                 "From Static Forms to Intelligent Conversations",
                 font_size=28, color=WHITE, bold=True)

    # Today column
    add_text_box(slide, Inches(0.7), Inches(1.85), Inches(2), Inches(0.3),
                 "TODAY", font_size=12, color=RED_ERROR, bold=True)
    today_card = add_rounded_rect(
        slide, Inches(0.7), Inches(2.2), Inches(5.7), Inches(4.5),
        fill_color=CARD_BG, border_color=RGBColor(0x50, 0x20, 0x20),
    )
    today_items = [
        "\u2717  Static forms with no guidance \u2014 users guess at what\u2019s needed",
        "\u2717  Incomplete submissions create back-and-forth delays",
        "\u2717  No validation until after submission \u2014 errors caught too late",
        "\u2717  Manual triage and routing by intake teams",
        "\u2717  No assistance for users who are unsure how to answer",
    ]
    for i, item in enumerate(today_items):
        add_text_box(
            slide, Inches(1.0), Inches(2.5 + i * 0.7), Inches(5.2), Inches(0.6),
            item, font_size=13, color=LIGHT_GRAY,
        )

    # With CT Intake column
    add_text_box(slide, Inches(6.9), Inches(1.85), Inches(4), Inches(0.3),
                 "WITH CT INTAKE PLATFORM", font_size=12, color=GREEN, bold=True)
    solution_card = add_rounded_rect(
        slide, Inches(6.9), Inches(2.2), Inches(5.7), Inches(4.5),
        fill_color=CARD_BG, border_color=RGBColor(0x20, 0x50, 0x20),
    )
    solution_items = [
        "\u2713  Conversational AI guides users through each question",
        "\u2713  Real-time validation ensures quality before submission",
        "\u2713  Intelligent help when users are stuck \u2014 not rejection",
        "\u2713  Auto-submission to Jira / ServiceNow with structured data",
        "\u2713  YAML-driven \u2014 new products need zero code changes",
    ]
    for i, item in enumerate(solution_items):
        add_text_box(
            slide, Inches(7.2), Inches(2.5 + i * 0.7), Inches(5.2), Inches(0.6),
            item, font_size=13, color=LIGHT_GRAY,
        )


def slide_architecture(prs):
    """Slide 3: System Architecture diagram."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, DARK_BG)
    add_accent_bar(slide)

    add_text_box(slide, Inches(0.7), Inches(0.75), Inches(5), Inches(0.3),
                 "ARCHITECTURE", font_size=11, color=WF_GOLD, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.05), Inches(10), Inches(0.5),
                 "System Overview", font_size=28, color=WHITE, bold=True)

    # ── Frontend Box ──
    fe_box = add_rounded_rect(
        slide, Inches(0.5), Inches(1.9), Inches(3.2), Inches(5.0),
        fill_color=TRANSPARENT_BLUE, border_color=BLUE,
    )
    add_text_box(slide, Inches(0.5), Inches(2.05), Inches(3.2), Inches(0.3),
                 "FRONTEND", font_size=13, color=BLUE, bold=True,
                 alignment=PP_ALIGN.CENTER)
    add_text_box(slide, Inches(0.5), Inches(2.35), Inches(3.2), Inches(0.3),
                 "React + TypeScript", font_size=10, color=MUTED,
                 alignment=PP_ALIGN.CENTER)

    fe_items = ["Chat Window UI", "Inline Controls (Dropdown, Multi-Select)",
                "Progress & Step Indicators", "Review + Submit / Save",
                "Zustand State Management"]
    for i, item in enumerate(fe_items):
        add_rounded_rect(
            slide, Inches(0.8), Inches(2.8 + i * 0.7), Inches(2.6), Inches(0.5),
            fill_color=CARD_BG, border_color=CARD_BORDER,
        )
        add_text_box(
            slide, Inches(0.85), Inches(2.83 + i * 0.7), Inches(2.5), Inches(0.45),
            item, font_size=11, color=LIGHT_GRAY, alignment=PP_ALIGN.CENTER,
        )

    # ── Arrow: POST / SSE ──
    add_text_box(slide, Inches(3.75), Inches(3.2), Inches(0.8), Inches(0.3),
                 "POST \u2192", font_size=10, color=LIGHT_GRAY, bold=True,
                 alignment=PP_ALIGN.CENTER)
    add_text_box(slide, Inches(3.75), Inches(4.0), Inches(0.8), Inches(0.3),
                 "\u2190 SSE", font_size=10, color=GREEN, bold=True,
                 alignment=PP_ALIGN.CENTER)

    # ── Backend Box ──
    be_box = add_rounded_rect(
        slide, Inches(4.7), Inches(1.9), Inches(3.2), Inches(5.0),
        fill_color=TRANSPARENT_RED, border_color=WF_RED,
    )
    add_text_box(slide, Inches(4.7), Inches(2.05), Inches(3.2), Inches(0.3),
                 "BACKEND", font_size=13, color=WF_RED, bold=True,
                 alignment=PP_ALIGN.CENTER)
    add_text_box(slide, Inches(4.7), Inches(2.35), Inches(3.2), Inches(0.3),
                 "FastAPI + Python", font_size=10, color=MUTED,
                 alignment=PP_ALIGN.CENTER)

    be_items = ["REST + SSE Routes", "Session Management",
                "Google ADK Agent", "YAML Config Engine", "Audit Logger"]
    for i, item in enumerate(be_items):
        is_agent = (item == "Google ADK Agent")
        add_rounded_rect(
            slide, Inches(5.0), Inches(2.8 + i * 0.7), Inches(2.6), Inches(0.5),
            fill_color=TRANSPARENT_RED if is_agent else CARD_BG,
            border_color=WF_RED if is_agent else CARD_BORDER,
        )
        add_text_box(
            slide, Inches(5.05), Inches(2.83 + i * 0.7), Inches(2.5), Inches(0.45),
            item, font_size=11,
            color=WHITE if is_agent else LIGHT_GRAY,
            bold=is_agent, alignment=PP_ALIGN.CENTER,
        )

    # ── Arrow to Gemini ──
    add_text_box(slide, Inches(7.95), Inches(3.45), Inches(0.6), Inches(0.3),
                 "\u2192", font_size=14, color=YELLOW, bold=True,
                 alignment=PP_ALIGN.CENTER)

    # ── Gemini Box ──
    add_rounded_rect(
        slide, Inches(8.6), Inches(2.5), Inches(4.0), Inches(1.5),
        fill_color=TRANSPARENT_YELLOW, border_color=YELLOW,
    )
    add_text_box(slide, Inches(8.6), Inches(2.75), Inches(4.0), Inches(0.35),
                 "Google Gemini 2.0 Flash", font_size=16, color=YELLOW,
                 bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(slide, Inches(8.6), Inches(3.2), Inches(4.0), Inches(0.3),
                 "LLM  \u00b7  via Google ADK", font_size=11, color=MUTED,
                 alignment=PP_ALIGN.CENTER)

    # ── Arrow to Platforms ──
    add_text_box(slide, Inches(7.95), Inches(5.15), Inches(0.6), Inches(0.3),
                 "\u2192", font_size=14, color=PURPLE, bold=True,
                 alignment=PP_ALIGN.CENTER)

    # ── Platforms Box ──
    add_rounded_rect(
        slide, Inches(8.6), Inches(4.5), Inches(4.0), Inches(2.0),
        fill_color=TRANSPARENT_PURPLE, border_color=PURPLE,
    )
    add_text_box(slide, Inches(8.6), Inches(4.7), Inches(4.0), Inches(0.35),
                 "Ticketing Platforms", font_size=16, color=PURPLE,
                 bold=True, alignment=PP_ALIGN.CENTER)
    add_text_box(slide, Inches(8.6), Inches(5.15), Inches(4.0), Inches(0.25),
                 "Jira  \u00b7  ServiceNow", font_size=11, color=MUTED,
                 alignment=PP_ALIGN.CENTER)
    add_text_box(slide, Inches(8.6), Inches(5.45), Inches(4.0), Inches(0.25),
                 "Webhooks  \u00b7  Test Adapter", font_size=11, color=MUTED,
                 alignment=PP_ALIGN.CENTER)
    add_text_box(slide, Inches(8.6), Inches(5.8), Inches(4.0), Inches(0.25),
                 "(Adapter Pattern)", font_size=10, color=MUTED,
                 alignment=PP_ALIGN.CENTER)


def slide_workflow(prs):
    """Slide 4: Conversation Workflow — 4 Phases."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, DARK_BG)
    add_accent_bar(slide)

    add_text_box(slide, Inches(0.7), Inches(0.75), Inches(5), Inches(0.3),
                 "WORKFLOW", font_size=11, color=WF_GOLD, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.05), Inches(10), Inches(0.5),
                 "Conversation Flow \u2014 4 Phases", font_size=28,
                 color=WHITE, bold=True)

    phases = [
        {
            "num": "1", "title": "Greeting", "color": BLUE,
            "bg": TRANSPARENT_BLUE,
            "items": ["Warm introduction", "Collect name & email",
                      "Store identity"],
            "tools": "store_user_identity",
        },
        {
            "num": "2", "title": "Questioning", "color": GREEN,
            "bg": TRANSPARENT_GREEN,
            "items": ["Ask one question at a time",
                      "Validate against criteria",
                      "Help if stuck / allow skip",
                      "Retry up to 3 attempts"],
            "tools": "store_answer, advance\nskip, increment, guidance",
        },
        {
            "num": "3", "title": "Review & Submit", "color": YELLOW,
            "bg": TRANSPARENT_YELLOW,
            "items": ["Executive summary", "Q&A review table",
                      "Submit \u2192 platform",
                      "Save as JSON download"],
            "tools": "aggregate_fields\nsubmit_intake",
        },
        {
            "num": "4", "title": "Complete", "color": WF_RED,
            "bg": TRANSPARENT_RED,
            "items": ["Ticket created",
                      "Ticket ID & URL shown",
                      "Success confirmation"],
            "tools": "Jira / ServiceNow Ticket",
        },
    ]

    col_width = Inches(2.8)
    gap = Inches(0.25)
    start_left = Inches(0.5)
    top = Inches(1.8)
    col_height = Inches(5.2)

    for i, phase in enumerate(phases):
        left = start_left + i * (col_width + gap)

        # Phase card
        add_rounded_rect(
            slide, left, top, col_width, col_height,
            fill_color=phase["bg"], border_color=phase["color"],
        )

        # Circle number
        add_circle(
            slide, left + Inches(1.1), top + Inches(0.2),
            Inches(0.45), fill_color=phase["color"],
            text=phase["num"], text_color=WHITE if phase["color"] != YELLOW else DARK_BG,
            font_size=16,
        )

        # Phase title
        add_text_box(
            slide, left, top + Inches(0.8), col_width, Inches(0.35),
            phase["title"], font_size=16, color=phase["color"],
            bold=True, alignment=PP_ALIGN.CENTER,
        )

        # Items
        for j, item in enumerate(phase["items"]):
            add_text_box(
                slide, left + Inches(0.2), top + Inches(1.35 + j * 0.42),
                Inches(2.4), Inches(0.35),
                item, font_size=11, color=LIGHT_GRAY,
                alignment=PP_ALIGN.CENTER,
            )

        # Tools label
        tools_top = top + Inches(3.5)
        add_text_box(
            slide, left, tools_top, col_width, Inches(0.25),
            "Tools:" if i < 3 else "Outcome:",
            font_size=9, color=MUTED, alignment=PP_ALIGN.CENTER,
        )
        add_text_box(
            slide, left + Inches(0.1), tools_top + Inches(0.25),
            Inches(2.6), Inches(0.6),
            phase["tools"], font_size=9, color=phase["color"],
            alignment=PP_ALIGN.CENTER, font_name="Courier New",
        )

        # Arrow between phases
        if i < 3:
            arrow_left = left + col_width + Inches(0.02)
            add_text_box(
                slide, arrow_left, Inches(4.2), Inches(0.22), Inches(0.3),
                "\u2192", font_size=16, color=MUTED, bold=True,
                alignment=PP_ALIGN.CENTER,
            )


def slide_agent_tools(prs):
    """Slide 5: Agent with all 8 tools."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, DARK_BG)
    add_accent_bar(slide)

    add_text_box(slide, Inches(0.7), Inches(0.75), Inches(5), Inches(0.3),
                 "AGENT INTELLIGENCE", font_size=11, color=WF_GOLD, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.05), Inches(10), Inches(0.5),
                 "Intake Agent \u2014 8 Function Tools", font_size=28,
                 color=WHITE, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.55), Inches(11), Inches(0.35),
                 "A single LlmAgent powered by Gemini 2.0 Flash with dynamic "
                 "instructions that adapt to each conversation phase.",
                 font_size=12, color=MUTED)

    tools = [
        ("store_user_identity", "Captures name and email during greeting. "
         "Stores identity in session for personalized conversation.",
         "\u263b", BLUE),
        ("store_answer", "Saves a validated answer for a question. Records "
         "response text, validation status, and attempt count.",
         "\u2713", GREEN),
        ("advance_question", "Moves to the next question after an answer "
         "is accepted. Resets attempt counter and clears guidance.",
         "\u2192", PURPLE),
        ("increment_attempts", "Increments retry counter on validation "
         "failure. After 3 attempts, accepts best available answer.",
         "\u21bb", YELLOW),
        ("set_guidance", "Stores constructive feedback for retries. Agent "
         "uses this to coach users toward better responses.",
         "\u270e", YELLOW),
        ("skip_question", "Skips an optional question and stores the "
         "configured default value. Required questions cannot be skipped.",
         "\u21a9", PURPLE),
        ("aggregate_fields", "Maps all answers to platform-specific fields "
         "using YAML config rules. Builds the submission payload.",
         "\u25a0", WF_RED),
        ("submit_intake", "Submits aggregated payload to Jira, ServiceNow, "
         "or other platforms. Returns ticket ID and URL.",
         "\u25b6", WF_RED),
    ]

    card_w = Inches(5.9)
    card_h = Inches(0.75)
    left_col = Inches(0.5)
    right_col = Inches(6.7)
    top_start = Inches(2.1)
    gap = Inches(0.1)

    for i, (name, desc, icon, color) in enumerate(tools):
        col = left_col if i < 4 else right_col
        row = i if i < 4 else i - 4
        top = top_start + row * (card_h + gap)

        add_rounded_rect(slide, col, top, card_w, card_h,
                         fill_color=CARD_BG, border_color=CARD_BORDER)

        # Tool name (monospace)
        add_text_box(slide, col + Inches(0.2), top + Inches(0.05),
                     Inches(3), Inches(0.3),
                     name, font_size=12, color=WHITE, bold=True,
                     font_name="Courier New")

        # Description
        add_text_box(slide, col + Inches(0.2), top + Inches(0.35),
                     Inches(5.5), Inches(0.35),
                     desc, font_size=9, color=MUTED)


def slide_fastapi_adk(prs):
    """Slide 6: FastAPI <-> Google ADK message flow."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, DARK_BG)
    add_accent_bar(slide)

    add_text_box(slide, Inches(0.7), Inches(0.75), Inches(5), Inches(0.3),
                 "REAL-TIME STREAMING", font_size=11, color=WF_GOLD, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.05), Inches(10), Inches(0.5),
                 "FastAPI \u2194 Google ADK Message Flow", font_size=28,
                 color=WHITE, bold=True)

    # ── Column positions ──
    boxes = [
        {"left": Inches(0.3), "title": "BROWSER", "subtitle": "React SPA",
         "color": BLUE, "bg": TRANSPARENT_BLUE,
         "items": ["User types message", "Renders SSE events",
                   "Updates progress bar", "Shows UI controls",
                   "Displays ticket result"]},
        {"left": Inches(3.5), "title": "FASTAPI", "subtitle": "Chat Route Handler",
         "color": WF_RED, "bg": TRANSPARENT_RED,
         "items": ["1. Load session state", "2. Take state snapshot",
                   "3. Call runner.run_async()", "4. Stream agent events",
                   "5. Detect state changes", "6. Emit SSE events"]},
        {"left": Inches(6.7), "title": "GOOGLE ADK",
         "subtitle": "Runner + Agent",
         "color": YELLOW, "bg": TRANSPARENT_YELLOW,
         "items": ["Build dynamic instruction", "Send prompt to LLM",
                   "LLM decides tool calls", "Execute tools \u2192 update state",
                   "Generate response text", "Yield final event"]},
        {"left": Inches(9.9), "title": "GEMINI 2.0", "subtitle": "Flash LLM",
         "color": YELLOW, "bg": TRANSPARENT_YELLOW,
         "items": ["Understands context", "Validates answers",
                   "Decides tool calls", "Generates natural language"]},
    ]

    col_w = Inches(2.9)
    top = Inches(1.8)
    col_h = Inches(5.2)

    for box in boxes:
        left = box["left"]
        w = Inches(2.9) if box["title"] != "GEMINI 2.0" else Inches(2.8)

        add_rounded_rect(slide, left, top, w, col_h,
                         fill_color=box["bg"], border_color=box["color"])

        add_text_box(slide, left, top + Inches(0.15), w, Inches(0.3),
                     box["title"], font_size=13, color=box["color"],
                     bold=True, alignment=PP_ALIGN.CENTER)
        add_text_box(slide, left, top + Inches(0.45), w, Inches(0.25),
                     box["subtitle"], font_size=10, color=MUTED,
                     alignment=PP_ALIGN.CENTER)

        for j, item in enumerate(box["items"]):
            is_highlight = "run_async" in item
            item_bg = TRANSPARENT_RED if is_highlight else CARD_BG
            item_border = WF_RED if is_highlight else CARD_BORDER

            item_w = w - Inches(0.4)
            add_rounded_rect(
                slide, left + Inches(0.2), top + Inches(0.9 + j * 0.6),
                item_w, Inches(0.42),
                fill_color=item_bg, border_color=item_border,
            )
            add_text_box(
                slide, left + Inches(0.25), top + Inches(0.92 + j * 0.6),
                item_w - Inches(0.1), Inches(0.38),
                item, font_size=10,
                color=WHITE if is_highlight else LIGHT_GRAY,
                bold=is_highlight, alignment=PP_ALIGN.CENTER,
            )

    # ── Arrows between columns ──
    arrow_labels = [
        (Inches(3.15), "POST \u2192", LIGHT_GRAY, Inches(2.8)),
        (Inches(3.15), "\u2190 SSE", GREEN, Inches(3.6)),
        (Inches(6.35), "\u2192", YELLOW, Inches(3.2)),
        (Inches(9.55), "\u2194", YELLOW, Inches(3.2)),
    ]
    for left, text, color, atop in arrow_labels:
        add_text_box(slide, left, atop, Inches(0.5), Inches(0.3),
                     text, font_size=10, color=color, bold=True,
                     alignment=PP_ALIGN.CENTER)

    # Bottom note
    add_text_box(
        slide, Inches(1), Inches(7.05), Inches(11), Inches(0.3),
        "Each user message is one full round-trip: POST \u2192 Agent processing "
        "\u2192 SSE stream back \u2192 UI update",
        font_size=10, color=MUTED, alignment=PP_ALIGN.CENTER,
    )


def slide_sse_events(prs):
    """Slide 7: SSE Event Types."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, DARK_BG)
    add_accent_bar(slide)

    add_text_box(slide, Inches(0.7), Inches(0.75), Inches(5), Inches(0.3),
                 "API CONTRACT", font_size=11, color=WF_GOLD, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.05), Inches(10), Inches(0.5),
                 "Server-Sent Event Types", font_size=28, color=WHITE, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.55), Inches(11), Inches(0.35),
                 "Every chat response is streamed as a sequence of typed SSE "
                 "events. The frontend renders each event type differently.",
                 font_size=12, color=MUTED)

    events = [
        ("message", "Agent\u2019s text response \u2014 rendered as "
         "markdown in the chat window", GREEN),
        ("tool_call", "Agent invoked a function tool \u2014 transparency "
         "signal for debugging", PURPLE),
        ("ui_control", "Render inline UI: dropdown, multi-select, or "
         "review action buttons (Submit / Save)", BLUE),
        ("progress", "Question index, answered count, remaining \u2014 "
         "drives the progress bar and percentage", YELLOW),
        ("step_change", "User moved to a new step group \u2014 updates "
         "the step indicator at the top", PINK),
        ("submission_result", "Ticket created \u2014 includes ticket ID "
         "and URL for the success confirmation card", WF_RED),
        ("error", "Processing error with retryable flag \u2014 auto-retry "
         "on 429 rate limits with exponential backoff", RED_ERROR),
    ]

    row_h = Inches(0.62)
    start_top = Inches(2.2)
    badge_w = Inches(2.0)
    desc_left = Inches(3.0)

    for i, (name, desc, color) in enumerate(events):
        top = start_top + i * row_h

        # Badge
        badge_bg_map = {
            GREEN: TRANSPARENT_GREEN, PURPLE: TRANSPARENT_PURPLE,
            BLUE: TRANSPARENT_BLUE, YELLOW: TRANSPARENT_YELLOW,
            PINK: TRANSPARENT_PURPLE, WF_RED: TRANSPARENT_RED,
            RED_ERROR: TRANSPARENT_RED,
        }
        add_rounded_rect(
            slide, Inches(0.7), top, badge_w, Inches(0.42),
            fill_color=badge_bg_map.get(color, CARD_BG),
            border_color=color,
        )
        add_text_box(
            slide, Inches(0.75), top + Inches(0.02), badge_w - Inches(0.1),
            Inches(0.38), name, font_size=12, color=color, bold=True,
            alignment=PP_ALIGN.CENTER, font_name="Courier New",
        )

        # Description
        add_text_box(
            slide, desc_left, top + Inches(0.04), Inches(7), Inches(0.38),
            desc, font_size=12, color=LIGHT_GRAY,
        )

        # Separator line
        if i < len(events) - 1:
            sep = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE,
                Inches(0.7), top + Inches(0.55), Inches(9.3), Pt(1),
            )
            sep.fill.solid()
            sep.fill.fore_color.rgb = CARD_BORDER
            sep.line.fill.background()

    # Example payload
    add_rounded_rect(
        slide, Inches(7.0), Inches(2.2), Inches(5.5), Inches(2.5),
        fill_color=RGBColor(0x12, 0x12, 0x1E), border_color=CARD_BORDER,
    )
    add_text_box(
        slide, Inches(7.0), Inches(2.0), Inches(5.5), Inches(0.3),
        "Example SSE Stream", font_size=10, color=MUTED, bold=True,
        alignment=PP_ALIGN.CENTER,
    )
    code_lines = [
        'data: {"type":"message","content":"Great answer!"}',
        'data: {"type":"tool_call","name":"store_answer"}',
        'data: {"type":"progress","questions_answered":5}',
        'data: {"type":"step_change","step_name":"Classification"}',
        'data: {"type":"ui_control","control":"dropdown"}',
        'data: [DONE]',
    ]
    for j, line in enumerate(code_lines):
        add_text_box(
            slide, Inches(7.2), Inches(2.45 + j * 0.35),
            Inches(5.1), Inches(0.3),
            line, font_size=9, color=GREEN, font_name="Courier New",
        )


def slide_yaml_config(prs):
    """Slide 8: YAML-Driven Configuration."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, DARK_BG)
    add_accent_bar(slide)

    add_text_box(slide, Inches(0.7), Inches(0.75), Inches(5), Inches(0.3),
                 "CONFIGURATION", font_size=11, color=WF_GOLD, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.05), Inches(11), Inches(0.5),
                 "YAML-Driven \u2014 No Code Changes for New Products",
                 font_size=28, color=WHITE, bold=True)

    # YAML code block
    add_rounded_rect(
        slide, Inches(0.5), Inches(1.8), Inches(5.5), Inches(5.2),
        fill_color=RGBColor(0x12, 0x12, 0x1E), border_color=CARD_BORDER,
    )
    yaml_lines = [
        ("product:", PURPLE, ' "Product Feature Intake"', YELLOW),
        ("platform:", PURPLE, " jira", YELLOW),
        ("", None, "", None),
        ("steps:", PURPLE, "", None),
        ("  - name:", PURPLE, ' "Business Case"', YELLOW),
        ("    question_ids:", PURPLE, " [q1, q2]", LIGHT_GRAY),
        ("  - name:", PURPLE, ' "Technical Details"', YELLOW),
        ("    question_ids:", PURPLE, " [q3, q4]", LIGHT_GRAY),
        ("", None, "", None),
        ("questions:", PURPLE, "", None),
        ("  - id:", PURPLE, " q1", LIGHT_GRAY),
        ("    text:", PURPLE, ' "What business problem..."', YELLOW),
        ("    type:", PURPLE, " text", LIGHT_GRAY),
        ("    required:", PURPLE, " true", GREEN),
        ("    criteria:", PURPLE, "", None),
        ("      min_length:", PURPLE, " 50", LIGHT_GRAY),
        ("      guideline:", PURPLE, ' "Describe impact..."', YELLOW),
    ]
    for j, (key, key_color, val, val_color) in enumerate(yaml_lines):
        text = key + val
        if text.strip():
            add_text_box(
                slide, Inches(0.8), Inches(2.0 + j * 0.28),
                Inches(5.0), Inches(0.25),
                text, font_size=10, color=key_color or MUTED,
                font_name="Courier New",
            )

    # Right column: info cards
    right_left = Inches(6.4)
    cards_data = [
        ("8 Questions across 4 Steps",
         "Business Case \u2192 Technical Details \u2192 Classification "
         "\u2192 Additional Info"),
        ("3 Question Types",
         "Text (free-form)  \u00b7  Dropdown (single-select)  "
         "\u00b7  Multi-Select (up to 3)"),
        ("Validation Criteria per Question",
         "Min length, required keywords, format patterns, "
         "justification requirements"),
        ("Field Aggregation Rules",
         "Maps answers to platform-specific fields (Jira summary, "
         "description, labels, priority)"),
    ]
    for i, (title, desc) in enumerate(cards_data):
        top = Inches(1.8 + i * 1.1)
        add_rounded_rect(slide, right_left, top, Inches(6.2), Inches(0.9),
                         fill_color=CARD_BG, border_color=CARD_BORDER)
        add_text_box(slide, right_left + Inches(0.2), top + Inches(0.08),
                     Inches(5.8), Inches(0.3),
                     title, font_size=13, color=WHITE, bold=True)
        add_text_box(slide, right_left + Inches(0.2), top + Inches(0.42),
                     Inches(5.8), Inches(0.4),
                     desc, font_size=10, color=MUTED)

    # Highlight card
    add_rounded_rect(
        slide, right_left, Inches(6.2), Inches(6.2), Inches(0.8),
        fill_color=TRANSPARENT_RED, border_color=WF_RED,
    )
    add_text_box(
        slide, right_left + Inches(0.2), Inches(6.3), Inches(5.8), Inches(0.25),
        "To add a new product intake:", font_size=13, color=WHITE, bold=True,
    )
    add_text_box(
        slide, right_left + Inches(0.2), Inches(6.6), Inches(5.8), Inches(0.25),
        "Drop a new YAML file in /configs/ \u2014 zero code changes needed.",
        font_size=11, color=MUTED,
    )


def slide_tech_stack(prs):
    """Slide 9: Tech Stack."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, DARK_BG)
    add_accent_bar(slide)

    add_text_box(slide, Inches(0.7), Inches(0.75), Inches(5), Inches(0.3),
                 "TECHNOLOGY", font_size=11, color=WF_GOLD, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.05), Inches(10), Inches(0.5),
                 "Tech Stack", font_size=28, color=WHITE, bold=True)

    columns = [
        {
            "title": "Frontend", "color": BLUE, "bg": TRANSPARENT_BLUE,
            "items": [
                ("React 19", "Component-based UI with TypeScript strict mode"),
                ("Vite 7", "Lightning-fast build & dev server (port 5173)"),
                ("Tailwind CSS", "Utility-first styling with WF branding"),
                ("Zustand", "Lightweight global state management"),
                ("React Markdown + GFM", "Rich content rendering with tables"),
                ("Vitest + RTL", "168 unit tests, React Testing Library"),
            ],
        },
        {
            "title": "Backend", "color": WF_RED, "bg": TRANSPARENT_RED,
            "items": [
                ("Python 3.12+", "Type-hinted, async-first architecture"),
                ("FastAPI", "REST + SSE streaming endpoints (port 8000)"),
                ("Pydantic v2", "Request/response validation & schemas"),
                ("PyYAML", "Product configuration loading"),
                ("httpx", "Async HTTP for platform API calls"),
                ("pytest", "325 unit & integration tests"),
            ],
        },
        {
            "title": "AI & Platforms", "color": YELLOW, "bg": TRANSPARENT_YELLOW,
            "items": [
                ("Google ADK 1.0", "Agent Development Kit \u2014 orchestration, tools, sessions"),
                ("Gemini 2.0 Flash", "Fast, capable LLM for conversational intake"),
                ("Jira Adapter", "Creates issues via Atlassian REST API"),
                ("ServiceNow Adapter", "Creates records via Table API (MVP2)"),
                ("Webhook Adapter", "Generic HTTP POST for custom integrations"),
                ("Audit Logging", "Full trace of LLM calls, tools, decisions"),
            ],
        },
    ]

    col_w = Inches(3.9)
    gap = Inches(0.2)
    start_left = Inches(0.4)

    for i, col in enumerate(columns):
        left = start_left + i * (col_w + gap)
        top = Inches(1.7)
        col_h = Inches(5.5)

        add_rounded_rect(slide, left, top, col_w, col_h,
                         fill_color=col["bg"], border_color=col["color"])

        # Column header
        dot = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, left + Inches(0.2), top + Inches(0.2),
            Pt(10), Pt(10),
        )
        dot.fill.solid()
        dot.fill.fore_color.rgb = col["color"]
        dot.line.fill.background()

        add_text_box(slide, left + Inches(0.5), top + Inches(0.12),
                     Inches(2), Inches(0.3),
                     col["title"], font_size=14, color=col["color"], bold=True)

        # Items
        for j, (name, desc) in enumerate(col["items"]):
            item_top = top + Inches(0.6 + j * 0.78)
            add_text_box(
                slide, left + Inches(0.2), item_top,
                Inches(3.5), Inches(0.25),
                name, font_size=12, color=WHITE, bold=True,
            )
            add_text_box(
                slide, left + Inches(0.2), item_top + Inches(0.28),
                Inches(3.5), Inches(0.3),
                desc, font_size=9, color=MUTED,
            )


def slide_status_roadmap(prs):
    """Slide 10: Status & Roadmap."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, DARK_BG)
    add_accent_bar(slide)

    add_text_box(slide, Inches(0.7), Inches(0.75), Inches(5), Inches(0.3),
                 "STATUS & ROADMAP", font_size=11, color=WF_GOLD, bold=True)
    add_text_box(slide, Inches(0.7), Inches(1.05), Inches(10), Inches(0.5),
                 "MVP1 Complete \u2014 What\u2019s Next", font_size=28,
                 color=WHITE, bold=True)

    # MVP1 column
    add_text_box(slide, Inches(0.7), Inches(1.75), Inches(3), Inches(0.3),
                 "MVP1 \u2014 DELIVERED", font_size=12, color=GREEN, bold=True)

    mvp1_cards = [
        ("Test Coverage", "493", "325 backend + 168 frontend tests passing"),
        ("Question Types", "3", "Free text, single-select dropdown, multi-select"),
        ("Platform Adapters", "4", "Jira, ServiceNow, Webhook, Test (adapter pattern)"),
        ("Validation + Retry", "3x", "Up to 3 attempts with constructive coaching"),
    ]
    for i, (title, metric, desc) in enumerate(mvp1_cards):
        top = Inches(2.2 + i * 1.2)
        add_rounded_rect(slide, Inches(0.7), top, Inches(5.7), Inches(1.0),
                         fill_color=CARD_BG, border_color=CARD_BORDER)
        add_text_box(slide, Inches(0.9), top + Inches(0.1),
                     Inches(3.5), Inches(0.3),
                     title, font_size=14, color=WHITE, bold=True)
        add_text_box(slide, Inches(5.0), top + Inches(0.05),
                     Inches(1.2), Inches(0.4),
                     metric, font_size=22, color=GREEN, bold=True,
                     alignment=PP_ALIGN.RIGHT)
        add_text_box(slide, Inches(0.9), top + Inches(0.5),
                     Inches(5.3), Inches(0.35),
                     desc, font_size=10, color=MUTED)

    # MVP2 column
    add_text_box(slide, Inches(6.9), Inches(1.75), Inches(3), Inches(0.3),
                 "MVP2 \u2014 PLANNED", font_size=12, color=YELLOW, bold=True)

    mvp2_cards = [
        ("Duplicate Detection",
         "Before submission, check for existing tickets using exact, "
         "fuzzy, and semantic search"),
        ("Persistent Sessions",
         "Database-backed sessions replacing in-memory storage "
         "for production reliability"),
        ("Multi-Product Catalog",
         "Support multiple intake types from the catalog \u2014 each "
         "driven by its own YAML config"),
        ("Edit During Review",
         "Allow users to modify specific answers from the review "
         "summary before final submission"),
    ]
    for i, (title, desc) in enumerate(mvp2_cards):
        top = Inches(2.2 + i * 1.2)
        add_rounded_rect(
            slide, Inches(6.9), top, Inches(5.7), Inches(1.0),
            fill_color=CARD_BG,
            border_color=RGBColor(0x50, 0x48, 0x20),
        )
        add_text_box(slide, Inches(7.1), top + Inches(0.1),
                     Inches(5.3), Inches(0.3),
                     title, font_size=14, color=WHITE, bold=True)
        add_text_box(slide, Inches(7.1), top + Inches(0.5),
                     Inches(5.3), Inches(0.4),
                     desc, font_size=10, color=MUTED)


def slide_thank_you(prs):
    """Slide 11: Thank You / Q&A."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, DARKER_BG)

    # Accent bar centered
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(6.15), Inches(2.0), Inches(1.0), Pt(4),
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = WF_RED
    bar.line.fill.background()

    add_text_box(slide, Inches(1), Inches(2.3), Inches(11.3), Inches(0.8),
                 "Thank You", font_size=44, color=WHITE, bold=True,
                 alignment=PP_ALIGN.CENTER)

    add_text_box(slide, Inches(2), Inches(3.1), Inches(9.3), Inches(0.5),
                 "CT Intake Platform \u2014 AI-Powered Conversational Intake",
                 font_size=18, color=MUTED, alignment=PP_ALIGN.CENTER)

    # Stats cards
    stats = [
        ("493", "Tests Passing", WF_GOLD),
        ("8", "Agent Tools", WF_RED),
        ("7", "SSE Event Types", GREEN),
        ("0", "Code Changes\nfor New Products", BLUE),
    ]
    card_w = Inches(2.3)
    gap = Inches(0.3)
    total_w = len(stats) * card_w + (len(stats) - 1) * gap
    start_left = (Inches(13.333) - total_w) / 2

    for i, (num, label, color) in enumerate(stats):
        left = start_left + i * (card_w + gap)
        top = Inches(4.2)

        add_rounded_rect(slide, left, top, card_w, Inches(1.5),
                         fill_color=CARD_BG, border_color=CARD_BORDER)
        add_text_box(slide, left, top + Inches(0.15), card_w, Inches(0.6),
                     num, font_size=32, color=color, bold=True,
                     alignment=PP_ALIGN.CENTER)
        add_text_box(slide, left, top + Inches(0.85), card_w, Inches(0.5),
                     label, font_size=11, color=MUTED,
                     alignment=PP_ALIGN.CENTER)

    add_text_box(slide, Inches(1), Inches(6.2), Inches(11.3), Inches(0.4),
                 "Questions & Discussion", font_size=14, color=MUTED,
                 alignment=PP_ALIGN.CENTER)


# ═══════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════

def main():
    """Generates the full presentation."""
    prs = Presentation()

    # Set widescreen 16:9 dimensions
    prs.slide_width = Emu(12192000)   # 13.333 inches
    prs.slide_height = Emu(6858000)   # 7.5 inches

    slide_title(prs)
    slide_problem_solution(prs)
    slide_architecture(prs)
    slide_workflow(prs)
    slide_agent_tools(prs)
    slide_fastapi_adk(prs)
    slide_sse_events(prs)
    slide_yaml_config(prs)
    slide_tech_stack(prs)
    slide_status_roadmap(prs)
    slide_thank_you(prs)

    output_path = os.path.join(os.path.dirname(__file__), "ct-intake-demo.pptx")
    prs.save(output_path)
    print(f"Presentation saved to: {output_path}")


if __name__ == "__main__":
    main()
