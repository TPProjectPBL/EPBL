from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.oxml.ns import qn
from lxml import etree

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "outputs/demo-day/assets"
OUT = ROOT / "outputs/demo-day/Air-Controller-Demo-Day.pptx"

# ---------- system ----------
W, H = 13.333, 7.5
BG = RGBColor(5, 8, 13)
INK = RGBColor(244, 248, 255)
MUTED = RGBColor(157, 176, 197)
DIM = RGBColor(102, 122, 143)
GREEN = RGBColor(183, 255, 90)
GREEN_DARK = RGBColor(30, 58, 26)
CYAN = RGBColor(110, 231, 249)
AMBER = RGBColor(243, 179, 91)
CARD = RGBColor(14, 22, 33)
CARD_2 = RGBColor(18, 29, 39)
BORDER = RGBColor(27, 44, 61)
BORDER_GREEN = RGBColor(55, 91, 47)
WHITE = RGBColor(255, 255, 255)
BLACK = RGBColor(0, 0, 0)

FONT = "Avenir Next"
MONO = "Menlo"

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)

prs.core_properties.title = "Air Controller — Demo Day"
prs.core_properties.author = "Team Air Controller"
prs.core_properties.subject = "Gaze + gesture control surface"
prs.core_properties.keywords = "eye tracking, gesture, human computer interaction, demo day"

# ---------- helpers ----------
def add_bg(slide):
    pic = slide.shapes.add_picture(str(ASSETS / "bg.jpg"), 0, 0, width=prs.slide_width, height=prs.slide_height)
    # keep it behind everything
    sp = pic._element
    sp.getparent().remove(sp)
    slide.shapes._spTree.insert(2, sp)
    return pic

def add_text(slide, text, x, y, w, h, size=16, color=INK, bold=False, font=FONT,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.0,
             margins=(0, 0, 0, 0), italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(margins[0]); tf.margin_right = Inches(margins[1])
    tf.margin_top = Inches(margins[2]); tf.margin_bottom = Inches(margins[3])
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_before = Pt(0); p.space_after = Pt(0)
    p.line_spacing = line_spacing
    r = p.add_run()
    r.text = text
    r.font.name = font; r.font.size = Pt(size); r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return tb

def add_runs(slide, runs, x, y, w, h, size=16, color=INK, bold=False, font=FONT,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.0,
             margins=(0, 0, 0, 0)):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(margins[0]); tf.margin_right = Inches(margins[1])
    tf.margin_top = Inches(margins[2]); tf.margin_bottom = Inches(margins[3])
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_before = Pt(0); p.space_after = Pt(0)
    p.line_spacing = line_spacing
    for item in runs:
        text = item[0]
        opts = item[1] if len(item) > 1 else {}
        r = p.add_run(); r.text = text
        r.font.name = opts.get("font", font)
        r.font.size = Pt(opts.get("size", size))
        r.font.bold = opts.get("bold", bold)
        r.font.italic = opts.get("italic", False)
        r.font.color.rgb = opts.get("color", color)
    return tb

def panel(slide, x, y, w, h, fill=CARD, line=BORDER, radius=0.08, line_w=0.8):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = radius
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    sh.line.color.rgb = line; sh.line.width = Pt(line_w)
    sh.shadow.inherit = False
    return sh

def accent_panel(slide, x, y, w, h, fill=GREEN_DARK, line=BORDER_GREEN, radius=0.08):
    return panel(slide, x, y, w, h, fill=fill, line=line, radius=radius)

def line(slide, x1, y1, x2, y2, color=BORDER, width=1.0, dash=None, arrow=False):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    if dash is not None:
        ln.line.dash_style = dash
    if arrow:
        lnEl = ln.line._get_or_add_ln()
        tail = lnEl.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
        lnEl.append(tail)
    return ln

def header(slide, num, kicker, title, subtitle=None, title_size=34, title_w=11.95, sub_w=10.8, subtitle_y=1.65):
    # accent + kicker
    sq = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.66), Inches(0.44), Inches(0.09), Inches(0.09))
    sq.fill.solid(); sq.fill.fore_color.rgb = GREEN; sq.line.fill.background(); sq.shadow.inherit = False
    add_text(slide, kicker.upper(), 0.86, 0.36, 7.5, 0.24, size=8.5, color=MUTED, bold=True)
    add_text(slide, title, 0.66, 0.71, title_w, 1.02, size=title_size, color=INK, bold=True, line_spacing=0.96)
    if subtitle:
        add_text(slide, subtitle, 0.68, subtitle_y, sub_w, 0.4, size=13.5, color=MUTED, line_spacing=1.1)

def footer(slide, num, total=11):
    line(slide, 0.66, 7.03, 12.67, 7.03, color=RGBColor(24, 38, 49), width=0.7)
    add_text(slide, "AIR CONTROLLER  /  DEMO DAY 2026", 0.68, 7.10, 6.2, 0.2, size=7.5, color=DIM, bold=True)
    add_text(slide, f"{num:02d} / {total:02d}", 12.05, 7.10, 0.62, 0.2, size=7.5, color=DIM, bold=True, align=PP_ALIGN.RIGHT)

def chip(slide, text, x, y, w, h, fg=GREEN, bg=GREEN_DARK, border=BORDER_GREEN, size=8.5, mono=False):
    p = panel(slide, x, y, w, h, fill=bg, line=border, radius=0.5, line_w=0.7)
    add_text(slide, text, x, y + 0.01, w, h - 0.02, size=size, color=fg, bold=True,
             font=(MONO if mono else FONT), align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

def bullet(slide, text, x, y, w, color=INK, size=14, dot_color=GREEN, gap=0.18):
    d = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y + 0.075), Inches(0.065), Inches(0.065))
    d.fill.solid(); d.fill.fore_color.rgb = dot_color; d.line.fill.background(); d.shadow.inherit = False
    add_text(slide, text, x + gap, y - 0.02, w - gap, 0.36, size=size, color=color, line_spacing=1.05)

def metric(slide, value, label, x, y, w, color=GREEN, value_size=30, label_size=9):
    add_text(slide, value, x, y, w, 0.52, size=value_size, color=color, bold=True, font=FONT, line_spacing=0.9)
    add_text(slide, label.upper(), x, y + 0.56, w, 0.28, size=label_size, color=MUTED, bold=True)

