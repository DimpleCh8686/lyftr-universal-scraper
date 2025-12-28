# Design Notes
## Static vs JS Fallback
- Strategy: Try static fetch with httpx first and parse with BeautifulSoup. If the aggregated textual content across key landmarks (main, article, sections) is small (heuristic: < 400 characters) or if obvious script-driven placeholders exist, fall back to Playwright for JS rendering.

## Wait Strategy for JS
- [x] Network idle
- [x] Fixed sleep
- [x] Wait for selectors
- Details: After navigation with Playwright, wait for 'networkidle' then a short fixed sleep (0.5s). Additionally try waiting for a `main` selector if present with a timeout.

## Click & Scroll Strategy
- Click flows implemented: Attempt to click elements that match common patterns:
  - buttons or elements containing text like "Load more", "Show more", "More", or have aria-controls.
  - role="tab" and [role="tab"] selectors.
- Scroll / pagination approach:
  - Simulate scroll down operations up to 3 times waiting briefly for network activity/new nodes.
  - Also detect and follow pagination "next" links if present (up to 3 pages).
- Stop conditions:
  - Max scrolls = 3
  - Max clicks per selector = 1
  - Per-action timeout = 8s

## Section Grouping & Labels
- How you group DOM into sections:
  - Use semantic landmarks (header, nav, main, section, footer, article).
  - Additionally, use headings (h1-h3) and collect following siblings into a section until the next heading of same level.
- How you derive section `type` and `label`:
  - Type is guessed from tag name or heading text keywords (hero, nav, footer, list, grid, faq, pricing), otherwise 'section' or 'unknown'.
  - Label: prefer the heading text; otherwise use first 5-7 words of the section text.

## Noise Filtering & Truncation
- What you filter out:
  - Common cookie banners, overlays, modals matched by selectors like '#cookie', '.cookie', '.overlay', '.modal', '[data-testid="cookie-banner"]'.
- How you truncate `rawHtml` and set `truncated`:
  - rawHtml is truncated to 2000 characters. If the HTML is longer, `truncated: true`.
