# Render gap method

Use these rules for every comparison. Apply the same extraction to the raw HTML and to the rendered HTML.

## Crawler user agents

| Crawler | Company | Purpose | User agent |
| --- | --- | --- | --- |
| GPTBot | OpenAI | Training data | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; +https://openai.com/gptbot` |
| OAI-SearchBot | OpenAI | ChatGPT search index | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot` |
| ChatGPT-User | OpenAI | Live fetch for ChatGPT users | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot` |
| ClaudeBot | Anthropic | Training data | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)` |
| Claude-User | Anthropic | Live fetch for Claude users | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +Claude-User@anthropic.com)` |
| PerplexityBot | Perplexity | Perplexity search index | `Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)` |
| CCBot | Common Crawl | Open web archive used in AI training | `CCBot/2.0 (https://commoncrawl.org/faq/)` |

robots.txt rules and firewalls match the token, the name before the slash. Version numbers in the full strings change over time.

## Extraction

Read these from the `<head>` first:

- Title text
- Every `<link rel="canonical">`, as an absolute URL
- Every `<meta name="robots">` and `<meta name="googlebot">` content
- The number of `<script type="application/ld+json">` blocks

Then remove `script`, `style`, `noscript`, `template`, `svg`, `iframe`, `canvas` and the whole `<head>`, and read the body:

- **Headings:** the text of every H1 to H6, whitespace collapsed
- **Text blocks:** the text of each `p`, `li`, `h1`–`h6`, `td`, `th`, `dd`, `dt`, `blockquote`, `figcaption`, `pre`, `summary`, `label` and `caption` that isn't inside another of those tags. Add text written directly inside `div`, `section`, `article`, `main` or `span` elements that aren't inside those tags.
- Collapse whitespace in every block. Drop blocks under 25 characters. Drop exact duplicates.
- **Internal links:** every `<a href>` on the same host, made absolute, with any `#fragment` removed
- **Full text:** all body text, whitespace collapsed, lower-cased

## Score

- A rendered block is **missing** when its lower-cased text doesn't appear anywhere in the raw full text.
- **Missing copy %** = characters in missing blocks ÷ characters in all rendered blocks × 100, to one decimal place.
- A rendered heading is **missing** when no raw heading has the same text, ignoring case.
- The headline result uses the crawler with the lowest missing-copy % among those that got a 2xx status. List every crawler in the table.

## Verdicts

| Missing copy | Verdict |
| --- | --- |
| 75% or more | Invisible to AI crawlers |
| 25% to under 75% | Mostly hidden from AI crawlers |
| 5% to under 25% | Partly hidden from AI crawlers |
| Under 5% | Visible (server-rendered) |

## SEO tag checks

Flag each of these, comparing raw with rendered:

- The title differs
- There's no H1 in the raw HTML, but there is one after rendering
- The set of canonical URLs differs, or there's more than one canonical after rendering
- The raw HTML contains `noindex`, because Google may skip rendering and JavaScript can't remove it
- The meta robots values differ
- The rendered page has more JSON-LD blocks than the raw HTML
- Internal links exist after rendering that the raw HTML doesn't have (give the count)

## Access checks

- **robots.txt:** apply standard robots.txt matching for each crawler's token to the URL's path. A missing robots.txt, or a 4xx response for it, means allowed.
- **Bot challenge:** a 403, 429 or 503 status whose HTML contains "just a moment", "cf-chl", "attention required", "verify you are human", "captcha", "access denied" or "enable javascript and cookies".
- **Different responses:** if crawlers get different HTML from each other, report it, because the server is treating user agents differently.