def pic(slide, path, x, y, w, h=None):
    kw = {"width": Inches(w)}
    if h is not None:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)

def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text.strip()

def new_slide(num, kicker, title, subtitle=None, title_size=34, title_w=11.95, sub_w=10.8, subtitle_y=1.65):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(s)
    header(s, num, kicker, title, subtitle, title_size=title_size, title_w=title_w, sub_w=sub_w, subtitle_y=subtitle_y)
    footer(s, num)
    return s

# =====================================================================
# 01 COVER
# =====================================================================
s = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(s)
# hero right
pic(s, ASSETS / "hero-workbench.png", 6.98, 0.0, 6.35, 7.5)

# top identity
add_text(s, "TEAM AIR CONTROLLER  /  DEMO DAY 2026", 0.72, 0.55, 5.7, 0.28, size=9, color=MUTED, bold=True)
# accent
ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.72), Inches(0.98), Inches(1.15), Inches(0.035))
ln.fill.solid(); ln.fill.fore_color.rgb = GREEN; ln.line.fill.background(); ln.shadow.inherit = False

# title
add_text(s, "Air", 0.68, 1.27, 5.9, 0.92, size=74, color=INK, bold=True, line_spacing=0.9)
add_text(s, "Controller", 0.68, 2.08, 6.0, 0.92, size=74, color=GREEN, bold=True, line_spacing=0.9)
add_text(s, "A camera-first control surface for the moments your hands are busy.",
         0.72, 3.44, 5.55, 0.92, size=19.5, color=INK, line_spacing=1.14)
add_text(s, "Gaze points. Gesture commits. Everything runs locally on the laptop.",
         0.72, 4.48, 5.65, 0.34, size=11.8, color=MUTED)

# three proof points
for i, (v, l) in enumerate([("6", "static gestures"), ("9 pt", "one-time calibration"), ("0", "frames uploaded")]):
    x = 0.72 + i * 1.94
    add_text(s, v, x, 5.02, 1.6, 0.50, size=27, color=(GREEN if i < 2 else CYAN), bold=True)
    add_text(s, l.upper(), x, 5.57, 1.70, 0.3, size=8.0, color=MUTED, bold=True)

# bottom
add_text(s, "10 MIN DEMO  +  5 MIN Q&A", 0.72, 6.33, 4.6, 0.3, size=9, color=DIM, bold=True)
add_text(s, "DEC 14, 2026", 0.72, 6.63, 3.0, 0.3, size=9, color=DIM, bold=True)
# small green live dot
dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(6.05), Inches(6.38), Inches(0.08), Inches(0.08))
dot.fill.solid(); dot.fill.fore_color.rgb = GREEN; dot.line.fill.background(); dot.shadow.inherit = False
add_text(s, "LIVE + RECORDED FALLBACK", 6.20, 6.34, 3.2, 0.25, size=8, color=GREEN, bold=True)

notes(s, """
Good morning. I’m [name], and this is Air Controller. We turn a laptop camera into an input device: your eyes point, your hand commits. In the next ten minutes I’ll cover the user problem, the design choice, a two-minute demo, the engineering, what we can actually prove, and how we packaged it. Then we’ll take questions.
""")

# =====================================================================
# 02 USER NEED
# =====================================================================
s = new_slide(2, "01 / The user problem", "The gap is not the click.\nIt is the interruption.",
              "Three moments where touching the screen is the wrong next step.", title_size=33, title_w=7.2, subtitle_y=2.06)
# left scenarios
scenarios = [
    ("01", "Hands occupied", "Cooking, repairing, holding a child, wearing gloves. The screen is reachable; your hands are not free."),
    ("02", "Shared surface", "Clinic, lab, kiosk, factory. The screen must stay clean, or several people use it in sequence."),
    ("03", "Fine pointing is hard", "Tremor, limited dexterity, or a trackpad that turns a target into a chore."),
]
for i, (n, t, d) in enumerate(scenarios):
    y = 2.44 + i * 1.32
    add_text(s, n, 0.68, y + 0.02, 0.45, 0.3, size=10, color=GREEN, bold=True, font=MONO)
    add_text(s, t, 1.18, y - 0.02, 5.9, 0.32, size=16.5, color=INK, bold=True)
    add_text(s, d, 1.18, y + 0.32, 5.85, 0.78, size=11.3, color=MUTED, line_spacing=1.18)

# right target panel
panel(s, 7.93, 2.32, 4.72, 3.92, fill=CARD_2, line=BORDER)
add_text(s, "THE TARGET", 8.18, 2.52, 2.4, 0.26, size=8.5, color=GREEN, bold=True)
add_text(s, "What “good” has to mean", 8.18, 2.82, 3.9, 0.42, size=17.5, color=INK, bold=True)
for i, (v, l) in enumerate([("< 70 px", "gaze error"), ("≥ 80 %", "eye–hand hit rate"), ("< 3 s", "one complete action")]):
    y = 3.48 + i * 0.86
    add_text(s, v, 8.18, y, 1.62, 0.45, size=27, color=(GREEN if i != 1 else CYAN), bold=True)
    add_text(s, l.upper(), 8.18, y + 0.47, 3.4, 0.24, size=8.2, color=MUTED, bold=True)
    line(s, 9.92, y + 0.06, 9.92, y + 0.75, color=RGBColor(31, 48, 62), width=0.7)
add_text(s, "Thresholds fixed before implementation, not after the demo.",
         8.18, 6.02, 4.05, 0.20, size=7.8, color=DIM, italic=True)

# evidence caveat
add_text(s, "Evidence basis: 3 scenario walkthroughs + competitor teardown. Formal user study still pending.",
         0.68, 6.62, 7.1, 0.26, size=8.4, color=AMBER)

notes(s, """
Start with the moment. Our target user is not “everyone”. It is someone whose hands are briefly unavailable: cooking, repairing, holding a child, wearing gloves. Or someone who should not touch a shared screen: a clinic, a lab, a kiosk. Or someone for whom fine pointing is hard. Today they either stop the task, clean their hands, or ask someone else. The cost is not the click; it is the interruption.
We set three outcome thresholds up front: gaze error under 70 pixels, eye–hand hit rate at least 80%, and one action under 3 seconds. Those are the lines we will hold ourselves to. This is based on three scenario walkthroughs and a competitor teardown; a formal user study is still pending, and I’ll be explicit about that later.
""")

