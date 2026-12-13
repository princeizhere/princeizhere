"""Rebuild the "Open source" part of the profile from my pull requests on GitHub.

Reads every PR I opened in other people's repositories, then writes:
  - assets/oss-stats-{dark,light}.svg       totals (merged, in review, projects)
  - assets/oss-<owner>-<repo>-{dark,light}.svg   one card per project
  - assets/header-{dark,light}.svg          only when the merged count changes
  - the block between OSS:START and OSS:END in README.md
  - assets/oss.json, the same data for the portfolio site

Run by .github/workflows/oss.yml. Needs GH_TOKEN (the workflow's GITHUB_TOKEN is enough).
Closed PRs that were not merged are left out.
"""
import base64
import glob
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request

import gen_assets as g

USER = "princeizhere"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
README = os.path.join(ROOT, "README.md")

# Repositories that should not count as open-source contributions.
EXCLUDE = {
    "firstcontributions/first-contributions",  # practice PR
    "ankitaa20tr/AI_Recruitment_Platform",  # team course project
}

# Display name and a short line about the work, per repository. A repository that
# is not listed here still shows up, with its name and the title of the latest PR.
PROJECTS = {
    "react/react-native": ("React Native", "VirtualizedList ref callbacks · FlatList viewability"),
    "react/react": ("React", "Scheduler reentrancy"),
    "feast-dev/feast": ("Feast", "Online stores: stale writes, reconnects, DynamoDB retries · Dask timestamps · Go server CVEs"),
    "redis/go-redis": ("Redis", "Hash field expiration commands · test suite"),
    "apache/airflow": ("Apache Airflow", "Task SDK: executor_config copying · partial() depends_on_past"),
    "JdeRobot/RoboticsAcademy": ("JdeRobot Robotics Academy", "Exercise cards · pause and resume"),
    "JdeRobot/PerceptionMetrics": ("PerceptionMetrics", "Detection evaluation: unmapped classes"),
    "jaegertracing/jaeger": ("Jaeger", "Lint: revive var-naming rule"),
    "qdrant/go-client": ("Qdrant", "Retry backoff errors · nil config handling · HTTP/2 keep-alive"),
    "qdrant/rust-client": ("Qdrant", ""),
}

# Issues left off the profile (closed without a fix, or not in a real project).
EXCLUDE_ISSUES = {
    "JdeRobot/RoboticsApplicationManager#310",
    "Rohit-kumar-kundu421/ProjectSnu#14",
}

START, END = "<!-- OSS:START -->", "<!-- OSS:END -->"


def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"})
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_prs():
    q = urllib.parse.quote(f"is:pr author:{USER} -user:{USER}")
    items, page = [], 1
    while True:
        data = api(f"https://api.github.com/search/issues?q={q}&per_page=100&page={page}")
        items += data["items"]
        if len(items) >= data["total_count"] or not data["items"]:
            break
        page += 1
    repos = {}
    for it in items:
        repo = it["repository_url"].split("/repos/")[1]
        if repo in EXCLUDE:
            continue
        merged = bool(it.get("pull_request", {}).get("merged_at"))
        if it["state"] == "closed" and not merged:
            continue
        repos.setdefault(repo, []).append(
            {"number": it["number"], "title": it["title"], "merged": merged, "created": it["created_at"], "repo": repo}
        )
    # repositories with the same display name (Qdrant's Go and Rust clients) share one card
    by_name = {}
    for repo in sorted(repos, key=lambda r: -sum(p["merged"] for p in repos[r])):
        name = PROJECTS.get(repo, (repo.split("/")[1],))[0]
        if name in by_name:
            repos[by_name[name]] += repos.pop(repo)
        else:
            by_name[name] = repo
    for prs in repos.values():
        prs.sort(key=lambda p: (not p["merged"], p["number"]))
    return repos


def fetch_issues():
    q = urllib.parse.quote(f"is:issue author:{USER} -user:{USER}")
    data = api(f"https://api.github.com/search/issues?q={q}&per_page=100")
    out = []
    for it in data["items"]:
        repo = it["repository_url"].split("/repos/")[1]
        if f"{repo}#{it['number']}" in EXCLUDE_ISSUES or repo in EXCLUDE:
            continue
        fixed = it["state"] == "closed" and it.get("state_reason") == "completed"
        if it["state"] == "closed" and not fixed:
            continue
        out.append({"repo": repo, "number": it["number"], "title": it["title"], "fixed": fixed, "url": it["html_url"]})
    out.sort(key=lambda i: (i["fixed"], -i["number"]))
    return out


