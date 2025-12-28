import asyncio
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import Optional
import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime
import traceback

templates = Jinja2Templates(directory="templates")
app = FastAPI()

class ScrapeRequest(BaseModel):
    url: str

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

def extract_meta(soup, base_url):
    title = soup.find("title")
    desc = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", property="og:description")
    canonical = soup.find("link", rel="canonical")
    lang = soup.html.get("lang") if soup.html else ""
    return {
        "title": title.get_text(strip=True) if title else "",
        "description": desc["content"].strip() if desc and desc.get("content") else "",
        "language": lang or "",
        "canonical": urljoin(base_url, canonical["href"]) if canonical and canonical.get("href") else None
    }

def make_absolute_links(soup, base_url):
    for a in soup.find_all("a", href=True):
        a["href"] = urljoin(base_url, a["href"])

def gather_section(node, base_url, idx):
    headings = [h.get_text(" ", strip=True) for h in node.find_all(["h1", "h2", "h3"])]
    text = " ".join(node.stripped_strings)
    links = [{"text": a.get_text(" ", strip=True), "href": urljoin(base_url, a["href"])} for a in node.find_all("a", href=True)]
    images = [{"src": urljoin(base_url, img.get("src") or ""), "alt": img.get("alt") or ""} for img in node.find_all("img")]
    raw_html = str(node)
    truncated = False
    if len(raw_html) > 2000:
        raw_html = raw_html[:2000]
        truncated = True
    label = headings[0] if headings else "Section"
    return {
        "id": f"{node.name}-{idx}",
        "type": node.name,
        "label": label,
        "sourceUrl": base_url,
        "content": {
            "headings": headings,
            "text": text,
            "links": links,
            "images": images,
            "lists": [],
            "tables": []
        },
        "rawHtml": raw_html,
        "truncated": truncated
    }

async def static_scrape(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; LyftrBot/1.0)"
    }
    async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=15) as client:
        r = await client.get(url)
        r.raise_for_status()
        html = r.text
    soup = BeautifulSoup(html, "lxml")
    make_absolute_links(soup, url)
    meta = extract_meta(soup, url)
    sections = []
    idx = 0
    for tag in ["main", "article", "section", "div"]:
        for node in soup.find_all(tag):
            sec = gather_section(node, url, idx)
            if len(sec["content"]["text"]) > 300:
                sections.append(sec)
                idx += 1
    if not sections:
        body = soup.body or soup
        sections.append(gather_section(body, url, 0))
    return meta, sections

async def playwright_scrape(url):
    from playwright.async_api import async_playwright
    interactions = {"clicks": [], "scrolls": 0, "pages": [url]}
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle", timeout=20000)
        for _ in range(3):
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(0.8)
            interactions["scrolls"] += 1
        html = await page.content()
        await browser.close()
    return html, interactions

@app.post("/scrape")
async def scrape(req: ScrapeRequest):
    url = req.url.strip()
    if urlparse(url).scheme not in ("http", "https"):
        return JSONResponse(status_code=400, content={"error": "Invalid URL"})
    result = {
        "url": url,
        "scrapedAt": datetime.utcnow().isoformat() + "Z",
        "meta": {},
        "sections": [],
        "interactions": {"clicks": [], "scrolls": 0, "pages": [url]},
        "errors": []
    }
    try:
        meta, sections = await static_scrape(url)
        result["meta"] = meta
        result["sections"] = sections
        if sum(len(s["content"]["text"]) for s in sections) < 500:
            html, interactions = await playwright_scrape(url)
            soup = BeautifulSoup(html, "lxml")
            make_absolute_links(soup, url)
            meta = extract_meta(soup, url)
            sections = []
            idx = 0
            for tag in ["main", "article", "section", "div"]:
                for node in soup.find_all(tag):
                    sec = gather_section(node, url, idx)
                    if len(sec["content"]["text"]) > 300:
                        sections.append(sec)
                        idx += 1
            if not sections:
                sections.append(gather_section(soup.body or soup, url, 0))
            result["meta"] = meta
            result["sections"] = sections
            result["interactions"] = interactions
    except Exception as e:
        result["errors"].append({"message": str(e), "trace": traceback.format_exc()})
    return {"result": result}
