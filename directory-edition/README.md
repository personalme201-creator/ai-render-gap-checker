# AI Render Gap Checker

![AI Render Gap Checker icon](.claude-plugin/icon.png)

A Claude plugin by [Thanveerul Hak](https://thanveerulhak.com), SEO consultant.

**Can ChatGPT actually read your page?** Google renders JavaScript. Most AI crawlers don't. A page can rank well in Google and still look empty to ChatGPT, Claude and Perplexity.

This plugin shows the gap. Claude fetches each URL twice and compares the two:

1. **As AI crawlers do:** a plain request using the published user agent of GPTBot, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-User, PerplexityBot and CCBot (Common Crawl). No JavaScript runs.
2. **As a browser does:** Google Chrome in headless mode, with JavaScript on.

Both versions are read with the same extraction rules, so every difference comes from rendering.

## What you get

- **A verdict per URL:** Invisible, Mostly hidden, Partly hidden, or Visible to AI crawlers
- **A table per crawler:** robots.txt status, HTTP status, bot challenges and missing copy
- **SEO tags that only exist after JavaScript:** title, H1, canonical, meta robots, JSON-LD structured data and internal links
- **The exact headings and copy** that AI crawlers never see, in page order
- **A CSV report** for multi-URL audits, if you ask for one

## Requirements

- Claude Code, or Claude with a computer connected, so it can run commands
- `curl`, which comes with macOS, Windows 10 and later, and most Linux systems
- Google Chrome or Chromium

This plugin contains instructions only, no code. Claude runs the commands the skill describes and writes any short comparison it needs in a temporary folder, which it deletes afterwards.

## How to use it

Ask Claude in plain words:

- "Can ChatGPT see https://example.com/pricing?"
- "Is this page client-side rendered?"
- "Run the render gap check on these 20 URLs and give me a CSV."

## What this plugin runs, fetches and sends

Everything runs on your own computer. The plugin has no server, no account, no analytics and no telemetry.

- **Fetches:** only the URLs you give it, plus each site's `/robots.txt`. Each URL is requested once per selected crawler user agent with `curl`, and once by headless Chrome, which also loads that page's own scripts, images and other resources, as any browser would.
- **User agents:** the `curl` requests use the crawlers' published user-agent strings, so you can see how a site responds to them. They come from your IP address, not from the crawlers' real networks.
- **Sends:** nothing to anyone except the requests to the sites you check. Results stay in your chat and, if you ask, in a CSV file.
- **Installs:** nothing. If `curl` or Chrome is missing, Claude tells you and stops.

Only check sites you own, manage, or have permission to test.

## Limits

- Firewalls that verify real crawler IP addresses may treat genuine bots differently from this test. Server logs are the proof.
- Each result is one fetch at one moment. Re-run borderline results.
- Content behind clicks, infinite scroll or logins isn't rendered. Googlebot doesn't click either.

## More

- Full guide: [thanveerulhak.com/resources/ai-render-gap-checker](https://thanveerulhak.com/resources/ai-render-gap-checker/)
- Source and issues: [github.com/personalme201-creator/ai-render-gap-checker](https://github.com/personalme201-creator/ai-render-gap-checker)

## Licence

MIT. See [LICENSE](LICENSE).
