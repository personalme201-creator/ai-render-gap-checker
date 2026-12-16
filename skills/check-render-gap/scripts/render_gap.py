#!/usr/bin/env python3
"""
ai-render-gap-checker
---------------------
Compares what AI crawlers receive from a URL (raw HTML, no JavaScript)
with what a real browser renders (headless Chromium, JavaScript on).

Both versions go through the SAME text extractor, so any difference comes
from rendering, not from two different parsers.

Usage:
  python render_gap.py https://example.com/page
  python render_gap.py --file urls.txt --csv report.csv
  python render_gap.py https://example.com --bots GPTBot,ClaudeBot --json

Author: Thanveerul Hak (thanveerulhak.com). MIT licence.
"""

import argparse
import csv
import hashlib
import json
import re
import sys
import time
import urllib.robotparser
from dataclasses import dataclass, field, asdict
from typing import Optional
from urllib.parse import urljoin, urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("Missing packages. Run: pip install -r requirements.txt")

# ---------------------------------------------------------------------------
# Crawler profiles. Tokens are what matters for robots.txt and firewalls;
# version numbers in the full strings change over time, so edit freely.
# ---------------------------------------------------------------------------
BOTS = {
    "GPTBot": ("OpenAI", "training",
               "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; +https://openai.com/gptbot"),
    "OAI-SearchBot": ("OpenAI", "search index",
                      "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot"),
    "ChatGPT-User": ("OpenAI", "live fetch",
                     "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot"),
    "ClaudeBot": ("Anthropic", "training",
                  "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)"),
    "Claude-User": ("Anthropic", "live fetch",
                    "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +Claude-User@anthropic.com)"),
    "PerplexityBot": ("Perplexity", "search index",
                      "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)"),
    "CCBot": ("Common Crawl", "training archive",
              "CCBot/2.0 (https://commoncrawl.org/faq/)"),
}
DEFAULT_BOTS = list(BOTS.keys())
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

MIN_BLOCK_CHARS = 25          # short blocks (Home, Login, Accept) are ignored in the score
RAW_TIMEOUT = 20              # seconds
RENDER_TIMEOUT_MS = 30000     # browser navigation cap
SETTLE_MS = 2500              # extra wait after load for late JavaScript

BLOCK_TAGS = ["p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "td", "th", "dd", "dt",
              "blockquote", "figcaption", "pre", "summary", "label", "caption"]
DROP_TAGS = ["script", "style", "noscript", "template", "svg", "iframe", "canvas", "head"]
CHALLENGE_HINTS = ["just a moment", "cf-chl", "attention required", "verify you are human",
                   "captcha", "access denied", "enable javascript and cookies"]


# ---------------------------------------------------------------------------
# Shared extractor: used identically on raw and rendered HTML
# ---------------------------------------------------------------------------
def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


@dataclass
class Extract:
    blocks: list = field(default_factory=list)      # scored text blocks (>= MIN_BLOCK_CHARS)
    headings: list = field(default_factory=list)    # (level, text)
    title: str = ""
    h1: list = field(default_factory=list)
    canonical: list = field(default_factory=list)
    robots: list = field(default_factory=list)
    jsonld_count: int = 0
    links: set = field(default_factory=set)         # internal <a href> targets
    all_text: str = ""                              # full normalised body text