def clean_title(title):
    """Drop the conventional-commit prefix ("fix(x): ") and start with a capital."""
    title = re.sub(r"^[a-z]+(\([^)]*\))?!?:\s*", "", title, flags=re.I)
    return title[:1].upper() + title[1:]


def fit(text, size, width, weight_factor=1.0):
    if g.tw(text, size) * weight_factor <= width:
        return text
    while text and g.tw(text + "…", size) * weight_factor > width:
        text = text[:-1]
    return text.rstrip(" ,.:;·-") + "…"


def list_title(t, title, count):
    """Title line above a list of row cards: ring, title and a count pill."""
    INK = g.INK
    W, H = 1200, 58
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{g.FONT}">']
    s.append(f'<circle cx="22" cy="29" r="13" fill="{g.NAVY}" stroke="{INK}" stroke-width="3"/>')
    s.append(f'<circle cx="22" cy="29" r="8" fill="none" stroke="{g.GLOW}" stroke-width="3.5"/>')
    s.append(f'<text x="48" y="37" font-size="23" font-weight="800" fill="{t["heading_text"] if "heading_text" in t else t["title"]}">{esc(title)}</text>')
    p, _ = g.pill(round(48 + g.tw(title, 23) * 1.06 + 14), 15, str(count), 14, g.GLOW, INK, t, h=28, pad=12, weight=800)
    s.append(p)
    s.append("</svg>")
    return "".join(s)


def row_card(t, owner, name, text, label, merged_style, avatar):
    """One PR or issue as a slim card, so each row can carry its own link."""
    INK = g.INK
    W, H = 1200, 62
    cy = 28
    right = W - 30
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{g.FONT}">']
    s.append(f'<defs><clipPath id="a"><circle cx="36" cy="{cy}" r="12"/></clipPath></defs>')
    s.append(f'<rect x="7" y="7" width="{W - 10}" height="{H - 10}" rx="16" fill="{t["shadow"]}"/>')
    s.append(f'<rect x="2" y="2" width="{W - 10}" height="{H - 10}" rx="16" fill="{t["card"]}" stroke="{t["outline"]}" stroke-width="3"/>')
    s.append(f'<circle cx="36" cy="{cy}" r="14.5" fill="{g.NAVY}" stroke="{INK}" stroke-width="2.5"/>')
    s.append(f'<image x="24" y="{cy - 12}" width="24" height="24" clip-path="url(#a)" xlink:href="data:image/png;base64,{avatar}"/>')
    s.append(f'<text x="64" y="{cy + 6}" font-size="17" font-weight="800" fill="{t["title"]}">{esc(fit(name, 17, 240, 1.08))}</text>')
    lw = g.tw(label, 14) + 26
    s.append(f'<text x="320" y="{cy + 6}" font-size="16.5" font-weight="500" fill="{t["body"]}">{esc(fit(text, 16.5, right - lw - 70 - 320))}</text>')
    s.append(f'<text x="{right - lw - 16}" y="{cy + 6}" text-anchor="end" font-size="17" font-weight="800" fill="{g.GLOW}">↗</text>')
    fill, color = (g.SKIN, INK) if merged_style else (t["chip"], t["chip_text"])
    p, _ = g.pill(round(right - lw), round(cy - 14), label, 14, fill, color, t, h=28, pad=13, weight=800)
    s.append(p)
    s.append("</svg>")
    return "".join(s)


