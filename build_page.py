"""Build the PSciComm film list (site/films/index.html) from uploads_log.csv and videos.json.

The front page (site/index.html) is written by hand. Only its "More films" strip, between the
"more-films" comments, is refreshed here, so a new upload shows up there too.

Usage:
    python build_page.py

upload.py runs this automatically after a successful upload, so you rarely need it by hand.

Titles and descriptions live in videos.json, keyed by video ID (the file name without .mp4):
    {
      "isch-flat": {
        "title": "When blood flow to the brain falls",
        "description": "How arterioles dilate to protect the brain as perfusion pressure drops."
      }
    }
Only "title" is needed. Optional fields, shown on the card when present:
    "subtitle"     short line under the title
    "description"  a sentence or two, always visible
    "paragraphs"   list of longer paragraphs, in a collapsible "In this video" section
    "points"       list of bullets, in the same collapsible section
    "audience"     one line under the bullets (who it's for)
    "credits"      list of small-print lines: sources, music licences, disclaimers
Every uploaded video is added to videos.json automatically, so you only fill in the text.
"""
import csv
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG_FILE = HERE / "uploads_log.csv"
META_FILE = HERE / "videos.json"
FINISHED_FILE = HERE / "finished.json"          # the finished studio films, shown first
SITE_DIR = HERE / "site"
PAGE_FILE = SITE_DIR / "films" / "index.html"   # the full list: pscicomm.deoyin.com/films/
FRONT_FILE = SITE_DIR / "index.html"             # the front page: only its "More films" strip is touched
STRIP = re.compile(r"(<!-- more-films:start[^>]*-->).*?(<!-- more-films:end -->)", re.S)

SITE_NAME = "PSciComm Studio"
DOMAIN = "pscicomm.deoyin.com"
TAGLINE = "Short visual explainers that make medicine, pharmacy and the life sciences clear, from the cell to the bedside."


def latest_uploads() -> list[dict]:
    """One row per video (the newest upload wins), newest first.

    Each row gets an "episode" number: 1 for the first video ever uploaded, and so on.
    Re-uploading a fixed version keeps the video's original number.
    """
    if not LOG_FILE.exists():
        return []
    with LOG_FILE.open(newline="") as f:
        rows = list(csv.DictReader(f))
    latest, episode = {}, {}
    for row in rows:  # the log is in time order, so later rows overwrite earlier ones
        episode.setdefault(row["public_id"], len(episode) + 1)
        latest[row["public_id"]] = {**row, "episode": episode[row["public_id"]]}
    return sorted(latest.values(), key=lambda r: r["uploaded_at"], reverse=True)


def default_title(public_id: str) -> str:
    return public_id.replace("-", " ").replace("_", " ").title()


def load_meta(rows: list[dict]) -> dict[str, dict]:
    """Read videos.json, adding a stub for any uploaded video that isn't in it yet."""
    meta = json.loads(META_FILE.read_text(encoding="utf-8")) if META_FILE.exists() else {}
    added = [r["public_id"] for r in rows if r["public_id"] not in meta]
    for pid in added:
        meta[pid] = {"title": default_title(pid), "subtitle": "", "description": ""}
    if added or not META_FILE.exists():
        META_FILE.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        for pid in added:
            print(f"Added {pid} to {META_FILE.name}: give it a title, subtitle and description there")
    # every card shows a gold subtitle line; flag any video that would be missing it
    for r in rows:
        if not meta.get(r["public_id"], {}).get("subtitle", "").strip():
            print(f"Note: {r['public_id']} has no subtitle in {META_FILE.name}, so its card won't match the others")
    return meta


def cloudinary_variant(url: str, transformation: str, ext: str | None = None) -> str:
    """Insert a Cloudinary transformation into a delivery URL (e.g. q_auto for smaller files)."""
    out = url.replace("/video/upload/", f"/video/upload/{transformation}/", 1)
    if ext:
        out = out.rsplit(".", 1)[0] + "." + ext
    return out


def poster_url(url: str) -> str:
    return cloudinary_variant(url, "so_10p,w_720", "jpg")  # a frame 10% of the way in


def duration(seconds: str) -> str:
    try:
        s = round(float(seconds))
    except (TypeError, ValueError):
        return ""
    return f"{s // 60}:{s % 60:02d}"