def extract(html: str, base_url: str) -> Extract:
    soup = BeautifulSoup(html or "", "lxml")
    ex = Extract()

    # Head signals (read before dropping <head>)
    if soup.title and soup.title.string:
        ex.title = norm(soup.title.string)
    for tag in soup.find_all("link", rel=True):
        if "canonical" in [r.lower() for r in tag.get("rel", [])] and tag.get("href"):
            ex.canonical.append(urljoin(base_url, tag["href"].strip()))
    for tag in soup.find_all("meta"):
        name = (tag.get("name") or "").lower()
        if name in ("robots", "googlebot") and tag.get("content"):
            ex.robots.append(f"{name}: {norm(tag['content']).lower()}")
    ex.jsonld_count = len(soup.find_all("script", type=lambda t: t and "ld+json" in t.lower()))

    host = urlparse(base_url).netloc
    for a in soup.find_all("a", href=True):
        href = urljoin(base_url, a["href"].strip()).split("#")[0]
        if urlparse(href).netloc == host:
            ex.links.add(href)

    for t in soup.find_all(DROP_TAGS):
        t.decompose()
    body = soup.body or soup

    for lvl in range(1, 7):
        for h in body.find_all(f"h{lvl}"):
            txt = norm(h.get_text(" "))
            if txt:
                ex.headings.append((lvl, txt))
                if lvl == 1:
                    ex.h1.append(txt)

    seen = set()
    for el in body.find_all(BLOCK_TAGS):
        # skip blocks nested in another block tag to avoid double counting
        if el.find_parent(BLOCK_TAGS):
            continue
        txt = norm(el.get_text(" "))
        if len(txt) >= MIN_BLOCK_CHARS and txt not in seen:
            seen.add(txt)
            ex.blocks.append(txt)
    # text sitting directly in divs/sections without block tags
    for el in body.find_all(["div", "section", "article", "main", "span"]):
        if el.find_parent(BLOCK_TAGS):
            continue
        direct = norm(" ".join(s for s in el.find_all(string=True, recursive=False)))
        if len(direct) >= MIN_BLOCK_CHARS and direct not in seen:
            seen.add(direct)
            ex.blocks.append(direct)

    ex.all_text = norm(body.get_text(" "))
    return ex


# ---------------------------------------------------------------------------
# Fetchers
# ---------------------------------------------------------------------------
@dataclass
class RawFetch:
    bot: str
    status: Optional[int] = None
    ms: Optional[int] = None
    bytes: int = 0
    html: str = ""
    final_url: str = ""
    error: str = ""
    challenge: bool = False


def fetch_raw(url: str, bot: str) -> RawFetch:
    r = RawFetch(bot=bot)
    try:
        t0 = time.time()
        resp = requests.get(url, headers={"User-Agent": BOTS[bot][2], "Accept": "text/html,*/*"},
                            timeout=RAW_TIMEOUT, allow_redirects=True)
        r.ms = int((time.time() - t0) * 1000)
        r.status = resp.status_code
        r.final_url = resp.url
        r.html = resp.text
        r.bytes = len(resp.content)
        low = r.html[:5000].lower()
        r.challenge = resp.status_code in (403, 429, 503) and any(h in low for h in CHALLENGE_HINTS)
    except requests.RequestException as e:
        r.error = type(e).__name__ + ": " + str(e)[:160]
    return r


class Renderer:
    """One headless browser reused across URLs."""

    def __init__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        try:
            self.browser = self._pw.chromium.launch(headless=True)
        except Exception:
            # fall back to an installed Google Chrome
            self.browser = self._pw.chromium.launch(headless=True, channel="chrome")

    def render(self, url: str):
        ctx = self.browser.new_context(user_agent=BROWSER_UA, viewport={"width": 1366, "height": 900})
        page = ctx.new_page()
        t0 = time.time()
        status, err = None, ""
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=RENDER_TIMEOUT_MS)
            status = resp.status if resp else None
            try:
                page.wait_for_load_state("networkidle", timeout=10000)
            except Exception:
                pass  # busy pages never go idle; carry on
            page.wait_for_timeout(SETTLE_MS)
            html = page.content()
        except Exception as e:
            html, err = "", type(e).__name__ + ": " + str(e)[:160]
        ms = int((time.time() - t0) * 1000)
        ctx.close()
        return html, status, ms, err

    def close(self):
        self.browser.close()
        self._pw.stop()


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------
def verdict(missing_pct: float) -> str:
    if missing_pct >= 75:
        return "Invisible to AI crawlers"
    if missing_pct >= 25:
        return "Mostly hidden from AI crawlers"
    if missing_pct >= 5:
        return "Partly hidden from AI crawlers"
    return "Visible (server-rendered)"


