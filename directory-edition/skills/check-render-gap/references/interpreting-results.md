# Interpreting render gap results

## How the score works

- Both the raw HTML and the rendered DOM go through one extractor: scripts, styles and `<head>` are removed, then text blocks (paragraphs, list items, headings, table cells and similar) are collected.
- Blocks under 25 characters are ignored, so "Home", "Login" and "Accept" can't inflate or hide a gap.
- **Missing copy %** = characters of rendered body copy that never appear in the raw HTML ÷ all rendered body copy.
- The headline uses the best-served crawler that got a 2xx response. Other crawlers are listed per row.

## Verdicts

| Missing copy | Verdict | What it means |
| --- | --- | --- |
| 75% or more | Invisible to AI crawlers | The raw HTML is a shell. ChatGPT, Claude and Perplexity fetchers get navigation, footer and boilerplate only. |
| 25–75% | Mostly hidden | Main content or key sections are built by JavaScript. |
| 5–25% | Partly hidden | Some blocks (reviews, tabs, FAQs, prices) load with JavaScript. Check whether they matter. |
| Under 5% | Visible (server-rendered) | Content is in the raw HTML. Rendering is not the problem. |

## Crawler table columns

- **robots.txt blocked**: the site tells that crawler not to fetch the page. Rendering doesn't matter for that crawler until robots.txt changes. Cloudflare-managed robots.txt blocks several AI crawlers by default on newer domains.
- **HTTP 403 / 429 / 503 (bot challenge)**: a firewall or CDN is challenging that user agent. Check the CDN's bot settings (Cloudflare, Akamai, Sucuri, Wordfence).
- **Different % per crawler**: the server sends different HTML to different user agents. Investigate before trusting any single number.

## SEO tag issues and fixes

| Issue | Why it matters | Fix |
| --- | --- | --- |
| H1 only exists after JavaScript | ChatGPT search snippets usually start at the H1; non-rendering crawlers see no topic | Server-render the H1 and first paragraph |
| Title differs | Crawlers that don't render index the placeholder title | Set the final title in the server HTML |
| Canonical changes after rendering | Google checks canonical before and after rendering; two values send conflicting signals | One canonical, in raw HTML, matching the rendered one |
| More than one canonical after rendering | Unexpected canonical selection | Remove the duplicate |
| noindex in raw HTML | Google may skip rendering, so JavaScript can't remove it | Remove noindex from server HTML on pages meant to rank |
| Meta robots changes after rendering | Different crawlers get different indexing instructions | Set robots once, server-side |
| Structured data added by JavaScript | Non-rendering crawlers never see the schema | Output JSON-LD in the server HTML |
| Internal links only after JavaScript | GPTBot and ClaudeBot can't discover those pages; Google finds them more slowly | Render navigation and links as `<a href>` in raw HTML |

## Common causes by stack

- **React, Vue or Angular single-page app**: whole page client-rendered. Move to SSR or static generation (Next.js, Nuxt, Angular SSR) or prerender.
- **Next.js**: usually fine. Gaps come from data fetched in the browser (`useEffect`, client components loading the main copy).
- **WordPress**: usually fine. Gaps come from AJAX filters, review widgets, tab plugins and some page-builder elements.
- **Shopify**: usually fine. Gaps come from apps that inject reviews, FAQs or descriptions with JavaScript.

## What the tool cannot tell you

- Whether a genuine crawler from its real IP range gets the same response. Server logs confirm that.
- What a model has already learned about the brand.
- Content behind clicks, infinite scroll or logins.
- Gemini and Copilot rendering: they lean on Google and Bing infrastructure, and tests disagree on how far they render. Raw HTML is the safe default.