def tile(vid, title, poster, film, length, tall, note="") -> str:
    """The clickable picture on a card. A tall film sits whole on a blurred copy of itself."""
    e = html.escape
    back = f'<img class="blur" src="{e(poster)}" alt="" loading="lazy">' if tall else ""
    return (f'<button class="shot" type="button" data-film="{e(film)}" data-poster="{e(poster)}" data-note="{e(note)}" '
            f'aria-label="Play {e(title)}, {length}">{back}<img class="still{"" if tall else " fill"}" src="{e(poster)}" alt="" loading="lazy">'
            f'<span class="pill"><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 1.2v9.6L10.8 6z" fill="currentColor"/></svg>{length}</span></button>')


def card(row: dict, info: dict) -> str:
    e = html.escape
    url, vid = row["url"], row["public_id"]
    title = info.get("title") or default_title(vid)
    tall = int(row.get("height") or 16) > int(row.get("width") or 9)
    paragraphs = [p for p in info.get("paragraphs", []) if p.strip()]
    points = [p for p in info.get("points", []) if p.strip()]
    audience, credits = info.get("audience", "").strip(), [c for c in info.get("credits", []) if c.strip()]
    out = tile(vid, title, poster_url(url), cloudinary_variant(url, "q_auto"), duration(row["seconds"]), tall)
    out += f"<h3>{e(title)}</h3>"
    if info.get("subtitle", "").strip():
        out += f'<p class="under">{e(info["subtitle"].strip())}</p>'
    if info.get("description", "").strip():
        out += f'<p class="what">{e(info["description"].strip())}</p>'
    if paragraphs or points or audience:
        inner = "".join(f"<p>{e(p)}</p>" for p in paragraphs)
        inner += ("<ul>" + "".join(f"<li>{e(p)}</li>" for p in points) + "</ul>") if points else ""
        inner += f"<p>{e(audience)}</p>" if audience else ""
        out += f"<details><summary>In this film</summary>{inner}</details>"
    if credits:
        out += "<details><summary>Sources and credits</summary>" + "".join(f"<p>{e(c)}</p>" for c in credits) + "</details>"
    return f'    <article class="card" id="{e(vid)}">{out}</article>'


def versions(f: dict) -> str:
    """The same topic in other looks or shapes, listed on one card. Empty when there is only one film."""
    if not f.get("versions"):
        return ""
    e = html.escape
    items = [{"id": f["id"], "look": f["look"], "url": f["url"], "time": f["time"], "tall": f["tall"], "poster": f["poster"]}, *f["versions"]]
    links = "".join(f'<button type="button" data-film="{e(v["url"])}" data-poster="{e(v.get("poster", ""))}" data-note="{e(f["note"])}" data-key="{e(v["id"])}" '
                    f'aria-label="Play {e(f["title"])}, {e(v["look"])}, {"vertical" if v["tall"] else "landscape"}, {v["time"]}">'
                    f'{e(v["look"])}, {"vertical" if v["tall"] else "landscape"}</button>' for v in items)
    return f'<div class="vers"><b>{len(items)} versions</b>{links}</div>'


def finished_cards() -> str:
    """The finished studio films, from finished.json."""
    e = html.escape
    return "\n".join(f'    <article class="card" id="{e(f["id"])}">'
                     + tile(f["id"], f["title"], f["poster"], f["url"], f["time"], f["tall"], f["note"])
                     + f'<h3>{e(f["title"])}</h3><p class="what">{e(f["description"])}</p>' + versions(f)
                     + ('<details><summary>Sources and credits</summary>' + "".join(f"<p>{e(c)}</p>" for c in f["credits"]) + "</details>" if f.get("credits") else "")
                     + "</article>"
                     for f in json.loads(FINISHED_FILE.read_text(encoding="utf-8")))


def strip_item(row: dict, info: dict) -> str:
    e = html.escape
    title = info.get("title") or default_title(row["public_id"])
    w, h = row.get("width") or "9", row.get("height") or "16"
    return (f'    <li><a href="films/#{e(row["public_id"])}"><img src="{e(poster_url(row["url"]))}" alt="" loading="lazy" '
            f'style="aspect-ratio:{e(w)}/{e(h)}"><b>{e(title)}</b><span>{duration(row["seconds"])}</span></a></li>')


