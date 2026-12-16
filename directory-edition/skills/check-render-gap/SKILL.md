---
name: check-render-gap
description: Checks what AI crawlers (GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-User, PerplexityBot, CCBot) receive from a page without JavaScript, compared with what a real browser renders. Use when the user asks "can ChatGPT see my page", "is this page client-side rendered", "check the JS rendering gap", "what do AI crawlers see", "run the render gap check on these URLs", or shares one URL or a list of URLs for an AI visibility or JavaScript SEO check.
---

# Check the AI render gap

Get each URL as AI crawlers do (raw HTML, no JavaScript), render it in a real browser, compare both with one set of rules, and report what only exists after JavaScript runs.

Read `references/method.md` before the first comparison. It defines the crawler user agents, the extraction rules, the score and the verdicts. Apply them exactly, so results stay comparable between runs and between URLs.

## 1. Collect the input

- Accept one URL, several URLs, or a file of URLs, with the URLs in any column.
- Default to all seven crawlers in `references/method.md`. Test a subset only when the user asks.
- Check at most 50 URLs per run. For bigger sites, ask which section or template to sample.
- Only check sites the user owns, manages or has permission to test. If that's unclear for a third-party site, ask once.

## 2. Confirm what's available

The check needs two things on the user's computer: a way to request a web page with a chosen user agent, and Google Chrome or Chromium for rendering.

- If either is missing, say what's missing in one line and stop. Don't add software without the user's say-so.
- If the session can't reach the web from the user's computer, say the check needs Claude Code or a connected computer.

Keep working files in a new temporary folder, and remove it at the end.

## 3. Get the raw HTML once per crawler

For each crawler, request the URL once:

- Send that crawler's user agent from `references/method.md`.
- Follow redirects, and give up after 20 seconds.
- Keep the response body, the final HTTP status and the response time.

Also get the site's robots.txt with a normal browser user agent, and work out whether each crawler's token may fetch the URL's path.

If two crawlers receive identical HTML, compare it once and reuse the result for both.

## 4. Render the page in Chrome

Open the URL in Chrome's headless mode with a normal desktop browser user agent. Let the page run its JavaScript for up to 10 seconds, then save the rendered DOM as HTML.

If the rendered DOM comes back empty, try once more with a longer wait, then report the render as failed for that URL.

## 5. Compare and score

Apply `references/method.md` to the raw HTML and to the rendered HTML, with the same extraction rules for both. A short throwaway script in the temporary folder is fine for this.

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

- The raw requests use each crawler's user agent from the user's own IP. Firewalls that verify real crawler IPs may answer genuine bots differently. Server logs are the proof.
- Each result is one fetch at one moment. Re-run borderline results.
- Content behind clicks, scroll or logins isn't rendered. Googlebot doesn't click either.
- Google renders JavaScript, so a page can rank in Google and still be invisible to these AI crawlers.

Never claim the check shows what an AI model knows. It shows what each crawler can receive from the page.