# =====================================================================
# 03 DESIGN CHOICE
# =====================================================================
s = new_slide(3, "02 / The design choice", "Gaze proposes. Gesture commits.",
              "Neither channel is good enough alone. The split is the product.", title_size=35, title_w=11.6)

# two failure cards, side by side
fail = [
    ("EYE ONLY", "Midas touch", "Every glance becomes a click. You cannot look at the screen without acting on it."),
    ("HAND ONLY", "Gorilla arm", "Holding a hand in mid-air is tiring, and mid-air pointing is imprecise."),
]
for i, (tag, t, d) in enumerate(fail):
    x = 0.66 + i * 6.14
    panel(s, x, 1.98, 5.84, 1.46, fill=CARD, line=RGBColor(60, 47, 31))
    add_text(s, tag, x + 0.20, 2.14, 2.2, 0.22, size=8, color=AMBER, bold=True)
    add_text(s, t, x + 0.20, 2.42, 2.5, 0.34, size=18, color=INK, bold=True)
    add_text(s, d, x + 0.20, 2.83, 5.3, 0.42, size=10.2, color=MUTED, line_spacing=1.08)

# solution strip
accent_panel(s, 0.66, 3.62, 11.98, 1.52, fill=RGBColor(12, 24, 19), line=BORDER_GREEN)
add_text(s, "THE SPLIT", 0.92, 3.79, 2.0, 0.22, size=8, color=GREEN, bold=True)
add_text(s, "GAZE", 0.92, 4.08, 1.2, 0.28, size=11.5, color=GREEN, bold=True)
add_text(s, "continuous  /  where", 0.92, 4.38, 3.0, 0.26, size=10.2, color=INK)
add_text(s, "GESTURE", 4.98, 4.08, 1.4, 0.28, size=11.5, color=CYAN, bold=True)
add_text(s, "discrete  /  what", 4.98, 4.38, 2.7, 0.26, size=10.2, color=INK)
line(s, 4.58, 3.94, 4.58, 4.78, color=RGBColor(35, 58, 48), width=0.9)
line(s, 7.86, 3.94, 7.86, 4.78, color=RGBColor(35, 58, 48), width=0.9)
add_text(s, "A pointer that never clicks by accident.\nA command that is always intentional.",
         8.14, 4.02, 4.18, 0.62, size=10.8, color=MUTED, line_spacing=1.18)

# gesture strip
add_text(s, "6 STATIC GESTURES", 0.68, 5.29, 2.2, 0.22, size=8.2, color=MUTED, bold=True)
gest = [("CONFIRM", "fist"), ("BACK", "palm"), ("HOME", "thumb"), ("MENU", "two"), ("SCROLL ↑", "index up"), ("SCROLL ↓", "index down")]
for i, (g, sub) in enumerate(gest):
    x = 0.66 + i * 2.02
    panel(s, x, 5.54, 1.86, 0.76, fill=CARD, line=BORDER, radius=0.12)
    add_text(s, g, x + 0.14, 5.64, 1.6, 0.22, size=8.2, color=GREEN, bold=True)
    add_text(s, sub, x + 0.14, 5.90, 1.55, 0.22, size=7.8, color=MUTED, font=MONO)

add_text(s, "One camera. One calibration. Two channels that refuse ambiguous input.",
         0.68, 6.53, 11.9, 0.34, size=12.8, color=INK, bold=True)

notes(s, """
The core design decision was to split the channel. Eye-only interfaces suffer from the Midas touch problem: everything you look at becomes a click. Hand-only interfaces suffer from gorilla arm: holding your hand in the air is tiring, and mid-air pointing is imprecise. So gaze does the continuous part — where — and gesture does the discrete part — what. Gaze proposes, gesture commits. Six static gestures cover confirm, back, home, menu, and two scroll directions. That split is the product thesis.
""")

# =====================================================================
# 04 WORKBENCH
# =====================================================================
s = new_slide(4, "03 / The product", "One workbench,\nfive testbeds.",
              "One camera, one calibration, five ways to stress the thesis.", title_size=33, title_w=7.2, sub_w=4.30, subtitle_y=1.92)
modules = [
    ("01", "Test", "gaze accuracy + joint click"),
    ("02", "Benchmark", "engine comparison, same harness"),
    ("03", "Heatmap", "where attention actually lands"),
    ("04", "Draw", "continuous creative control"),
    ("05", "Runner", "real-time input under load"),
]
for i, (n, name, desc) in enumerate(modules):
    y = 2.52 + i * 0.76
    add_text(s, n, 0.68, y, 0.38, 0.24, size=8.5, color=GREEN, bold=True, font=MONO)
    add_text(s, name, 1.12, y - 0.05, 1.8, 0.3, size=13.5, color=INK, bold=True)
    add_text(s, desc, 2.55, y - 0.02, 2.95, 0.28, size=9.8, color=MUTED)

# badges
chip(s, "modules.json", 0.68, 6.20, 1.28, 0.30, fg=GREEN, size=7.5, mono=True)
chip(s, "iframe isolation", 2.02, 6.20, 1.42, 0.30, fg=MUTED, size=7.5, mono=True)
chip(s, "one camera mutex", 3.48, 6.20, 1.48, 0.30, fg=MUTED, size=7.5, mono=True)

# screenshot
pic(s, ASSETS / "shot-workbench.png", 5.22, 2.08, 7.38, 4.44)
# caption overlay bottom
bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.22), Inches(6.08), Inches(7.38), Inches(0.54))
bar.fill.solid(); bar.fill.fore_color.rgb = RGBColor(7, 12, 18); bar.line.fill.background(); bar.shadow.inherit = False
add_text(s, "Workbench / 1600×1000  ·  benchmark tiles are synthetic sample data",
         5.38, 6.24, 7.0, 0.22, size=7.8, color=MUTED, font=MONO)
add_text(s, "Snapshot: camera-free, uncalibrated", 10.05, 6.24, 2.35, 0.22, size=7.2, color=DIM, align=PP_ALIGN.RIGHT)

