#!/usr/bin/env python3
"""
competitor_scanner.py — Multi-URL positioning scan

Fetches a list of competitor URLs and extracts positioning signals in one pass:
hero copy, primary CTA, pricing anchor, social proof, and testimonial excerpts.

Usage:
    python3 competitor_scanner.py <url1> <url2> <url3> ...
    python3 competitor_scanner.py --file competitors.txt
"""

import sys
import json
import re
from urllib.parse import urlparse

# Reuse the fetcher and parser from analyze_page.py
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from analyze_page import fetch, MarketingPageParser  # noqa: E402


PRICE_PATTERNS = [
    r"\$\s?\d+(?:[,.]\d+)?(?:\s?/\s?(?:mo|month|yr|year|user))?",
    r"€\s?\d+(?:[,.]\d+)?",
    r"£\s?\d+(?:[,.]\d+)?",
    r"\bfree\b",
    r"\bfrom \$\d+",
    r"\bstarting at \$\d+",
]

TESTIMONIAL_HINTS = ("testimonial", "review", "quote", "customer", "case study")
TRUST_HINTS = ("trusted by", "used by", "backed by", "customers", "companies")


def scan_url(url):
    html, err = fetch(url)
    if err:
        return {"url": url, "status": "error", "message": err}

    parser = MarketingPageParser()
    try:
        parser.feed(html)
    except Exception as e:
        return {"url": url, "status": "error", "message": f"parse: {e}"}

    res = parser.results()

    hero_headline = res["content"]["h1"][0] if res["content"]["h1"] else ""
    hero_subhead = res["content"]["h2"][0] if res["content"]["h2"] else ""

    primary_cta = ""
    if res["conversion"]["ctas"]:
        primary_cta = res["conversion"]["ctas"][0].get("text", "")

    text_lower = html.lower()
    prices_found = []
    for pat in PRICE_PATTERNS:
        matches = re.findall(pat, html, flags=re.IGNORECASE)
        prices_found.extend(matches[:5])
    prices_found = list(dict.fromkeys(prices_found))[:10]

    trust_row = any(h in text_lower for h in TRUST_HINTS)
    testimonial_present = any(h in text_lower for h in TESTIMONIAL_HINTS)

    return {
        "url": url,
        "status": "success",
        "brand_signals": {
            "title": res["seo"]["title"],
            "meta_description": res["seo"]["meta_description"],
            "hero_headline": hero_headline,
            "hero_subhead": hero_subhead,
            "primary_cta": primary_cta,
            "cta_count": res["conversion"]["cta_count"],
            "form_count": res["conversion"]["form_count"],
        },
        "positioning": {
            "prices_visible": prices_found,
            "has_trust_row": trust_row,
            "has_testimonials": testimonial_present,
            "social_platforms": [s["platform"] for s in res["trust"]["social_links"]],
            "schema_types": res["tracking"]["schema_types"],
        },
        "tracking_stack": res["tracking"]["tools_detected"],
    }


def main():
    urls = []
    if len(sys.argv) > 1 and sys.argv[1] == "--file":
        if len(sys.argv) < 3:
            print("Missing file path", file=sys.stderr)
            sys.exit(1)
        with open(sys.argv[2]) as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    else:
        urls = [u for u in sys.argv[1:] if u]

    if not urls:
        print(json.dumps({
            "usage": "python3 competitor_scanner.py <url1> <url2> ...",
            "alt": "python3 competitor_scanner.py --file competitors.txt",
        }, indent=2))
        return

    results = []
    for url in urls:
        if not url.startswith("http"):
            url = "https://" + url
        results.append(scan_url(url))

    print(json.dumps({"scanned": len(results), "results": results},
                     indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