def avatar_b64(owner):
    req = urllib.request.Request(f"https://github.com/{owner}.png?size=64", headers={"User-Agent": "profile-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return base64.b64encode(r.read()).decode()


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wrap(text, size, width):
    lines, cur = [], ""
    for word in text.split(" "):
        test = f"{cur} {word}".strip()
        if g.tw(test, size) <= width or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = word
    return lines + [cur] if cur else lines


# PR pills on a project card
PILL_SIZE, PILL_H, PILL_PAD, PILL_GAP, ROW_GAP = 14.5, 32, 14, 11, 12
PILLS_LEFT, PILLS_WIDTH = 28, 542  # the card's inner width, right margin included
MAX_PILL_ROWS = 3


def pill_width(label):
    return round(g.tw(label, PILL_SIZE) + PILL_PAD * 2)


def pill_rows(prs, width=PILLS_WIDTH):
    """Lay the PR pills out in rows that fit the card. Past MAX_PILL_ROWS rows the
    rest are counted in a "+N" pill at the end of the last row."""
    rows, row, used = [], [], 0
    for pr in prs:
        w = pill_width(f"#{pr['number']}")
        if row and used + w > width:
            rows.append(row)
            row, used = [], 0
        row.append(pr)
        used += w + PILL_GAP
    if row:
        rows.append(row)
    if len(rows) <= MAX_PILL_ROWS:
        return rows, 0
    rows = rows[:MAX_PILL_ROWS]
    last = rows[-1]
    hidden = len(prs) - sum(len(r) for r in rows)

    def last_width():
        labels = [f"#{pr['number']}" for pr in last] + [f"+{hidden}"]
        return sum(pill_width(label) + PILL_GAP for label in labels) - PILL_GAP

    while last_width() > width:
        last.pop()
        hidden += 1
    return rows, hidden


def card_height(n_rows):
    return 206 + (n_rows - 1) * (PILL_H + ROW_GAP)


def project_card(t, name, area, prs, avatar, n_rows=1, wide=False):
    """n_rows is the most pill rows any card has, so cards shown side by side match.
    A wide card spans the full row (used for the top project when the count is odd)."""
    W, H = (1200, 206) if wide else (600, card_height(n_rows))
    width = W - 58
    INK = g.INK
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{g.FONT}">']
    s.append('<defs><clipPath id="logo"><circle cx="44" cy="46" r="17"/></clipPath></defs>')
    s.append(f'<rect x="10" y="10" width="{W - 14}" height="{H - 14}" rx="22" fill="{t["shadow"]}"/>')
    s.append(f'<rect x="2" y="2" width="{W - 14}" height="{H - 14}" rx="22" fill="{t["card"]}" stroke="{t["outline"]}" stroke-width="4"/>')
    # project logo inside the same glowing ring the featured cards use
    s.append(f'<circle cx="47" cy="49" r="22" fill="{INK}"/>')
    s.append(f'<circle cx="44" cy="46" r="22" fill="{g.NAVY}" stroke="{INK}" stroke-width="3"/>')
    s.append(f'<circle cx="44" cy="46" r="19.5" fill="none" stroke="{g.GLOW}" stroke-width="3"/>')
    s.append(f'<image x="27" y="29" width="34" height="34" clip-path="url(#logo)" xlink:href="data:image/png;base64,{avatar}"/>')
    title_size = 23 if g.tw(name, 23) < 330 else 19
    s.append(f'<text x="78" y="55" font-size="{title_size}" font-weight="800" fill="{t["title"]}">{esc(name)}</text>')

    merged = sum(p["merged"] for p in prs)
    tag = f"{merged} merged" if merged else "in review"
    tag_w = g.tw(tag, 13) + 28
    p, _ = g.pill(round(W - 30 - tag_w), 28, tag, 13, g.GLOW if merged else t["chip"], INK if merged else t["chip_text"], t, h=28, pad=14, weight=800)
    s.append(p)

    for i, line in enumerate(wrap(area, 17, width - 2)[:2]):
        s.append(f'<text x="28" y="{104 + i * 25}" font-size="17" font-weight="500" fill="{t["body"]}">{esc(line)}</text>')

    # one pill per PR: filled for merged, card coloured for in review. The rows sit
    # at the bottom of the card, so a card with fewer rows keeps the same layout.
    rows, hidden = pill_rows(prs, width)
    y = H - 66 - (len(rows) - 1) * (PILL_H + ROW_GAP)
    for i, row in enumerate(rows):
        x = PILLS_LEFT
        for pr in row:
            label = f"#{pr['number']}"
            if pr["merged"]:
                p, pw = g.pill(x, y, label, PILL_SIZE, g.SKIN, INK, t, h=PILL_H, pad=PILL_PAD, weight=800)
            else:
                p, pw = g.pill(x, y, label, PILL_SIZE, t["chip"], t["chip_text"], t, h=PILL_H, pad=PILL_PAD)
            s.append(p)
            x += pw + PILL_GAP
        if hidden and i == len(rows) - 1:
            p, _ = g.pill(x, y, f"+{hidden}", PILL_SIZE, t["chip"], t["chip_text"], t, h=PILL_H, pad=PILL_PAD)
            s.append(p)
        y += PILL_H + ROW_GAP
    s.append("</svg>")
    return "".join(s)


def stats_card(t, merged, review, projects):
    W, H = 1200, 110
    INK = g.INK
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{g.FONT}">']
    s.append(f'<rect x="11" y="11" width="{W - 15}" height="{H - 15}" rx="24" fill="{t["shadow"]}"/>')
    s.append(f'<rect x="3" y="3" width="{W - 15}" height="{H - 15}" rx="24" fill="{t["bg"]}" stroke="{t["outline"]}" stroke-width="4"/>')
    x = 36
    for num, label, fill, color in [
        (merged, "merged PRs", g.SKIN, INK),
        (review, "in review", t["chip"], t["chip_text"]),
        (projects, "projects", g.GLOW, INK),
    ]:
        p, w = g.pill(x, 28, f"{num}  {label}", 20, fill, color, t, h=46, pad=22, weight=800)
        # pop in one after another (SMIL; without it the pills simply show)
        i = len([c for c in s if c.startswith("<g data-pop")])
        a, b = i * 0.18, i * 0.18 + 0.45
        T = 1.0
        s.append(f'<g data-pop="{i}">{p}'
                 f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{a / T:.2f};{b / T:.2f}" dur="{T}s" fill="freeze"/>'
                 f'<animateTransform attributeName="transform" type="translate" values="0 14;0 14;0 0" keyTimes="0;{a / T:.2f};{b / T:.2f}" dur="{T}s" fill="freeze"/></g>')
        x += w + 20
    # key for the PR pills on the project cards
    review_w = g.tw("in review", 14.5) + 28
    merged_w = g.tw("merged", 14.5) + 28
    x = W - 44 - review_w
    p, _ = g.pill(round(x), 35, "in review", 14.5, t["chip"], t["chip_text"], t, h=32, pad=14)
    s.append(p)
    x -= merged_w + 11
    p, _ = g.pill(round(x), 35, "merged", 14.5, g.SKIN, INK, t, h=32, pad=14, weight=800)
    s.append(p)
    s.append("</svg>")
    return "".join(s)


def picture(base, alt, width):
    """GitHub's image cache ignores the query string, so each card file carries a hash
    of its content in the name: a changed card gets a new URL and is never served stale."""
    def hashed(mode):
        src = os.path.join(ASSETS, f"{base}-{mode}.svg")
        with open(src, "rb") as f:
            h = hashlib.sha1(f.read()).hexdigest()[:8]
        name = f"{base}-{mode}-{h}.svg"
        os.replace(src, os.path.join(ASSETS, name))
        return name
    dark, light = hashed("dark"), hashed("light")
    return (
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{dark}">'
        f'<img src="assets/{light}" alt="{alt}" width="{width}"></picture>'
    )


def list_block(kind, title_alt, rows):
    """README lines for a list: the title, then one linked row card per PR or issue."""
    if not rows:
        return []
    out = ["", '<p align="center">', f'  {picture(f"oss-{kind}-title", title_alt, "98.6%")}']
    for k, (owner, name, text, label, _style, url) in enumerate(rows):
        out.append(f'  <a href="{url}">{picture(f"oss-{kind}-{k}", f"{name} {label}: {esc(text)}", "98.6%")}</a>')
    out.append("</p>")
    return out


def main():
    repos = fetch_prs()
    order = sorted(repos, key=lambda r: (-sum(p["merged"] for p in repos[r]), -len(repos[r]), r.lower()))
    merged = sum(p["merged"] for prs in repos.values() for p in prs)
    review = sum(not p["merged"] for prs in repos.values() for p in prs)

    for old in glob.glob(os.path.join(ASSETS, "oss-*.svg")):
        os.remove(old)
    # cards only for projects with a merged PR (the stats card still counts PRs in review);
    # with an odd number of cards the top one spans the full row, so no card sits alone
    shown = [r for r in order if any(p["merged"] for p in repos[r])]
    wide = shown[0] if len(shown) % 2 else None
    n_rows = max([len(pill_rows(repos[r])[0]) for r in order if r != wide] or [1])
    issues = fetch_issues()
    open_prs = sorted((p for prs in repos.values() for p in prs if not p["merged"]), key=lambda p: p["created"], reverse=True)
    owners = {r.split("/")[0] for r in order} | {i["repo"].split("/")[0] for i in issues}
    avatars = {owner: avatar_b64(owner) for owner in owners}
    def name_of(repo):
        # shorter names where the full one does not fit the list's name column
        return {"JdeRobot/RoboticsAcademy": "JdeRobot"}.get(repo) or PROJECTS.get(repo, (repo.split("/")[1],))[0]
    pr_rows = [(p["repo"].split("/")[0], name_of(p["repo"]), clean_title(p["title"]), f"#{p['number']}", False,
                f"https://github.com/{p['repo']}/pull/{p['number']}") for p in open_prs]
    issue_rows = [(i["repo"].split("/")[0], name_of(i["repo"]), i["title"], "fixed" if i["fixed"] else "open", i["fixed"],
                   i["url"]) for i in issues]
    for mode, t in g.THEMES.items():
        with open(os.path.join(ASSETS, f"oss-stats-{mode}.svg"), "w") as f:
            f.write(stats_card(t, merged, review, len(order)))
        for kind, title, rows in (("review", "In review", pr_rows), ("issues", "Issues reported", issue_rows)):
            if not rows:
                continue
            with open(os.path.join(ASSETS, f"oss-{kind}-title-{mode}.svg"), "w") as f:
                f.write(list_title(t, title, len(rows)))
            for k, (owner, name, text, label, style, _url) in enumerate(rows):
                with open(os.path.join(ASSETS, f"oss-{kind}-{k}-{mode}.svg"), "w") as f:
                    f.write(row_card(t, owner, name, text, label, style, avatars[owner]))
        for repo in shown:
            name, area = PROJECTS.get(repo, (repo.split("/")[1], repos[repo][-1]["title"]))
            slug = repo.replace("/", "-").lower()
            with open(os.path.join(ASSETS, f"oss-{slug}-{mode}.svg"), "w") as f:
                f.write(project_card(t, name, area, repos[repo], avatars[repo.split("/")[0]], n_rows, wide=repo == wide))

    # header pill "N merged OSS PRs": only rebuild when the number changed
    header_dark = os.path.join(ASSETS, "header-dark.svg")
    current = open(header_dark).read()
    m = re.search(r">(\d+) merged OSS PRs<", current)
    if not m or int(m.group(1)) != merged:
        g.AVATAR_B64 = re.search(r"base64,([A-Za-z0-9+/=]+)", current).group(1)
        for mode, t in g.THEMES.items():
            with open(os.path.join(ASSETS, f"header-{mode}.svg"), "w") as f:
                f.write(g.header(t, merged))

    links = []
    for repo in shown:
        slug = repo.replace("/", "-").lower()
        name = PROJECTS.get(repo, (repo.split("/")[1],))[0]
        url = f"https://github.com/{repo}/pulls?q=is%3Apr+author%3A{USER}"
        links.append(f'  <a href="{url}">{picture("oss-" + slug, name, "98.6%" if repo == wide else "49%")}</a>')
    block = "\n".join(
        [
            START,
            '<p align="center">',
            f'  {picture("oss-stats", f"{merged} merged PRs, {review} in review, {len(order)} projects", "100%")}',
            "</p>",
            "",
            '<p align="center">',
            *links,
            "</p>",
            *list_block("review", f"In review ({len(pr_rows)})", pr_rows),
            *list_block("issues", f"Issues reported ({len(issue_rows)})", issue_rows),
            END,
        ]
    )
    text = open(README).read()
    text = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    # GitHub caches README images by URL, so give the header a new ?v= whenever it changes
    for mode in g.THEMES:
        with open(os.path.join(ASSETS, f"header-{mode}.svg"), "rb") as f:
            ver = hashlib.sha1(f.read()).hexdigest()[:8]
        text = re.sub(rf"assets/header-{mode}\.svg\?v=[0-9a-z]+", f"assets/header-{mode}.svg?v={ver}", text)
    with open(README, "w") as f:
        f.write(text)
    # same data as JSON, read by the portfolio site (princeizhere.github.io)
    data = {
        "merged": merged,
        "in_review": review,
        "projects": [
            {
                "repo": repo,
                "name": PROJECTS.get(repo, (repo.split("/")[1],))[0],
                "area": PROJECTS.get(repo, (None, repos[repo][-1]["title"]))[1],
                "prs": [
                    {"number": p["number"], "title": p["title"], "merged": p["merged"],
                     "url": f"https://github.com/{p['repo']}/pull/{p['number']}"}
                    for p in repos[repo]
                ],
            }
            for repo in order
        ],
        "issues": [
            {"repo": i["repo"], "name": name_of(i["repo"]), "number": i["number"], "title": i["title"],
             "fixed": i["fixed"], "url": i["url"]}
            for i in issues
        ],
    }
    with open(os.path.join(ASSETS, "oss.json"), "w") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    print(f"{merged} merged, {review} in review, {len(order)} projects")


if __name__ == "__main__":
    main()