def robots_allowed(url: str, bots: list) -> dict:
    parts = urlparse(url)
    rp = urllib.robotparser.RobotFileParser()
    try:
        resp = requests.get(f"{parts.scheme}://{parts.netloc}/robots.txt",
                            headers={"User-Agent": BROWSER_UA}, timeout=RAW_TIMEOUT)
        if resp.status_code >= 400:
            return {b: True for b in bots}
        rp.parse(resp.text.splitlines())
    except requests.RequestException:
        return {b: None for b in bots}
    return {b: rp.can_fetch(b, url) for b in bots}


def compare(raw: Extract, ren: Extract) -> dict:
    raw_text = raw.all_text.lower()
    missing_blocks = [b for b in ren.blocks if b.lower() not in raw_text]
    total = sum(len(b) for b in ren.blocks)
    missing = sum(len(b) for b in missing_blocks)
    raw_heads = {t.lower() for _, t in raw.headings}
    missing_heads = [(l, t) for l, t in ren.headings if t.lower() not in raw_heads]
    pct = round(100 * missing / total, 1) if total else 0.0

    tag_issues = []
    if raw.title != ren.title:
        tag_issues.append(f"Title differs (raw: '{raw.title or 'none'}' / rendered: '{ren.title or 'none'}')")
    if not raw.h1 and ren.h1:
        tag_issues.append("H1 only exists after JavaScript")
    if set(raw.canonical) != set(ren.canonical):
        tag_issues.append(f"Canonical changes after rendering (raw: {raw.canonical or 'none'} / rendered: {ren.canonical or 'none'})")
    if len(ren.canonical) > 1:
        tag_issues.append(f"{len(ren.canonical)} canonical tags after rendering")
    if any("noindex" in r for r in raw.robots):
        tag_issues.append("noindex in raw HTML: Google may skip rendering, so JavaScript cannot remove it")
    if raw.robots != ren.robots:
        tag_issues.append(f"Meta robots changes after rendering (raw: {raw.robots or 'none'} / rendered: {ren.robots or 'none'})")
    if ren.jsonld_count > raw.jsonld_count:
        tag_issues.append(f"Structured data added by JavaScript ({raw.jsonld_count} JSON-LD in raw vs {ren.jsonld_count} rendered)")
    js_links = ren.links - raw.links
    if js_links:
        tag_issues.append(f"{len(js_links)} internal links only exist after JavaScript")

    return {
        "missing_pct": pct,
        "verdict": verdict(pct),
        "rendered_chars": total,
        "missing_chars": missing,
        "raw_chars": sum(len(b) for b in raw.blocks),
        "rendered_blocks": len(ren.blocks),
        "missing_blocks": missing_blocks,
        "rendered_headings": len(ren.headings),
        "missing_headings": missing_heads,
        "tag_issues": tag_issues,
        "js_only_links": sorted(js_links)[:50],
    }