notes(s, """
To test that thesis we built one workbench instead of five disconnected demos. The test bench measures gaze and joint click. Benchmark compares engines; its current tiles are synthetic sample data, not a claim. Heatmap shows where attention lands. Draw is continuous creative control. Runner is the stress test: real-time game loop, continuous input. One camera, one nine-point calibration, one entry point. Under the hood it is a JSON registry plus iframe isolation, so each module can fail or be replaced independently.
""")

# =====================================================================
# 05 DEMO
# =====================================================================
s = new_slide(5, "04 / The demo", "Two minutes: point, commit, act.",
              "The core loop, then the same loop under real-time load.", title_size=34, title_w=10.0, subtitle_y=1.42)
# 2x2 tiles
tiles = [
    ("01", "CALIBRATE", "9 points, 1 s each", "tile-calibrate.png"),
    ("02", "JOINT CLICK", "gaze + fist confirm", "shot-workbench.png"),
    ("03", "DRAW", "gaze moves the pen", "shot-draw.png"),
    ("04", "RUNNER", "continuous input", "shot-runner.png"),
]
for i, (n, name, desc, fn) in enumerate(tiles):
    col = i % 2; row = i // 2
    x = 0.66 + col * 3.74
    y = 2.04 + row * 2.36
    pic(s, ASSETS / fn, x, y, 3.54, 2.27)
    # label bar
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 1.79), Inches(3.54), Inches(0.48))
    bar.fill.solid(); bar.fill.fore_color.rgb = RGBColor(6, 11, 16); bar.line.fill.background(); bar.shadow.inherit = False
    add_text(s, n, x + 0.12, y + 1.89, 0.34, 0.18, size=7.2, color=GREEN, bold=True, font=MONO)
    add_text(s, name, x + 0.46, y + 1.86, 1.48, 0.20, size=8.2, color=INK, bold=True)
    add_text(s, desc, x + 2.02, y + 1.89, 1.40, 0.18, size=6.4, color=MUTED, align=PP_ALIGN.RIGHT)

# right panel
panel(s, 8.16, 2.04, 4.50, 4.70, fill=CARD_2, line=BORDER)
add_text(s, "WATCH FOR", 8.40, 2.24, 2.0, 0.22, size=8.2, color=GREEN, bold=True)
for i, t in enumerate(["Calibration locks without a restart",
                       "One gaze target, one fist, one action",
                       "A stroke that follows the eye",
                       "The same loop under a game timer"]):
    y = 2.61 + i * 0.61
    add_text(s, f"0{i+1}", 8.40, y, 0.34, 0.22, size=7.3, color=GREEN, bold=True, font=MONO)
    add_text(s, t, 8.76, y - 0.02, 3.55, 0.44, size=9.3, color=INK, line_spacing=1.04)

line(s, 8.40, 5.13, 12.40, 5.13, color=RGBColor(31, 48, 62), width=0.7)
add_text(s, "FALLBACK", 8.40, 5.26, 1.2, 0.22, size=7.4, color=AMBER, bold=True)
add_text(s, "If the camera drops, I switch to the recorded walkthrough and say so.",
         8.40, 5.52, 3.90, 0.50, size=8.2, color=MUTED, line_spacing=1.1)
add_text(s, "STILLS: CAMERA-FREE / RUNNER LABELED AUTO-DEMO", 8.40, 6.38, 3.95, 0.20, size=6.2, color=DIM, font=MONO)

notes(s, """
Now the demo. I’ll keep narration to four cues. First, calibration: nine points, one second each; if the head moves, the point pauses instead of restarting. Second, joint click: look at a target, hold, then close your fist to confirm. Third, draw: gaze moves the pen, gesture changes tools. Fourth, runner: continuous gaze steering plus gesture actions under load. Watch the output, not the cursor.
[If live] I’ll run it live; if the camera drops, the recorded walkthrough is the fallback. [If recorded] This is the recorded walkthrough.
Demo should take two minutes. At the end: “That is the core loop: point, commit, act.”
""")

# =====================================================================
# 06 ARCHITECTURE
# =====================================================================
s = new_slide(6, "05 / The system", "One stream. Two models. One intent layer.",
              "Browser-first, local-only inference, one camera lifecycle.", title_size=34, title_w=11.8)

cols = [
    ("01", "SENSE", ["1080p camera", "one active stream", "frames stay local"]),
    ("02", "PERCEIVE", ["Face Landmarker", "gaze features", "Gesture Recognizer", "21 hand landmarks"]),
    ("03", "DECIDE", ["9-point calibration", "EMA + magnetic snap", "3 stable frames", "900 ms cooldown"]),
    ("04", "ACT", ["5 workbench modules", "control backend", "Playwright bridge"]),
]
xs = [0.66, 3.82, 6.98, 10.14]
for i, (n, name, items) in enumerate(cols):
    x = xs[i]
    accent_panel(s, x, 1.98, 2.72, 3.15, fill=(RGBColor(12, 23, 19) if i == 3 else CARD), line=(BORDER_GREEN if i == 3 else BORDER))
    add_text(s, n, x + 0.18, 2.16, 0.36, 0.2, size=7.8, color=GREEN, bold=True, font=MONO)
    add_text(s, name, x + 0.18, 2.43, 2.2, 0.3, size=12.5, color=INK, bold=True)
    line(s, x + 0.18, 2.82, x + 2.52, 2.82, color=RGBColor(31, 48, 62), width=0.6)
    for j, item in enumerate(items):
        add_text(s, item, x + 0.18, 2.98 + j * 0.43, 2.35, 0.32, size=8.8, color=MUTED, line_spacing=1.0)
    if i < 3:
        line(s, x + 2.74, 3.55, x + 3.06, 3.55, color=GREEN, width=1.2, arrow=True)

# bottom callouts
panel(s, 0.66, 5.43, 5.86, 1.12, fill=RGBColor(12, 23, 19), line=BORDER_GREEN)
add_text(s, "PRIVACY", 0.88, 5.61, 1.0, 0.22, size=7.5, color=GREEN, bold=True)
add_text(s, "Camera frames never leave the machine. No server GPU, no upload path.",
         0.88, 5.88, 5.35, 0.46, size=9.8, color=INK, line_spacing=1.1)

panel(s, 6.78, 5.43, 5.86, 1.12, fill=CARD, line=BORDER)
add_text(s, "COLD START", 7.00, 5.61, 1.3, 0.22, size=7.5, color=AMBER, bold=True)
add_text(s, "About 11.9 MB of wasm + model on first calibration, then cached by the browser.",
         7.00, 5.88, 5.35, 0.46, size=9.8, color=INK, line_spacing=1.1)

