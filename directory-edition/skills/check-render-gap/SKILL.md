---
name: check-render-gap
description: Checks what AI crawlers (GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-User, PerplexityBot, CCBot) receive from a page without JavaScript, compared with what a real browser renders. Use when the user asks "can ChatGPT see my page", "is this page client-side rendered", "check the JS rendering gap", "what do AI crawlers see", "run the render gap check on these URLs", or shares one URL or a list of URLs for an AI visibility or JavaScript SEO check.
---

# Check the AI render gap

Fetch each URL as AI crawlers do (raw HTML, no JavaScript), render it in headless Chrome, compare both with one set of rules, and report what only exists after JavaScript runs.

Read `references/method.md` before the first comparison. It defines the extraction rules, the score and the verdicts. Apply them exactly, so results stay comparable between runs and between URLs.

## 1. Collect the input

- Accept one URL, several URLs, or a file of URLs (TXT or CSV, URLs in any column).
- Default to all seven crawlers in `references/method.md`. Test a subset only when the user asks.
- Check at most 50 URLs per run. For bigger sites, ask which section or template to sample.
- Only check sites the user owns, manages or has permission to test. If that's unclear for a third-party site, ask once.

## 2. Confirm the tools

The check needs a shell with internet access, `curl`, and Google Chrome or Chromium.

1. Check `curl --version`.
2. Find Chrome: `google-chrome`, `chromium`, or `chromium-browser` on Linux; `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` on macOS; `"C:\Program Files\Google\Chrome\Application\chrome.exe"` on Windows.
3. If either is missing, say what's missing in one line and stop. Don't install software without the user's say-so.
4. If no shell with internet is available (for example in a chat without a computer connected), say the check needs Claude Code or a connected computer.

Work in a new temporary folder and delete it at the end.

## 3. Fetch the raw HTML once per crawler

For each crawler, request the URL with its user agent from `references/method.md`, following redirects, and keep the status code and time:

```bash
curl -sL --max-time 20 -A "USER_AGENT" -o raw-GPTBot.html -w "%{http_code} %{time_total}" "URL"
```

Also fetch `/robots.txt` from the site with a normal browser user agent, and work out whether each crawler's token is allowed for the URL's path.

If two crawlers get byte-identical HTML, compare that HTML once and reuse the result.

## 4. Render the page in headless Chrome

```bash
google-chrome --headless=new --disable-gpu --virtual-time-budget=10000 --user-agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36" --dump-dom "URL" > rendered.html
```

Use the Chrome path found in step 2. If the rendered file is empty, retry once with a longer `--virtual-time-budget`, then report the render as failed for that URL.

## 5. Compare and score

Apply `references/method.md` to the raw HTML and the rendered HTML with the same extraction rules. Writing a short throwaway script for this is fine. Delete it with the temporary folder.

A URL where no crawler got a 2xx status is an error, not a verdict. Report the status codes and stop there for that URL.

## 6. Report back

For a single URL, lead with one line: the verdict, the missing-copy percentage, and how many headings are missing. Then show:

1. A table per crawler: robots.txt (allowed or blocked), HTTP status, bot challenge if any, missing copy
2. SEO tags that depend on JavaScript, each with its fix from `references/interpreting-results.md`
3. The missing headings, then up to eight missing copy blocks in page order
4. One recommended next step, specific to what was found

For several URLs, show a table sorted worst first (URL, verdict, missing copy, missing headings, number of JavaScript-only SEO tags) and a totals line. If the user asks for a CSV, write one row per URL with those columns plus blocked crawlers and the first missing heading.

## 7. Be honest about limits

State these briefly when they matter:

- The raw fetch uses each crawler's user agent from the user's own IP. Firewalls that verify real crawler IPs may answer genuine bots differently. Server logs are the proof.
- Each result is one fetch at one moment. Re-run borderline results.
- Content behind clicks, scroll or logins isn't rendered. Googlebot doesn't click either.
- Google renders JavaScript, so a page can rank in Google and still be invisible to these AI crawlers.

Never claim the check shows what an AI model knows. It shows what each crawler can receive from the page.
