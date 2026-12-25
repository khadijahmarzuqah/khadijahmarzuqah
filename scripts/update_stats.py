"""Builds the GitHub activity cards as SVG files. Standard library only."""
import json, os, pathlib, textwrap, urllib.request
from html import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "khadijahmarzuqah")

def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-stats-script"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def fetch():
    profile = api(f"https://api.github.com/users/{USER}")
    repos, page = [], 1
    while True:
        batch = api(f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    langs = {}
    for repo in repos:
        if repo["fork"] or repo["name"] == USER:
            continue
        for name, size in api(repo["languages_url"]).items():
            langs[name] = langs.get(name, 0) + size
    return {"repos": profile["public_repos"], "followers": profile["followers"],
            "stars": sum(r["stargazers_count"] for r in repos if not r["fork"]), "langs": langs}

def text(x, y, body, cls="d4", size=13, fill="#161216"):
    return f'<text class="{cls}" x="{x}" y="{y}" font-size="{size}" fill="{fill}">{escape(body)}</text>'

def card(x, y, w, title, inner):
    return (f'<g transform="translate({x} {y})"><rect x="1" y="1" width="{w-2}" height="138" rx="16" fill="#FDF0F3" '
            f'stroke="#8E5C72" stroke-width="2" stroke-dasharray="6 5"/>{text(18, 30, title, "d7", 16)}{inner}</g>')

def stats_card(data, w):
    if not data:
        return "".join(text(18, 62 + i * 20, line, fill="#5C5258") for i, line in
                       enumerate(textwrap.wrap("Real numbers appear after the first workflow run.", int((w - 36) / 6.5))))
    rows = [("Public repositories", data["repos"]), ("Stars earned", data["stars"]), ("Followers", data["followers"])]
    return "".join(text(18, 64 + i * 26, label, size=14) +
                   f'<text class="d7" x="{w-18}" y="{64+i*26}" font-size="16" text-anchor="end" fill="#7A4560">{value}</text>'
                   for i, (label, value) in enumerate(rows))

def lang_card(data, w):
    langs = sorted((data or {}).get("langs", {}).items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs)
    if not total:
        note = "No language data yet." if data else "Calculated from your public repositories."
        return f'<rect x="18" y="52" width="{w-36}" height="14" rx="7" fill="#F6C9D4"/>' + text(18, 96, note, fill="#5C5258")
    colors = ["#161216", "#8E5C72", "#E79AB0", "#F6C9D4", "#5C5258"]
    out, x, bar = "", 18.0, w - 36
    for i, (name, size) in enumerate(langs[:5]):
        share = size / total
        out += f'<rect x="{x:.1f}" y="46" width="{share*bar:.1f}" height="14" fill="{colors[i]}"/>'
        x += share * bar
        col, row = i % 2, i // 2
        lx, ly = 18 + col * (bar / 2), 82 + row * 20
        out += f'<circle cx="{lx+5}" cy="{ly-4}" r="5" fill="{colors[i]}" stroke="#161216"/>'
        out += text(round(lx + 16), ly, f"{name} {share:.0%}", size=12)
    return out

def build(data):
    fonts = (ROOT / "assets" / "fonts.css").read_text()
    for name, w in (("stats-wide", 840), ("stats-narrow", 360)):
        narrow = w < 600
        cw = w - 24 if narrow else (w - 36) // 2
        h = 350 if narrow else 204
        label = "GitHub activity."
        if data:
            top = ", ".join(sorted(data["langs"], key=data["langs"].get, reverse=True)[:5]) or "none yet"
            label += f' {data["repos"]} public repositories, {data["stars"]} stars, {data["followers"]} followers. Languages: {top}.'
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">'
               f'<style>{fonts}</style><rect width="{w}" height="{h}" rx="16" fill="#FFFFFF"/>'
               f'{text(12, 30, "GitHub activity", "br", 20)}<rect x="12" y="38" width="{w-24}" height="2" fill="#161216"/>'
               + card(12, 52, cw, "Profile stats", stats_card(data, cw))
               + card(12 if narrow else 24 + cw, 200 if narrow else 52, cw, "Most-used languages", lang_card(data, cw))
               + "</svg>")
        (ROOT / "assets" / f"{name}.svg").write_text(svg, encoding="utf-8")

if __name__ == "__main__":
    build(fetch())