add_text(s, "No framework, no bundler: native ES modules so the demo is inspectable and portable.",
         0.68, 6.73, 11.6, 0.24, size=7.6, color=DIM, italic=True)

notes(s, """
Architecturally, one 1080p stream enters the browser. Face Landmarker produces gaze features; a per-user nine-point calibration maps them to screen coordinates; smoothing and magnetic snap make them usable as a pointer. In parallel, Gesture Recognizer produces 21 hand landmarks; a small state machine turns them into six commands. The intent layer routes both to the workbench modules or to the control backend, which drives a real browser through Playwright. Everything runs locally; frames never leave the machine. The first calibration downloads about 11.9 megabytes of wasm and model, then it is cached. The trade-off is cold-start weight, not privacy.
""")

# =====================================================================
# 07 INTERACTION ENGINEERING
# =====================================================================
s = new_slide(7, "06 / Interaction engineering", "Stability is engineered, not hoped for.",
              "Three mechanisms that turn noisy signals into intentional input.", title_size=34, title_w=11.7)

eng = [
    ("01", "GAZE", "smooth → snap → dwell", [
        ("EMA", "removes jitter"),
        ("SNAP", "≤ 72 px magnet"),
        ("DWELL", "650 ms fallback"),
    ], "Pointer that feels steady, not laggy."),
    ("02", "GESTURE", "stable → fire → cooldown", [
        ("ENTER", "3 stable frames"),
        ("COOLDOWN", "900 ms"),
        ("FREEZE", "handBusyUntil +480 ms"),
    ], "One physical action, one command."),
    ("03", "CAMERA", "release → rebind → resume", [
        ("SWITCH", "iframe → about:blank"),
        ("WAIT", "track ended"),
        ("RESUME", "next module"),
    ], "No leaked stream, no frozen preview."),
]
for i, (n, name, sub, items, foot) in enumerate(eng):
    x = 0.66 + i * 4.12
    panel(s, x, 1.95, 3.9, 4.28, fill=CARD, line=BORDER)
    add_text(s, n, x + 0.2, 2.14, 0.36, 0.2, size=7.8, color=GREEN, bold=True, font=MONO)
    add_text(s, name, x + 0.2, 2.41, 2.8, 0.3, size=13, color=INK, bold=True)
    add_text(s, sub, x + 0.2, 2.78, 3.4, 0.3, size=9.5, color=CYAN, font=MONO)
    line(s, x + 0.2, 3.17, x + 3.68, 3.17, color=RGBColor(31, 48, 62), width=0.6)
    for j, (tag, txt) in enumerate(items):
        y = 3.34 + j * 0.62
        add_text(s, tag, x + 0.2, y, 0.95, 0.22, size=6.8, color=GREEN, bold=True, font=MONO)
        add_text(s, txt, x + 1.18, y - 0.02, 2.35, 0.28, size=8.8, color=INK)
    add_text(s, foot, x + 0.2, 5.57, 3.4, 0.42, size=8.3, color=MUTED, italic=True)

# bottom
add_text(s, "Failure modes handled: double-fire, hover drift, camera leak, module crash.",
         0.68, 6.48, 10.2, 0.3, size=10.5, color=INK, bold=True)
chip(s, "ONE INSTANCE", 11.25, 6.42, 1.42, 0.30, fg=GREEN, size=7.2)

notes(s, """
The hard part is not the model; it is making noisy input feel intentional. Three mechanisms. One: gaze is smoothed, then snapped to nearby targets; dwell is a fallback, not the only click. Two: a gesture must be stable for three frames, then it fires with a 900 ms cooldown; during the action we freeze gaze dwell for 480 ms so the two channels don’t double-fire. Three: switching modules navigates the iframe to about:blank first, waits for the video track to end, then removes it; that is how we keep one camera stream alive. These are the details that make a demo feel stable.
""")

# =====================================================================
# 08 EVIDENCE
# =====================================================================
s = new_slide(8, "07 / Evidence", "What we can prove — and what we cannot.",
              "A ladder, not a wall of green checkmarks.", title_size=34, title_w=11.8)

# column 1
panel(s, 0.66, 1.95, 3.9, 4.08, fill=RGBColor(12, 23, 19), line=BORDER_GREEN)
add_text(s, "PROVEN", 0.88, 2.14, 1.2, 0.22, size=8, color=GREEN, bold=True)
for i, (v, l) in enumerate([("17/17", "benchmark unit tests"), ("3/3", "E2E · Chromium + Chrome"), ("7/7", "gesture harness")]):
    y = 2.48 + i * 1.03
    add_text(s, v, 0.88, y, 1.45, 0.48, size=25, color=GREEN, bold=True)
    add_text(s, l, 2.35, y + 0.06, 1.95, 0.42, size=8.5, color=INK, line_spacing=1.05)
add_text(s, "CI green on main", 0.88, 5.55, 3.2, 0.24, size=7.8, color=MUTED, font=MONO)

# column 2
panel(s, 4.72, 1.95, 3.9, 4.08, fill=CARD, line=RGBColor(60, 47, 31))
add_text(s, "MEASURED, NARROW", 4.94, 2.14, 2.4, 0.22, size=8, color=AMBER, bold=True)
add_text(s, "5.2–6.7 %", 4.94, 2.48, 3.2, 0.5, size=27, color=AMBER, bold=True)
add_text(s, "leave-one-out calibration error, 1 user", 4.94, 3.00, 3.2, 0.32, size=8.4, color=MUTED)
add_text(s, "≈ 60–90 px", 4.94, 3.55, 2.3, 0.42, size=19, color=INK, bold=True)
add_text(s, "at 1080p; center usable, corners worse", 4.94, 3.98, 3.2, 0.3, size=8.2, color=MUTED)
add_text(s, "6/7", 4.94, 4.56, 0.85, 0.36, size=17, color=INK, bold=True)
add_text(s, "draw checks; fast-stroke case untested", 5.78, 4.61, 2.4, 0.45, size=8.1, color=MUTED, line_spacing=1.05)
add_text(s, "One machine, one participant — not a population claim.",
         4.94, 5.55, 3.25, 0.28, size=7.4, color=DIM, italic=True)