def check_url(url: str, bots: list, renderer: Renderer) -> dict:
    result = {"url": url, "bots": {}, "robots_txt": robots_allowed(url, bots)}

    raws = {b: fetch_raw(url, b) for b in bots}
    for b, r in raws.items():
        result["bots"][b] = {"status": r.status, "ms": r.ms, "bytes": r.bytes,
                             "error": r.error, "challenge": r.challenge,
                             "hash": hashlib.md5(r.html.encode()).hexdigest()[:10] if r.html else ""}

    html, status, ms, err = renderer.render(url)
    result["rendered"] = {"status": status, "ms": ms, "error": err}
    if not html:
        result["error"] = "Browser render failed: " + err
        return result
    ren = extract(html, url)

    # Compare each bot's raw HTML; identical responses are scored once.
    comparisons, cache = {}, {}
    for b, r in raws.items():
        if not r.html or r.error:
            continue
        h = result["bots"][b]["hash"]
        if h not in cache:
            cache[h] = compare(extract(r.html, url), ren)
        comparisons[b] = cache[h]
    result["comparisons"] = comparisons

    # Headline = the best-served bot that got a 200, else the first comparison
    ok = [b for b in comparisons if 200 <= (result["bots"][b]["status"] or 0) < 300]
    if ok:
        head = min(ok, key=lambda b: comparisons[b]["missing_pct"])
        result["headline_bot"] = head
        result["headline"] = comparisons[head]
    else:
        codes = sorted({str(i["status"] or i["error"][:40]) for i in result["bots"].values()})
        result["error"] = ("No AI crawler got a 2xx response (" + ", ".join(codes) + "). "
                           "Fix access or status codes before judging rendering.")
    return result


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
def summarise(res: dict, show_blocks: int = 8) -> str:
    out = [f"## {res['url']}"]
    if "headline" not in res:
        out.append(f"Could not compare: {res.get('error', 'no successful raw fetch')}")
        out.append(_bot_table(res))
        return "\n".join(out)
    h = res["headline"]
    out.append(f"**Verdict: {h['verdict']}**: {h['missing_pct']}% of the rendered body copy "
               f"is missing from the raw HTML ({h['missing_chars']:,} of {h['rendered_chars']:,} characters). "
               f"{len(h['missing_headings'])} of {h['rendered_headings']} headings are missing.")
    out.append("")
    out.append(_bot_table(res))
    if h["tag_issues"]:
        out.append("\n**SEO tags that depend on JavaScript**")
        out += [f"- {t}" for t in h["tag_issues"]]
    if h["missing_headings"]:
        out.append("\n**Headings AI crawlers never see**")
        out += [f"- H{l}: {t}" for l, t in h["missing_headings"][:15]]
    if h["missing_blocks"]:
        out.append("\n**Copy AI crawlers never see** (first blocks, in page order)")
        out += [f"- {b[:160]}{'…' if len(b) > 160 else ''}" for b in h["missing_blocks"][:show_blocks]]
    return "\n".join(out)


def _bot_table(res: dict) -> str:
    rows = ["| Crawler | robots.txt | HTTP | Time | Missing copy |", "| --- | --- | --- | --- | --- |"]
    for b, info in res["bots"].items():
        allowed = res["robots_txt"].get(b)
        rtxt = "allowed" if allowed else ("blocked" if allowed is False else "unknown")
        if info["error"]:
            http = "error"
        elif info["challenge"]:
            http = f"{info['status']} (bot challenge)"
        else:
            http = str(info["status"])
        comp = res.get("comparisons", {}).get(b)
        miss = f"{comp['missing_pct']}%" if comp else "n/a"
        ms = f"{info['ms']:,} ms" if info["ms"] else "-"
        rows.append(f"| {b} | {rtxt} | {http} | {ms} | {miss} |")
    return "\n".join(rows)


CSV_FIELDS = ["url", "verdict", "missing_pct", "missing_chars", "rendered_chars",
              "missing_headings", "rendered_headings", "h1_js_only", "canonical_changes",
              "noindex_in_raw", "jsonld_js_only", "js_only_links", "blocked_or_failed_bots",
              "robots_blocked_bots", "first_missing_heading", "first_missing_copy", "error"]


def csv_row(res: dict) -> dict:
    h = res.get("headline")
    bad = [b for b, i in res["bots"].items() if i["error"] or i["challenge"] or (i["status"] or 0) >= 400]
    blocked = [b for b, a in res["robots_txt"].items() if a is False]
    row = {"url": res["url"], "blocked_or_failed_bots": ", ".join(bad),
           "robots_blocked_bots": ", ".join(blocked), "error": res.get("error", "")}
    if h:
        issues = " | ".join(h["tag_issues"])
        row.update({
            "verdict": h["verdict"], "missing_pct": h["missing_pct"],
            "missing_chars": h["missing_chars"], "rendered_chars": h["rendered_chars"],
            "missing_headings": len(h["missing_headings"]), "rendered_headings": h["rendered_headings"],
            "h1_js_only": "yes" if "H1 only exists after JavaScript" in issues else "no",
            "canonical_changes": "yes" if "Canonical changes" in issues else "no",
            "noindex_in_raw": "yes" if "noindex in raw" in issues else "no",
            "jsonld_js_only": "yes" if "Structured data added" in issues else "no",
            "js_only_links": len(h["js_only_links"]),
            "first_missing_heading": h["missing_headings"][0][1] if h["missing_headings"] else "",
            "first_missing_copy": h["missing_blocks"][0][:200] if h["missing_blocks"] else "",
        })
    return row


