# Lyftr AI — Universal Website Scraper (MVP)

## What this project is
A minimal FastAPI-based universal website scraper (MVP) with a small JSON viewer frontend.
Given a URL, it attempts static scraping and falls back to Playwright for JS-rendered pages.

## Run
Make the runner executable and run:

```bash
chmod +x run.sh
./run.sh
```

This script will:
1. Create a virtual environment (.venv)
2. Install dependencies from `requirements.txt`
3. Install Playwright browsers (`python -m playwright install`)
4. Start uvicorn serving the app at http://localhost:8000

## Primary test URLs used
- https://en.wikipedia.org/wiki/Artificial_intelligence — static page
- https://vercel.com/ — JS-heavy marketing page with tabs
- https://news.ycombinator.com/ — pagination to depth 3

## Endpoints
- GET /healthz
- GET /         (Simple frontend)
- POST /scrape  (JSON body: { "url": "https://example.com" })

## Known limitations
- This is an MVP implementation. The heuristics for switching to JS rendering are simple (based on text length).
- Playwright is used as a fallback and may require additional environment setup on some systems.
- Only basic noise filtering is implemented (common cookie and modal selectors).
- The scraper is conservative with timeouts to avoid hanging.

See `design_notes.md` for details on strategies and heuristics.
