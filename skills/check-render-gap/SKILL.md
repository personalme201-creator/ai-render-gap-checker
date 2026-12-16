---
name: check-render-gap
description: Checks what AI crawlers (GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-User, PerplexityBot, CCBot) receive from a page without JavaScript, compared with what a real browser renders. Use when the user asks "can ChatGPT see my page", "is this page client-side rendered", "check the JS rendering gap", "what do AI crawlers see", "run the render gap check on these URLs", or shares one URL or a list of URLs for an AI visibility or JavaScript SEO check.
---

# Check the AI render gap

Fetch each URL as AI crawlers do (raw HTML, no JavaScript), render it in headless Chromium, run both through the same text extractor, and report what only exists after JavaScript runs.

## 1. Collect the input

- Accept one URL, several URLs, or a file (TXT or CSV, URLs in any column).
- If the user pastes a list in chat, write it to `urls.txt` in the working folder first.
- Ask nothing else unless no URL was given. Default to all seven crawlers.
- Cap a run at 200 URLs. For bigger sites, ask which section or template to sample.

## 2. Make sure the script can run

Run from the plugin's script folder: `${CLAUDE_PLUGIN_ROOT}/skills/check-render-gap/scripts/`.

1. Check Python 3.9+ is available (`python3 --version`, or `python --version` on Windows).
2. Check packages: `python3 -c "import requests, bs4, lxml, playwright"`.
3. If anything is missing, name the missing packages and ask the user before installing. Once they agree, run:
   `python3 -m pip install -r "${CLAUDE_PLUGIN_ROOT}/skills/check-render-gap/scripts/requirements.txt"`
   and `python3 -m playwright install chromium`.
4. If Chromium can't download, the script falls back to an installed Google Chrome automatically.

## 3. Run the check

Single URL:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/check-render-gap/scripts/render_gap.py" https://example.com/page
```

List of URLs, with the CSV the user asked for:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/check-render-gap/scripts/render_gap.py" --file urls.txt --csv render-gap-report.csv
```

Useful options:

- `--bots GPTBot,ChatGPT-User` to test only some crawlers
- `--json results.json` for the full detail behind the summary
- `--delay 2` to slow down on fragile servers (default 1 second between URLs)

Allow about 10–20 seconds per URL. For lists over 20 URLs, run in the background and tell the user it's running.

## 4. Report back

For a single URL, lead with the verdict line the script prints, then show:

1. The crawler table (robots.txt, HTTP status, missing copy per crawler)
2. SEO tags that depend on JavaScript, each with its fix (see `references/interpreting-results.md`)
3. Missing headings, then the first few missing copy blocks
4. One recommended next step, specific to what was found

For a list, show the sorted summary table, the totals line, and the 3 worst URLs with their main problem. Give the CSV path, and say it opens in Google Sheets or Excel.

Read `references/interpreting-results.md` before explaining a verdict, a blocked crawler or a tag issue.

## 5. Be honest about limits

State these briefly when relevant, never as a wall of caveats:

- The raw fetch uses each crawler's user agent from the user's own IP. A firewall that verifies real crawler IPs may treat genuine bots differently. Server logs are the proof.
- It's one fetch at one moment. Pages that build from APIs can vary; re-run borderline results.
- Content behind clicks, scroll or logins isn't rendered here, and Googlebot doesn't click either.
- Google renders JavaScript, so a page can rank in Google and still be invisible to these AI crawlers.

Never claim the tool shows exactly what an AI model "knows". It shows what each crawler can receive from the page.