# column 3
panel(s, 8.78, 1.95, 3.86, 4.08, fill=CARD, line=BORDER)
add_text(s, "NOT YET", 9.00, 2.14, 1.2, 0.22, size=8, color=DIM, bold=True)
not_yet = ["Formal 3-person user study", "Dual-test pixel baseline", "Multi-user calibration", "Sustained-use ergonomics"]
for i, t in enumerate(not_yet):
    y = 2.57 + i * 0.62
    add_text(s, "—", 9.00, y, 0.24, 0.24, size=10, color=DIM, bold=True)
    add_text(s, t, 9.28, y - 0.03, 3.0, 0.3, size=9.2, color=MUTED)
add_text(s, "We will not turn a demo into a user study by narrating it.",
         9.00, 5.28, 3.2, 0.5, size=8.1, color=AMBER, line_spacing=1.12)

# bottom callout
panel(s, 0.66, 6.18, 11.98, 0.56, fill=RGBColor(17, 23, 31), line=RGBColor(48, 40, 27), radius=0.18)
add_text(s, "Benchmark tiles are synthetic sample data: a test harness, not accuracy evidence.  Next: 3 users × 3 scenarios, pre-registered metrics.",
         0.88, 6.32, 11.55, 0.26, size=8.8, color=INK, bold=True)

notes(s, """
Now the evidence. We can prove the software contracts: 17 benchmark unit tests, 3 end-to-end browser tests, and a green CI. The gesture harness passes seven of seven checks. On one user and one machine, nine-point calibration went from a failed 50.4% leave-one-out error to 5.2–6.7%, roughly 60 to 90 pixels at 1080p; center targets are usable, corners are worse. That is a real measurement, but it is one person, so we do not generalize it. We cannot yet prove a formal user outcome: no three-person study, no dual-test pixel baseline, and the draw fast-stroke case is still untested. The benchmark page is a test harness; its numbers are synthetic and we do not present them as accuracy. This is the honest boundary.
""")

# =====================================================================
# 09 DELIVERY
# =====================================================================
s = new_slide(9, "08 / Delivery", "From a local demo to one URL.",
              "The artifact a judge can open, and a non-technical user can install.", title_size=34, title_w=11.8)

# pipeline
add_text(s, "RELEASE PATH", 0.68, 1.98, 2.0, 0.22, size=8, color=GREEN, bold=True)
steps = [("BUILD", "static site"), ("RELEASE", "atomic symlink"), ("SERVE", "Caddy + zstd"), ("ROLLBACK", "health check")]
for i, (name, sub) in enumerate(steps):
    x = 0.66 + i * 2.96
    panel(s, x, 2.30, 2.62, 0.92, fill=(RGBColor(12, 23, 19) if i == 3 else CARD), line=(BORDER_GREEN if i == 3 else BORDER), radius=0.1)
    add_text(s, name, x + 0.16, 2.45, 1.9, 0.22, size=8.5, color=GREEN, bold=True)
    add_text(s, sub, x + 0.16, 2.70, 2.2, 0.22, size=7.8, color=MUTED, font=MONO)
    if i < 3:
        line(s, x + 2.64, 2.76, x + 2.94, 2.76, color=GREEN, width=1.1, arrow=True)

# big metrics
metric(s, "11.9 MB", "first calibration  ·  down from 20.2", 0.68, 3.52, 3.6, color=GREEN, value_size=27, label_size=7.5)
metric(s, "68 MB", "macOS arm64 installer  ·  models local", 4.42, 3.52, 3.6, color=CYAN, value_size=27, label_size=7.5)
metric(s, "1 cmd", "deploy  /  rollback", 8.16, 3.52, 1.8, color=INK, value_size=27, label_size=7.5)
metric(s, "3/3", "E2E  ·  fresh / warm / cancel", 9.92, 3.52, 2.6, color=INK, value_size=27, label_size=7.5)

line(s, 0.68, 4.58, 12.66, 4.58, color=RGBColor(31, 48, 62), width=0.7)

# URL block
panel(s, 0.66, 4.82, 7.3, 1.05, fill=RGBColor(8, 15, 21), line=BORDER_GREEN, radius=0.12)
add_text(s, "PUBLIC DEMO", 0.88, 5.00, 1.4, 0.22, size=7.5, color=GREEN, bold=True)
add_text(s, "alexiax.com/air-controller/", 0.88, 5.29, 6.0, 0.34, size=16, color=INK, bold=True, font=MONO)
add_text(s, "no install, no login", 5.30, 5.37, 2.2, 0.22, size=7.8, color=MUTED, align=PP_ALIGN.RIGHT)

# install note
panel(s, 8.12, 4.82, 4.54, 1.05, fill=CARD, line=BORDER, radius=0.12)
add_text(s, "INSTALL", 8.34, 5.00, 1.2, 0.22, size=7.5, color=AMBER, bold=True)
add_text(s, "Drag to Applications. First launch ~130 s while Chromium downloads once.",
         8.34, 5.27, 4.0, 0.45, size=8.4, color=MUTED, line_spacing=1.08)

# caveats
add_text(s, "Known limits", 0.68, 6.16, 1.5, 0.22, size=7.8, color=DIM, bold=True)
add_text(s, "macOS arm64 only  ·  not notarized (right-click → Open)  ·  Intel build pending  ·  no DMG download on the public page",
         0.68, 6.42, 11.8, 0.30, size=8.3, color=MUTED)

notes(s, """
Delivery is part of the product. The site is a static build behind Caddy; releases are atomic symlinks with a health check and a one-command rollback. We cut first calibration from 20.2 to 11.9 megabytes by lazy-loading and reusing the prefetched bytes. The install package is 68 megabytes, macOS arm64, with models local so it works offline after setup. First launch is about 130 seconds because Chromium is downloaded once; after that it opens immediately. It is not notarized yet, and Intel is still pending. But a judge can open the URL, and a non-technical user can drag the app into Applications.
""")

# =====================================================================
# 10 TEAM / PROCESS / AI
# =====================================================================
s = new_slide(10, "09 / Team + process", "Four owners. One release.",
              "115 commits, one integration path, and AI used as a tool — not as evidence.", title_size=34, title_w=11.8)