def read_url_file(path: str) -> list:
    urls = []
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            for cell in re.split(r"[,\t;]", line):
                cell = cell.strip().strip('"')
                if cell.startswith(("http://", "https://")):
                    urls.append(cell)
    return list(dict.fromkeys(urls))


def main():
    ap = argparse.ArgumentParser(description="Compare AI crawler raw HTML with browser-rendered content.")
    ap.add_argument("urls", nargs="*", help="One or more URLs")
    ap.add_argument("--file", help="Text or CSV file with URLs (any column)")
    ap.add_argument("--bots", default=",".join(DEFAULT_BOTS),
                    help="Comma list of: " + ", ".join(BOTS))
    ap.add_argument("--csv", help="Write a CSV report to this path")
    ap.add_argument("--json", help="Write full JSON results to this path")
    ap.add_argument("--delay", type=float, default=1.0, help="Seconds between URLs (be polite)")
    ap.add_argument("--max", type=int, default=200, help="Maximum URLs per run")
    a = ap.parse_args()

    urls = list(a.urls)
    if a.file:
        urls += read_url_file(a.file)
    urls = [u if u.startswith("http") else "https://" + u for u in dict.fromkeys(urls)][: a.max]
    if not urls:
        ap.error("Give at least one URL or --file")
    bots = [b.strip() for b in a.bots.split(",") if b.strip()]
    unknown = [b for b in bots if b not in BOTS]
    if unknown:
        ap.error(f"Unknown bots: {unknown}. Choose from {list(BOTS)}")

    try:
        renderer = Renderer()
    except Exception as e:
        sys.exit(f"Could not start a headless browser ({e}). Run: python -m playwright install chromium")

    results = []
    try:
        for i, url in enumerate(urls, 1):
            print(f"[{i}/{len(urls)}] {url}", file=sys.stderr)
            try:
                res = check_url(url, bots, renderer)
            except Exception as e:
                res = {"url": url, "bots": {}, "robots_txt": {}, "error": f"{type(e).__name__}: {e}"}
            results.append(res)
            if i < len(urls):
                time.sleep(a.delay)
    finally:
        renderer.close()

    if len(results) == 1:
        print(summarise(results[0]))
    else:
        print("| URL | Verdict | Missing copy | Missing headings | JS-only SEO tags |")
        print("| --- | --- | --- | --- | --- |")
        for r in sorted(results, key=lambda r: -(r.get("headline") or {}).get("missing_pct", -1)):
            h = r.get("headline")
            if h:
                print(f"| {r['url']} | {h['verdict']} | {h['missing_pct']}% | "
                      f"{len(h['missing_headings'])}/{h['rendered_headings']} | {len(h['tag_issues'])} |")
            else:
                print(f"| {r['url']} | Error | - | - | {r.get('error', '')[:60]} |")
        counts = {}
        for r in results:
            v = (r.get("headline") or {}).get("verdict", "Error")
            counts[v] = counts.get(v, 0) + 1
        print("\nTotals: " + ", ".join(f"{k}: {v}" for k, v in counts.items()))

    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            w.writeheader()
            for r in results:
                w.writerow(csv_row(r))
        print(f"\nCSV written: {a.csv}", file=sys.stderr)
    if a.json:
        def clean(o):
            if isinstance(o, set):
                return sorted(o)
            raise TypeError
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, default=clean)
        print(f"JSON written: {a.json}", file=sys.stderr)


if __name__ == "__main__":
    main()
