"""Generate the cartoon-style profile SVGs (header + project cards), light and dark."""
import base64
import io
import math
import sys

from PIL import Image, ImageFont

# Set by the caller when run as a script. scripts/oss.py imports this module and
# sets AVATAR_B64 from the avatar already embedded in assets/header-dark.svg.
AVATAR = None
AVATAR_B64 = None

FONT = "ui-rounded,'SF Pro Rounded','Segoe UI',-apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif"
_measure = ImageFont.truetype("DejaVuSans-Bold.ttf", 100)


def tw(text, size):
    # DejaVu Bold runs wider than the system fonts GitHub viewers get, so scale down a bit.
    return _measure.getlength(text) * size / 100 * 0.9


INK = "#0b0c0e"
NAVY = "#0a2f6e"
NAVY_HI = "#1d4ea8"
GLOW = "#3aa6ec"
SKIN = "#e8c38f"
GRAY = "#5f5e59"

THEMES = {
    "dark": dict(
        bg=GRAY, card=NAVY, title="#f6ead6", name="#f6ead6", body="#d6deea", sub="#efe4d2",
        chip=NAVY, chip_text="#f6ead6", shadow=INK, outline=INK, muted="#d9d2c5",
        orbit="#efe4d2", name_shadow=NAVY, pill_tag=GLOW, pill_tag_text=INK,
        tech=GRAY, tech_text="#f6ead6",
    ),
    "light": dict(
        bg="#f1e6d3", card="#fbf6ec", title=NAVY, name=NAVY_HI, body="#3a3b40", sub="#3a3b40",
        chip="#fbf6ec", chip_text=NAVY, shadow=INK, outline=INK, muted="#55565c",
        orbit=GRAY, name_shadow=GLOW, pill_tag=GLOW, pill_tag_text=INK,
        tech=SKIN, tech_text=INK,
    ),
}


def pill(x, y, text, size, fill, color, t, h=None, pad=16, shadow=3, weight=700):
    h = h or round(size * 2)
    w = round(tw(text, size) + pad * 2)
    r = h / 2
    return (
        f'<rect x="{x + shadow}" y="{y + shadow}" width="{w}" height="{h}" rx="{r}" fill="{t["shadow"]}"/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{t["outline"]}" stroke-width="2.5"/>'
        f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + size * 0.36:.1f}" text-anchor="middle" font-size="{size}" '
        f'font-weight="{weight}" fill="{color}">{text}</text>',
        w,
    )