team = [
    ("QX", "Qianyu Xu", "47", "gaze · control · workbench · release"),
    ("EV", "Evelyn", "32", "docs · examples · requirements"),
    ("YY", "yuanheyiiii", "23", "heatmap · navigation"),
    ("TR", "Thriving-r", "13", "Air Canvas"),
]
for i, (initials, name, commits, role) in enumerate(team):
    col = i % 2; row = i // 2
    x = 0.66 + col * 3.12
    y = 1.95 + row * 1.78
    panel(s, x, y, 2.92, 1.54, fill=CARD, line=BORDER, radius=0.1)
    mon = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x + 0.18), Inches(y + 0.20), Inches(0.62), Inches(0.62))
    mon.adjustments[0] = 0.22
    mon.fill.solid(); mon.fill.fore_color.rgb = GREEN_DARK; mon.line.color.rgb = BORDER_GREEN; mon.line.width = Pt(0.8); mon.shadow.inherit = False
    add_text(s, initials, x + 0.18, y + 0.30, 0.62, 0.25, size=10.5, color=GREEN, bold=True, align=PP_ALIGN.CENTER)
    add_text(s, name, x + 0.92, y + 0.21, 1.8, 0.26, size=10.2, color=INK, bold=True)
    add_text(s, f"{commits} commits", x + 0.92, y + 0.50, 1.5, 0.22, size=7.4, color=GREEN, font=MONO)
    add_text(s, role, x + 0.18, y + 0.98, 2.6, 0.42, size=7.8, color=MUTED, line_spacing=1.08)

# right process evidence
panel(s, 7.02, 1.95, 5.64, 4.18, fill=CARD_2, line=BORDER)
add_text(s, "PROCESS EVIDENCE", 7.26, 2.14, 2.3, 0.22, size=8, color=GREEN, bold=True)
proc = [
    ("REQ", "requirements freeze + walkthroughs"),
    ("HANDOFF", "scope, state, next owner"),
    ("CI", "17 unit + 3 E2E, on every push"),
    ("OPS", "deploy + rollback runbook"),
    ("DEMO", "red-line checklists for every module"),
]
for i, (tag, txt) in enumerate(proc):
    y = 2.50 + i * 0.58
    add_text(s, tag, 7.26, y, 0.9, 0.22, size=6.9, color=CYAN, bold=True, font=MONO)
    add_text(s, txt, 8.14, y - 0.02, 4.1, 0.32, size=8.8, color=INK)

# AI strip
panel(s, 7.02, 6.23, 5.64, 0.62, fill=RGBColor(17, 23, 31), line=RGBColor(48, 40, 27), radius=0.14)
add_text(s, "AI USE", 7.24, 6.34, 0.9, 0.22, size=6.8, color=AMBER, bold=True)
add_text(s, "review · test scaffolding · docs · debugging.  Every suggestion verified by a test, screenshot, or commit.",
         8.02, 6.32, 4.42, 0.40, size=7.4, color=MUTED, line_spacing=1.04)

# big number
add_text(s, "115", 0.68, 5.58, 1.6, 0.55, size=30, color=GREEN, bold=True)
add_text(s, "COMMITS  /  4 AUTHORS", 0.70, 6.16, 2.8, 0.24, size=7.2, color=MUTED, bold=True)

notes(s, """
We worked as four owners, not four slide editors. I owned the gaze/control/delivery spine; [teammate] owned the draw module; [teammate] owned docs and examples; [teammate] owned heatmap and navigation. 115 commits, four authors. The process evidence is public: requirements freeze, HANDOFF, CI logs, E2E, deployment and rollback docs. AI was used for code review, test scaffolding, documentation, and debugging. Every AI suggestion was checked against a test, a screenshot, or a commit. We did not use AI to invent benchmark data, and we label synthetic data wherever it appears.
""")

# =====================================================================
# 11 CLOSE
# =====================================================================
s = new_slide(11, "10 / Close", "The interface disappears\nwhen the task doesn't.", title_size=42, title_w=11.8)

add_text(s, "WHAT WE CHOSE", 0.68, 2.30, 2.4, 0.22, size=8, color=GREEN, bold=True)
chosen = ["Gaze proposes; gesture commits.", "One workbench, five stress tests.", "Browser-first, local inference."]
for i, t in enumerate(chosen):
    bullet(s, t, 0.68, 2.64 + i * 0.52, 5.2, size=11.6)

add_text(s, "WHAT'S NEXT", 6.72, 2.30, 2.4, 0.22, size=8, color=CYAN, bold=True)
nxt = ["3 users × 3 scenarios, pre-registered.", "Multi-user calibration + ergonomics.", "Intel build + notarization."]
for i, t in enumerate(nxt):
    bullet(s, t, 6.72, 2.64 + i * 0.52, 5.6, size=11.6, dot_color=CYAN)

line(s, 0.68, 4.82, 12.66, 4.82, color=RGBColor(31, 48, 62), width=0.7)

add_text(s, "Thank you.", 0.68, 5.18, 4.0, 0.55, size=31, color=INK, bold=True)
add_text(s, "Questions — including the uncomfortable ones.", 0.70, 5.78, 5.4, 0.3, size=12, color=MUTED)
chip(s, "alexiax.com/air-controller/", 0.70, 6.39, 3.15, 0.34, fg=GREEN, size=7.4, mono=True)
add_text(s, "Team Air Controller  ·  Demo Day 2026", 4.35, 6.43, 4.2, 0.24, size=7.6, color=DIM, bold=True)

notes(s, """
Close on the human outcome, not the model. If the interface works, the user stops thinking about gaze, gesture, calibration, or latency. They just do the task. We have a working loop, a real public URL, and a clear next study. Thank you — I’ll take questions.
""")

# =====================================================================
# A1 METRICS
# =====================================================================
s = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(s)
header(s, "A1", "Appendix / metrics", "Metrics we can defend.", "Thresholds, observed values, and the boundary of each claim.", title_size=32, title_w=11.8)
footer(s, 12, total=14)