def update_front(rows: list[dict], meta: dict[str, dict]) -> None:
    """Refresh the front page's "More films" strip and leave everything else on that page alone."""
    if not FRONT_FILE.exists():
        return
    page = FRONT_FILE.read_text(encoding="utf-8")
    items = "\n".join(strip_item(r, meta.get(r["public_id"], {})) for r in rows)
    new, found = STRIP.subn(lambda m: f"{m.group(1)}\n{items}\n    {m.group(2)}", page)
    if not found:
        print(f"Note: {FRONT_FILE.name} has no more-films comments, so its strip was not updated")
    elif new != page:
        FRONT_FILE.write_text(new, encoding="utf-8")


def build() -> Path:
    rows = latest_uploads()
    meta = load_meta(rows)
    cards = "\n".join(card(r, meta.get(r["public_id"], {})) for r in rows)
    if not cards:
        cards = '    <p class="empty">New videos coming soon.</p>'
    og_image = poster_url(rows[0]["url"]) if rows else f"https://{DOMAIN}/favicon.svg"
    e = html.escape

    PAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    (SITE_DIR / "CNAME").write_text(DOMAIN + "\n")  # tells GitHub Pages which domain to serve
    (SITE_DIR / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    PAGE_FILE.write_text(PAGE.format(
        name=SITE_NAME, domain=DOMAIN, tagline=e(TAGLINE), finished=finished_cards(),
        og_image=e(og_image), cards=cards,
    ), encoding="utf-8")
    update_front(rows, meta)
    return PAGE_FILE


FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="12" fill="#090c10"/>
  <text x="32" y="42" font-family="'Space Mono', monospace" font-size="28" font-weight="700" fill="#c9a84c" text-anchor="middle">PS</text>
</svg>
"""

# Same look as the front page: both use site/style.css and site/page.js.
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>All films | {name}</title>
<meta name="description" content="{tagline}">
<link rel="canonical" href="https://{domain}/films/">
<meta property="og:type" content="website">
<meta property="og:title" content="All films | {name}">
<meta property="og:description" content="{tagline}">
<meta property="og:url" content="https://{domain}/films/">
<meta property="og:image" content="{og_image}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#090c10">
<link rel="icon" type="image/svg+xml" href="../favicon.svg">
<link rel="preconnect" href="https://res.cloudinary.com"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Urbanist:wght@600;700;800&family=Inter:wght@400..700&family=Space+Mono:wght@700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../style.css">
</head>
<body class="list">
<a class="skip" href="#h-all">Skip to the films</a>
<div class="wrap bar"><a class="brand" href="../"><svg viewBox="0 0 34 34" aria-hidden="true"><path d="M5 4v25h25" fill="none" stroke="rgb(255 255 255/.62)" stroke-width="2.2" stroke-linecap="square"/><path d="M8 25.5C16 25.5 14.5 9 29 9" fill="none" stroke="#c9a84c" stroke-width="2.8" stroke-linecap="round"/><circle cx="16.2" cy="17.4" r="2.6" fill="#ffffff"/></svg><span>PSciComm Studio</span></a><nav aria-label="Site"><a class="keep" href="./" aria-current="page">Films</a><a href="../#trace">Sources</a><a href="../#process">Process</a><a href="../#about">About</a><a class="keep" href="../#contact">Contact</a></nav></div>
<main class="wrap">
<div class="lhead"><h1 id="h-all">All films</h1><p class="lede">{tagline}</p></div>
<section aria-labelledby="h-fin"><h2 id="h-fin">Finished films</h2>
  <p class="sub">Claims and script reviewed by domain-specific experts.</p>
  <div class="cards two">
{finished}
  </div>
</section>
<section class="s" aria-labelledby="h-sh"><h2 id="h-sh">Short explainers</h2>
  <div class="cards">
{cards}
  </div>
</section>
</main>
<footer><div class="wrap"><div class="row"><span>PSciComm Studio. Part of the <a href="https://deoyin.com">Deoyin &amp; Company</a> portfolio.</span><span>Educational films, not medical advice. <a href="../privacy/">Privacy</a></span></div></div></footer>
<dialog id="dlg" aria-labelledby="dt"><div class="box"><video id="dv" controls controlslist="nodownload" playsinline></video><div class="cap"><div><b id="dt"></b><span id="dn"></span><div class="vers" id="dw" hidden></div></div><div class="two"><button class="btn line small" type="button" id="dl">Copy link</button><button class="btn line small" type="button" id="dx">Close</button></div></div></div></dialog>
<script src="../page.js"></script>
</body>
</html>
"""


if __name__ == "__main__":
    print(f"Wrote {build()}")
