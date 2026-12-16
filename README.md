# AI Render Gap Checker

![AI Render Gap Checker icon](.claude-plugin/icon.png)

A Claude plugin by [Thanveerul Hak](https://thanveerulhak.com), SEO consultant.

**Can ChatGPT actually read your page?** Google renders JavaScript. Most AI crawlers don't. A page can rank well in Google and still look empty to ChatGPT, Claude and Perplexity.

This plugin shows the gap. It fetches each URL twice and compares the two:

1. **As AI crawlers do:** a plain HTTP request using the published user agent of GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-User, PerplexityBot and CCBot (Common Crawl). No JavaScript runs.
2. **As a browser does:** a headless Chromium browser with JavaScript on.

Both versions go through the same text extractor, so every difference comes from rendering, not from two different parsers.

## What you get

- **A verdict per URL:** Invisible, Mostly hidden, Partly hidden, or Visible to AI crawlers
- **A table per crawler:** robots.txt status, HTTP status, firewall or bot challenges, and missing copy
- **SEO tags that only exist after JavaScript:** title, H1, canonical, meta robots, JSON-LD structured data and internal links
- **The exact headings and copy** that AI crawlers never see, in page order
- **A CSV report** for multi-URL audits, which opens in Google Sheets or Excel

## Install

### Claude Code

```
/plugin marketplace add personalme201-creator/ai-render-gap-checker
/plugin install ai-render-gap-checker@thanveerulhak
```

### From a download

1. Download the latest `.zip` from the [Releases page](https://github.com/personalme201-creator/ai-render-gap-checker/releases) or [thanveerulhak.com](https://thanveerulhak.com).
2. Unzip it.
3. In Claude Code, run `claude --plugin-dir /path/to/ai-render-gap-checker`.

### Requirements

- Python 3.9 or newer on your computer
- The Python packages in `skills/check-render-gap/scripts/requirements.txt`
- A Chromium browser for Playwright

On first use, Claude checks these and asks before installing anything. To install them yourself:

```
pip install -r skills/check-render-gap/scripts/requirements.txt
python -m playwright install chromium
```

If Chromium can't be downloaded, the script uses an installed Google Chrome instead.

## How to use it

Ask Claude in plain words:

- "Can ChatGPT see https://example.com/pricing?"
- "Is this page client-side rendered?"
- "Run the render gap check on these 20 URLs and give me a CSV."

Or run the script yourself:

```
python skills/check-render-gap/scripts/render_gap.py https://example.com/page
python skills/check-render-gap/scripts/render_gap.py --file urls.txt --csv report.csv
python skills/check-render-gap/scripts/render_gap.py https://example.com --bots GPTBot,ClaudeBot
```

## How the score works

- Scripts, styles and the page head are removed, then text blocks are collected: paragraphs, list items, headings, table cells and similar.
- Blocks shorter than 25 characters are ignored, so menu words like "Home" or "Login" can't skew the result.
- **Missing copy** is the share of rendered body text that never appears in the raw HTML.

| Missing copy | Verdict |
| --- | --- |
| 75% or more | Invisible to AI crawlers |
| 25% to 75% | Mostly hidden from AI crawlers |
| 5% to 25% | Partly hidden from AI crawlers |
| Under 5% | Visible (server-rendered) |

## What this plugin runs, fetches and sends

Everything runs on your own computer. The plugin has no server, no account, no analytics and no telemetry.

- **Fetches:** only the URLs you give it, plus each site's `/robots.txt`. Each URL is requested once per selected crawler user agent and once by the headless browser, which also loads that page's own scripts, images and other resources, as any browser would.
- **User agents:** the raw requests use the crawlers' published user-agent strings, so you can see how a site responds to them. They come from your IP address, not from the crawlers' real networks.
- **Sends:** nothing to anyone except the requests to the sites you check. Results stay on your computer, printed in the chat and, if you ask, saved as CSV or JSON files.
- **Installs:** only if packages are missing, and only after Claude asks: `requests`, `beautifulsoup4`, `lxml` and `playwright` from PyPI, plus Playwright's Chromium browser.
- **Pace:** URLs are checked one at a time with a one-second pause between them (`--delay`), up to 200 URLs per run (`--max`).

Only check sites you own, manage, or have permission to test.

## Limits

- Firewalls that verify real crawler IP addresses may treat genuine bots differently from this test. Server logs are the proof.
- Each result is one fetch at one moment. Pages built from APIs can change between loads, so re-run borderline results.
- Content behind clicks, infinite scroll or logins isn't rendered. Googlebot doesn't click either.
- Crawler behaviour changes. The user-agent list sits at the top of `render_gap.py` and is easy to edit.

## Support

Questions, bugs or ideas: open an [issue on GitHub](https://github.com/personalme201-creator/ai-render-gap-checker/issues), or get in touch through [thanveerulhak.com](https://thanveerulhak.com).

## Licence

MIT. See [LICENSE](LICENSE).
