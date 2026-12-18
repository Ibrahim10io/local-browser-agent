from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urljoin

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


def safe_url(raw: str) -> str:
    value = raw.strip()
    if not re.match(r"^https?://", value, re.I):
        value = "https://" + value
    parsed = urlparse(value)
    if not parsed.hostname or parsed.scheme not in {"http", "https"}:
        raise ValueError("URL invalide : indique une adresse http(s) publique.")
    host = parsed.hostname.lower()
    if host in {"localhost"} or host.endswith(".localhost") or host.endswith(".local"):
        raise ValueError("Les adresses locales ne sont pas autorisées.")
    if re.match(r"^(127\\.|10\\.|192\\.168\\.|169\\.254\\.)", host):
        raise ValueError("Les adresses IP locales ne sont pas autorisées.")
    return value


def slug(value: str) -> str:
    host = urlparse(value).hostname or "site"
    return re.sub(r"[^a-zA-Z0-9.-]+", "-", host).strip("-") or "site"


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit visuel simple d'un site public.")
    parser.add_argument("url", help="URL publique à analyser")
    parser.add_argument("--timeout", type=int, default=30000, help="Délai maximum en ms (défaut : 30000)")
    args = parser.parse_args()

    url = safe_url(args.url)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    output = Path("reports") / f"{slug(url)}-{timestamp}"
    output.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        response_status = None
        error = None

        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=args.timeout)
            response_status = response.status if response else None
            try:
                page.wait_for_load_state("networkidle", timeout=5000)
            except PlaywrightTimeoutError:
                pass
            page.screenshot(path=str(output / "desktop.png"), full_page=True)
            title = page.title()
            description = page.locator('meta[name="description"]').get_attribute("content")
            links = page.locator("a[href]").evaluate_all(
                "(els) => els.map(a => ({text: (a.innerText || a.getAttribute('aria-label') || '').trim().slice(0,120), href: a.href}))"
            )
            internal_links = [item for item in links if urlparse(item["href"]).netloc == urlparse(url).netloc]
            mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
            mobile.goto(url, wait_until="domcontentloaded", timeout=args.timeout)
            mobile.screenshot(path=str(output / "mobile.png"), full_page=True)
            mobile_metrics = mobile.evaluate("""() => ({
                viewportWidth: window.innerWidth,
                documentWidth: document.documentElement.scrollWidth,
                horizontalOverflow: document.documentElement.scrollWidth > window.innerWidth
            })""")
            mobile.close()
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            title = page.title() if not page.is_closed() else ""
            description = None
            internal_links = []
            mobile_metrics = None
        finally:
            browser.close()

    report = {
        "url": url,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "http_status": response_status,
        "title": title,
        "description": description,
        "internal_links_count": len(internal_links),
        "internal_links": internal_links[:100],
        "mobile": mobile_metrics,
        "error": error,
        "screenshots": ["desktop.png", "mobile.png"],
    }
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Analyse terminée : {output}")
    print(json.dumps({k: v for k, v in report.items() if k != "internal_links"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