rows = [
    ("Gaze accuracy", "< 70 px", "5.2–6.7 % LOO; ≈ 60–90 px @1080p", "1 user, 1 machine; corners worse"),
    ("Joint hit rate", "≥ 80 %", "Not yet measured end-to-end", "dual-test UI ready; no claim"),
    ("Action latency", "< 3 s", "Instrumented, not yet reported", "do not quote a demo stopwatch"),
    ("Gesture", "6 classes", "7/7 harness checks", "no false-positive field study"),
    ("Draw", "stable stroke", "6/7 injected checks", "fast-stroke dropout untested"),
    ("E2E", "3/3", "fresh · warm · cancel", "Chromium + Chrome only"),
    ("Package", "one install", "68 MB; ~130 s first launch", "macOS arm64; not notarized"),
]
# header row
add_text(s, "CLAIM", 0.68, 1.98, 2.4, 0.24, size=7.4, color=MUTED, bold=True)
add_text(s, "TARGET", 3.30, 1.98, 1.8, 0.24, size=7.4, color=MUTED, bold=True)
add_text(s, "OBSERVED", 5.18, 1.98, 3.5, 0.24, size=7.4, color=MUTED, bold=True)
add_text(s, "BOUNDARY", 8.92, 1.98, 3.6, 0.24, size=7.4, color=MUTED, bold=True)
line(s, 0.68, 2.26, 12.66, 2.26, color=RGBColor(31, 48, 62), width=0.8)
for i, (a, b, c, d) in enumerate(rows):
    y = 2.40 + i * 0.59
    col = GREEN if i in (0, 3, 5) else (AMBER if i in (1, 2, 6) else INK)
    add_text(s, a, 0.68, y, 2.3, 0.26, size=9.3, color=INK, bold=True)
    add_text(s, b, 3.30, y, 1.7, 0.26, size=8.5, color=col, font=MONO)
    add_text(s, c, 5.18, y, 3.55, 0.26, size=8.6, color=INK)
    add_text(s, d, 8.92, y, 3.65, 0.26, size=8.2, color=MUTED)

add_text(s, "Source: benchmark/__tests__, scripts/e2e, docs/gaze/15-unified-calibration.md, docs/部署与回滚.md.",
         0.68, 6.72, 11.9, 0.22, size=7.2, color=DIM, font=MONO)

notes(s, "Appendix. Use this only if asked for exact numbers or sources. The key distinction is target versus observed versus boundary.")

# =====================================================================
# A2 FILE MAP
# =====================================================================
s = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(s)
header(s, "A2", "Appendix / implementation", "Architecture / file map.", "Where each part of the claim lives.", title_size=32, title_w=11.8)
footer(s, 13, total=14)

groups = [
    ("workbench/", ["modules.json", "index.html", "gaze host + camera mutex"]),
    ("shared/", ["gaze/", "gesture/", "camera + calibration"]),
    ("modules", ["benchmark/", "draw/", "air-runner/", "gaze-heatmap/"]),
    ("control-backend/", ["Playwright bridge", "launcher + installer", "targets/"]),
    ("scripts/", ["serve.py", "e2e/run_e2e.py", "release/rollback"]),
]
for i, (head, items) in enumerate(groups):
    x = 0.66 + (i % 3) * 4.08
    y = 1.98 + (i // 3) * 2.06
    panel(s, x, y, 3.82, 1.78, fill=CARD, line=BORDER, radius=0.1)
    add_text(s, head, x + 0.18, y + 0.17, 3.4, 0.26, size=11.5, color=GREEN, bold=True, font=MONO)
    for j, item in enumerate(items):
        add_text(s, item, x + 0.18, y + 0.58 + j * 0.32, 3.4, 0.24, size=8.4, color=MUTED, font=MONO)

panel(s, 0.66, 5.98, 11.98, 0.72, fill=RGBColor(12, 23, 19), line=BORDER_GREEN, radius=0.14)
add_text(s, "INVARIANT", 0.88, 6.12, 1.2, 0.22, size=7.4, color=GREEN, bold=True)
add_text(s, "One active camera stream. One calibrated pointer. Modules are replaceable; the integration contract is not.",
         1.92, 6.09, 10.3, 0.34, size=9.0, color=INK, bold=True)

notes(s, "Appendix. This is the map I use when someone asks where a specific part lives.")

# =====================================================================
# A3 EVIDENCE INDEX
# =====================================================================
s = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(s)
header(s, "A3", "Appendix / evidence index", "Evidence index.", "Every strong claim has a path, a command, or a URL.", title_size=32, title_w=11.8)
footer(s, 14, total=14)

evidence = [
    ("TESTS", "benchmark/__tests__/*.test.mjs", "17 unit tests"),
    ("E2E", "scripts/e2e/run_e2e.py", "fresh / warm / cancel"),
    ("CALIBRATION", "docs/gaze/15-unified-calibration.md", "9-point + 5-point protocol"),
    ("OPS", "docs/部署与回滚.md", "release + rollback"),
    ("DRAW", "docs/隔空画画Demo-交付说明与红线自查.md", "6/7 verification notes"),
    ("RUNNER", "docs/眼动手势跑酷Demo-交付说明与红线自查.md", "input labels + fallback"),
    ("BENCHMARK", "benchmark/README.md", "synthetic:true warning"),
    ("PUBLIC", "https://alexiax.com/air-controller/", "live demo"),
]
for i, (tag, path, note) in enumerate(evidence):
    col = i % 2; row = i // 2
    x = 0.66 + col * 6.06
    y = 1.98 + row * 1.10
    add_text(s, tag, x, y, 1.12, 0.22, size=6.8, color=GREEN, bold=True, font=MONO)
    add_text(s, path, x + 1.20, y - 0.02, 4.45, 0.28, size=8.2, color=INK, font=MONO)
    add_text(s, note, x + 1.20, y + 0.29, 4.5, 0.24, size=7.4, color=MUTED)
    if row < 3:
        line(s, x, y + 0.92, x + 5.78, y + 0.92, color=RGBColor(24, 37, 48), width=0.6)

line(s, 0.66, 6.12, 12.66, 6.12, color=RGBColor(35, 54, 40), width=0.8)
add_text(s, "RULE", 0.68, 6.31, 0.8, 0.22, size=7.2, color=GREEN, bold=True, font=MONO)
add_text(s, "No path, no claim. If a number is not traceable here, it does not go in the deck.",
         1.28, 6.28, 10.9, 0.30, size=10.0, color=INK, bold=True)

notes(s, "Appendix. Use this as a lookup table during Q&A, not as a slide to read aloud.")

# ---------- save ----------
OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("saved", OUT)
print("slides", len(prs.slides))