def avatar_data():
    if AVATAR_B64:
        return AVATAR_B64
    im = Image.open(AVATAR).convert("RGB").resize((240, 240), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return base64.b64encode(buf.getvalue()).decode()


def header(t, merged):
    W, H = 1200, 300
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">']
    s.append(
        '<defs><clipPath id="av"><circle cx="985" cy="150" r="78"/></clipPath>'
        f'<radialGradient id="glow"><stop offset="0.6" stop-color="{GLOW}" stop-opacity="0.55"/>'
        f'<stop offset="1" stop-color="{GLOW}" stop-opacity="0"/></radialGradient></defs>'
    )
    # card with a hard offset shadow
    s.append(f'<rect x="12" y="12" width="{W - 16}" height="{H - 16}" rx="28" fill="{t["shadow"]}"/>')
    s.append(f'<rect x="3" y="3" width="{W - 16}" height="{H - 16}" rx="28" fill="{t["bg"]}" stroke="{t["outline"]}" stroke-width="4"/>')
    # name with a cartoon outline and a coloured drop
    s.append(f'<text x="67" y="101" font-size="60" font-weight="800" fill="{t["name_shadow"]}" stroke="{INK}" stroke-width="4" stroke-linejoin="round" paint-order="stroke">Prince Kumar</text>')
    s.append(f'<text x="62" y="96" font-size="60" font-weight="800" fill="{t["name"]}" stroke="{INK}" stroke-width="4" stroke-linejoin="round" paint-order="stroke">Prince Kumar</text>')
    # subtitle, with the ring icon from the cards between the three areas
    x = 64
    for i, word in enumerate(["AI agents", "LLM evaluation", "ML systems"]):
        if i:
            s.append(f'<circle cx="{x + 14:.1f}" cy="134" r="8" fill="{NAVY}" stroke="{INK}" stroke-width="2.5"/>')
            s.append(f'<circle cx="{x + 14:.1f}" cy="134" r="4.2" fill="none" stroke="{GLOW}" stroke-width="2.5"/>')
            x += 28
        s.append(f'<text x="{x:.1f}" y="142" font-size="22" font-weight="800" fill="{t["sub"]}">{word}</text>')
        x += tw(word, 22) + 4
    x = 64
    for text, fill, color in [
        ("CS @ BITS Pilani", t["chip"], t["chip_text"]),
        ("Meta PyTorch OpenEnv finalist", GLOW, INK),
        (f"{merged} merged OSS PRs", SKIN, INK),
    ]:
        p, w = pill(x, 168, text, 16, fill, color, t, h=36)
        s.append(p)
        x += w + 14
    # the question in a speech bubble whose tail points at the avatar
    q = "How do we know an AI system is actually reliable, and not just lucky?"
    bw, bx, by, bh = round(tw(q, 16.5) + 40), 56, 226, 40
    tail = f"{bx + bw - 4},{by + 8} {bx + bw + 30},{by + 2} {bx + bw - 4},{by + bh - 10}"
    tail_s = f"{bx + bw},{by + 12} {bx + bw + 34},{by + 6} {bx + bw},{by + bh - 6}"
    s.append(f'<polygon points="{tail_s}" fill="{INK}"/>')
    s.append(f'<rect x="{bx + 4}" y="{by + 4}" width="{bw}" height="{bh}" rx="{bh / 2}" fill="{INK}"/>')
    s.append(f'<polygon points="{tail}" fill="{t["card"]}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    s.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="{bh / 2}" fill="{t["card"]}" stroke="{INK}" stroke-width="3"/>')
    s.append(f'<rect x="{bx + bw - 7}" y="{by + 10}" width="6" height="{bh - 21}" fill="{t["card"]}"/>')
    # typed out, held, then typed again (SMIL, so it plays inside an <img>; without SMIL the full text shows)
    s.append(f'<clipPath id="type"><rect x="{bx + 12}" y="{by}" width="{bw - 16}" height="{bh}">'
             f'<animate attributeName="width" values="0;{bw - 16};{bw - 16};0" keyTimes="0;0.35;0.92;1" dur="9s" repeatCount="indefinite"/></rect></clipPath>')
    s.append(f'<text x="{bx + 20}" y="{by + bh / 2 + 6}" font-size="16.5" font-style="italic" font-weight="700" fill="{t["title"]}" clip-path="url(#type)">{q}</text>')

    # avatar inside a glowing headphone-style ring, with the agent loop around it
    cx, cy, R = 985, 150, 112
    s.append(f'<g><circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{t["orbit"]}" stroke-width="2.5" stroke-dasharray="7 8" opacity="0.8"/>'
             f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="40s" repeatCount="indefinite"/></g>')
    for deg in (45, 135, 225, 315):
        a = math.radians(deg)
        px, py = cx + R * math.cos(a), cy + R * math.sin(a)
        # clockwise tangent in screen coords
        dx, dy = -math.sin(a), math.cos(a)
        nx, ny = math.cos(a), math.sin(a)
        tip = (px + dx * 9, py + dy * 9)
        b1 = (px - dx * 5 + nx * 7, py - dy * 5 + ny * 7)
        b2 = (px - dx * 5 - nx * 7, py - dy * 5 - ny * 7)
        s.append(f'<polygon points="{tip[0]:.1f},{tip[1]:.1f} {b1[0]:.1f},{b1[1]:.1f} {b2[0]:.1f},{b2[1]:.1f}" fill="{GLOW}" stroke="{INK}" stroke-width="1.5" stroke-linejoin="round"/>')
    s.append(f'<circle cx="{cx}" cy="{cy}" r="100" fill="url(#glow)"><animate attributeName="r" values="96;108;96" dur="3.5s" repeatCount="indefinite"/></circle>')
    s.append(f'<circle cx="{cx + 6}" cy="{cy + 6}" r="88" fill="{INK}"/>')
    s.append(f'<circle cx="{cx}" cy="{cy}" r="88" fill="{NAVY}" stroke="{INK}" stroke-width="4"/>')
    s.append(f'<circle cx="{cx}" cy="{cy}" r="83" fill="none" stroke="{GLOW}" stroke-width="6"/>')
    s.append(f'<image x="{cx - 78}" y="{cy - 78}" width="156" height="156" clip-path="url(#av)" xlink:href="data:image/jpeg;base64,{avatar_data()}"/>')
    s.append(f'<circle cx="{cx}" cy="{cy}" r="78" fill="none" stroke="{INK}" stroke-width="3"/>')
    # a comet runs the loop once every 8 s and each step lights up as it passes
    s.append(f'<g><circle cx="{cx}" cy="{cy - R}" r="13" fill="{GLOW}" opacity="0.35"/>'
             f'<circle cx="{cx}" cy="{cy - R}" r="7" fill="{GLOW}" stroke="{INK}" stroke-width="2.5"/>'
             f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="8s" repeatCount="indefinite"/></g>')
    for label, (lx, ly) in {
        "perceive": (cx, cy - R),
        "decide": (cx + R, cy),
        "act": (cx, cy + R),
        "observe": (cx - R, cy),
    }.items():
        w = tw(label, 14) + 26
        p, _ = pill(round(lx - w / 2), round(ly - 15), label, 14, t["chip"], t["chip_text"], t, h=30, pad=13)
        s.append(p)
    for i, (label, (lx, ly)) in enumerate({
        "perceive": (cx, cy - R),
        "decide": (cx + R, cy),
        "act": (cx, cy + R),
        "observe": (cx - R, cy),
    }.items()):
        w = tw(label, 14) + 26
        p, _ = pill(round(lx - w / 2), round(ly - 15), label, 14, GLOW, INK, t, h=30, pad=13)
        s.append(f'<g opacity="0">{p}<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;0.03;0.2;0.25;1" '
                 f'dur="8s" begin="{i * 2 - 0.15:.2f}s" repeatCount="indefinite"/></g>')
    s.append("</svg>")
    return "".join(s)


CARDS = {
    "ragleak": dict(
        title="ragleak", tag="PyPI + Marketplace",
        lines=["Tests RAG apps for documents shown to the", "wrong user: 10 checks, look-alike test data,", "canary codes. pytest helper and GitHub Action."],
        tech=["Python", "LangChain", "LlamaIndex", "Qdrant"],
    ),
    "openenv": dict(
        title="Email Triage Eval Env", tag="Hackathon finalist",
        lines=["Stateful benchmark for LLM agents: SLA deadlines,", "prompt-injection traps, Brier-score calibration,", "multi-seed evaluation."],
        tech=["Python", "OpenEnv", "Docker", "HF Spaces"],
    ),
    "agent": dict(
        title="Website Automation Agent", tag="LLM agent",
        lines=["Browser agent running a perceive, decide, act,", "observe loop. No hard-coded selectors, swappable", "LLM backends, full trace of every run."],
        tech=["TypeScript", "Playwright", "Gemini", "Groq"],
    ),
    "rag": dict(
        title="NotebookRAG", tag="Live demo",
        lines=["Ask questions about your PDFs. Every answer", "links back to the exact source passage", "it came from."],
        tech=["Next.js", "OpenAI", "Qdrant", "RAG"],
    ),
    "helpdesk": dict(
        title="HelpDesk", tag="DevSecOps",
        lines=["Support-ticketing app shipped through a full", "DevSecOps pipeline: CI, security scans, GitOps", "to AWS EKS, monitoring."],
        tech=["FastAPI", "Terraform", "Argo CD", "AWS EKS"],
    ),
}


def card(t, c):
    W, H = 600, 240
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">']
    s.append(f'<rect x="10" y="10" width="{W - 14}" height="{H - 14}" rx="22" fill="{t["shadow"]}"/>')
    s.append(f'<rect x="2" y="2" width="{W - 14}" height="{H - 14}" rx="22" fill="{t["card"]}" stroke="{t["outline"]}" stroke-width="4"/>')
    # headphone-ring accent: two glowing rings
    s.append(f'<circle cx="40" cy="44" r="13" fill="{NAVY}" stroke="{INK}" stroke-width="3"/>')
    s.append(f'<circle cx="40" cy="44" r="8" fill="none" stroke="{GLOW}" stroke-width="3.5"/>')
    s.append(f'<text x="64" y="53" font-size="23" font-weight="800" fill="{t["title"]}">{c["title"]}</text>')
    tag_w = tw(c["tag"], 13) + 28
    p, _ = pill(round(W - 30 - tag_w), 28, c["tag"], 13, t["pill_tag"], t["pill_tag_text"], t, h=28, pad=14, shadow=3, weight=800)
    s.append(p)
    for i, line in enumerate(c["lines"]):
        s.append(f'<text x="28" y="{98 + i * 26}" font-size="17" font-weight="500" fill="{t["body"]}">{line}</text>')
    x = 28
    for tech in c["tech"]:
        p, w = pill(x, 174, tech, 14.5, t["tech"], t["tech_text"], t, h=32, pad=14)
        s.append(p)
        x += w + 11
    s.append("</svg>")
    return "".join(s)


TOOLBOX = [
    ("Languages", ["Python", "TypeScript", "Java", "Go"]),
    ("Frameworks", ["FastAPI", "Node.js", "Spring", "Next.js", "React"]),
    ("Data and infra", ["PostgreSQL", "Redis", "Docker", "Kubernetes", "AWS", "Terraform", "GitHub Actions", "Prometheus", "Grafana"]),
    ("AI", ["LLM APIs", "Function calling", "Agent loops", "RAG", "Embeddings", "Agent evaluation", "Qdrant", "ChromaDB"]),
]


def toolbox(t):
    W = 1200
    x0, row_h, pill_h, gap = 228, 50, 34, 9
    rows = []
    for label, items in TOOLBOX:
        x, lines, line = x0, [], []
        for item in items:
            w = round(tw(item, 14) + 24)
            if line and x + w > W - 40:
                lines.append(line)
                line, x = [], x0
            line.append((x, item))
            x += w + gap
        lines.append(line)
        rows.append((label, lines))
    H = 40 + sum(len(lines) for _, lines in rows) * row_h + 14
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">']
    s.append(f'<rect x="12" y="12" width="{W - 16}" height="{H - 16}" rx="28" fill="{t["shadow"]}"/>')
    s.append(f'<rect x="3" y="3" width="{W - 16}" height="{H - 16}" rx="28" fill="{t["card"]}" stroke="{t["outline"]}" stroke-width="4"/>')
    y = 34
    frameworks = (NAVY_HI, "#f6ead6") if t["card"] == NAVY else (t["chip"], t["chip_text"])
    ai = (SKIN, INK) if t["card"] == NAVY else (NAVY, "#f6ead6")
    colors = [(t["tech"], t["tech_text"]), frameworks, (GLOW, INK), ai]
    for i, (label, lines) in enumerate(rows):
        fill, color = colors[i % len(colors)]
        s.append(f'<circle cx="46" cy="{y + pill_h / 2}" r="11" fill="{NAVY}" stroke="{INK}" stroke-width="3"/>')
        s.append(f'<circle cx="46" cy="{y + pill_h / 2}" r="6.5" fill="none" stroke="{GLOW}" stroke-width="3"/>')
        s.append(f'<text x="68" y="{y + pill_h / 2 + 7}" font-size="19" font-weight="800" fill="{t["title"]}">{label}</text>')
        for line in lines:
            for x, item in line:
                p, _ = pill(x, y, item, 14, fill, color, t, h=pill_h, pad=12)
                s.append(p)
            y += row_h
    s.append("</svg>")
    return "".join(s)


def button(t, text, style, arrow=True, ring=True, size=17):
    """A standalone pill button with the card shadow, sized to its text."""
    h, pad = round(size * 2.6), round(size * 1.05)
    fill, color = {
        "glow": (GLOW, INK),
        "skin": (SKIN, INK),
        "navy": (NAVY, "#f6ead6"),
        "plain": (t["chip"], t["chip_text"]),
        "muted": (t["tech"], t["tech_text"]),
    }[style]
    label = f"{text}  \u2197" if arrow else text
    left = 34 if ring else 0
    w = round(tw(label, size) + pad * 2 + left)
    W, H = w + 8, h + 8
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">']
    s.append(f'<rect x="5" y="5" width="{w}" height="{h}" rx="{h / 2}" fill="{INK}"/>')
    s.append(f'<rect x="1.5" y="1.5" width="{w}" height="{h}" rx="{h / 2}" fill="{fill}" stroke="{INK}" stroke-width="3"/>')
    if ring:
        cy = 1.5 + h / 2
        s.append(f'<circle cx="{1.5 + pad + 6}" cy="{cy}" r="10" fill="{NAVY}" stroke="{INK}" stroke-width="2.5"/>')
        s.append(f'<circle cx="{1.5 + pad + 6}" cy="{cy}" r="5.5" fill="none" stroke="{GLOW}" stroke-width="2.5"/>')
    s.append(f'<text x="{1.5 + pad + left}" y="{1.5 + h / 2 + size * 0.36:.1f}" font-size="{size}" font-weight="800" fill="{color}">{label}</text>')
    s.append("</svg>")
    return "".join(s)


def banner(t, text):
    W, H = 1200, 96
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">']
    s.append(f'<rect x="12" y="12" width="{W - 16}" height="{H - 16}" rx="26" fill="{t["shadow"]}"/>')
    s.append(f'<rect x="3" y="3" width="{W - 16}" height="{H - 16}" rx="26" fill="{t["bg"]}" stroke="{t["outline"]}" stroke-width="4"/>')
    tw_ = tw(text, 21)
    x = (W - 16) / 2 - (tw_ + 40) / 2 + 3
    cy = 3 + (H - 16) / 2
    s.append(f'<circle cx="{x + 13}" cy="{cy}" r="13" fill="{NAVY}" stroke="{INK}" stroke-width="3"/>')
    s.append(f'<circle cx="{x + 13}" cy="{cy}" r="7.5" fill="none" stroke="{GLOW}" stroke-width="3.5"/>')
    s.append(f'<text x="{x + 40}" y="{cy + 7.5:.1f}" font-size="21" font-style="italic" font-weight="600" fill="{t["sub"]}">{text}</text>')
    s.append("</svg>")
    return "".join(s)


def heading(t, text):
    """Section title: a navy pill with the ring icon, then a dashed orbit line."""
    W, H, size, h = 1200, 72, 24, 50
    pw = round(tw(text, size) + 36 + 38)
    y = 8
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">']
    s.append(f'<rect x="8" y="{y + 5}" width="{pw}" height="{h}" rx="{h / 2}" fill="{INK}"/>')
    s.append(f'<rect x="3" y="{y}" width="{pw}" height="{h}" rx="{h / 2}" fill="{NAVY}" stroke="{INK}" stroke-width="3.5"/>')
    cy = y + h / 2
    s.append(f'<circle cx="32" cy="{cy}" r="11" fill="{NAVY}" stroke="{INK}" stroke-width="2.5"/>')
    s.append(f'<circle cx="32" cy="{cy}" r="6.5" fill="none" stroke="{GLOW}" stroke-width="3"/>')
    s.append(f'<text x="54" y="{cy + size * 0.36:.1f}" font-size="{size}" font-weight="800" fill="#f6ead6">{text}</text>')
    x1, x2 = pw + 22, W - 30
    s.append(f'<line x1="{x1}" y1="{cy}" x2="{x2}" y2="{cy}" stroke="{t["orbit"]}" stroke-width="3" stroke-dasharray="7 8" stroke-linecap="round" opacity="0.8"/>')
    s.append(f'<polygon points="{x2 + 14},{cy} {x2 - 2},{cy - 8} {x2 - 2},{cy + 8}" fill="{GLOW}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>')
    s.append("</svg>")
    return "".join(s)


# Small buttons and banners. Each is written as <name>-dark.svg and <name>-light.svg.
EXTRAS = {
    "btn-notebookrag": lambda t: button(t, "Try NotebookRAG", "skin"),
    "btn-portfolio": lambda t: button(t, "Portfolio", "navy"),
    "btn-email": lambda t: button(t, "princekumar05.work@gmail.com", "glow", arrow=False),
    "btn-linkedin": lambda t: button(t, "LinkedIn", "skin"),
    "label-bugs": lambda t: button(t, "Also reported bugs in", "muted", arrow=False, ring=False, size=14),
    "btn-bug-perceptionmetrics": lambda t: button(t, "PerceptionMetrics #696", "navy", ring=False, size=14),
    "btn-bug-ram": lambda t: button(t, "RoboticsApplicationManager #310", "navy", ring=False, size=14),
    "btn-bug-feast": lambda t: button(t, "Feast #7350", "navy", ring=False, size=14),
    "heading-featured": lambda t: heading(t, "Featured work"),
    "heading-oss": lambda t: heading(t, "Open source"),
    "heading-toolbox": lambda t: heading(t, "Toolbox"),
    "heading-contact": lambda t: heading(t, "Get in touch"),
    "banner-open-to": lambda t: banner(t, "Open to research internships and collaborations on AI evaluation and ML systems."),
}


def write_extras(out):
    for mode, t in THEMES.items():
        for name, fn in EXTRAS.items():
            open(f"{out}/{name}-{mode}.svg", "w").write(fn(t))


if __name__ == "__main__":
    OUT = sys.argv[1]
    AVATAR = sys.argv[2]
    merged = int(sys.argv[3])
    for mode, t in THEMES.items():
        open(f"{OUT}/header-{mode}.svg", "w").write(header(t, merged))
        for key, c in CARDS.items():
            open(f"{OUT}/card-{key}-{mode}.svg", "w").write(card(t, c))
        open(f"{OUT}/toolbox-{mode}.svg", "w").write(toolbox(t))
    write_extras(OUT)
    print("written")
