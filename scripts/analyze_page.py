#!/usr/bin/env python3
"""
analyze_page.py — Marketing page analyzer (stdlib only)

Fetches a URL and extracts marketing-relevant signals: SEO, content structure,
trust signals, CTAs, social proof, conversion elements, schema, tracking,
and AI-search readiness. Returns a structured JSON result.

Usage:
    python3 analyze_page.py <url>
    python3 analyze_page.py <url> --json > out.json
"""

import sys
import json
import re
import ssl
import urllib.request
import urllib.error
from html.parser import HTMLParser
from urllib.parse import urlparse, urljoin


USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

TRACKING_SIGNATURES = {
    "gtag": "Google Analytics (gtag)",
    "googletagmanager": "Google Tag Manager",
    "google-analytics": "Google Analytics",
    "fbevents": "Meta Pixel",
    "connect.facebook.net": "Meta/Facebook",
    "snap.licdn": "LinkedIn Insight Tag",
    "px.ads.linkedin": "LinkedIn Insight Tag",
    "hotjar": "Hotjar",
    "fullstory": "FullStory",
    "mixpanel": "Mixpanel",
    "amplitude": "Amplitude",
    "segment.io": "Segment",
    "hs-scripts.com": "HubSpot",
    "hs-analytics": "HubSpot Analytics",
    "intercom": "Intercom",
    "crisp.chat": "Crisp Chat",
    "drift.com": "Drift",
    "analytics.tiktok": "TikTok Pixel",
    "clarity.ms": "Microsoft Clarity",
    "plausible.io": "Plausible",
    "usefathom.com": "Fathom",
    "posthog.com": "PostHog",
    "snap.pixel": "Snapchat Pixel",
    "pinterest.com/ct": "Pinterest Tag",
    "reddit.com/ads": "Reddit Pixel",
}

CTA_PHRASES = (
    "sign up", "get started", "try free", "start free", "start trial",
    "buy now", "add to cart", "shop now", "subscribe", "join",
    "register", "download", "book", "schedule", "request demo",
    "get a demo", "contact us", "learn more", "see pricing",
    "create account", "claim", "unlock", "try now", "free trial",
    "start now", "get quote", "apply now",
)

SOCIAL_HOSTS = {
    "twitter.com": "twitter",
    "x.com": "x",
    "facebook.com": "facebook",
    "linkedin.com": "linkedin",
    "instagram.com": "instagram",
    "youtube.com": "youtube",
    "youtu.be": "youtube",
    "tiktok.com": "tiktok",
    "github.com": "github",
    "discord.gg": "discord",
    "discord.com": "discord",
    "t.me": "telegram",
    "pinterest.com": "pinterest",
    "reddit.com": "reddit",
    "medium.com": "medium",
    "threads.net": "threads",
    "bsky.app": "bluesky",
}

AI_CRAWLER_UAS = (
    "gptbot", "claudebot", "claude-web", "perplexitybot",
    "google-extended", "ccbot", "anthropic-ai", "bingbot",
    "applebot-extended", "meta-externalagent",
)


class MarketingPageParser(HTMLParser):
    """Extracts marketing-relevant signals from HTML via stdlib only."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.meta_description = ""
        self.meta_keywords = ""
        self.og_tags = {}
        self.twitter_tags = {}
        self.headings = {"h1": [], "h2": [], "h3": [], "h4": [], "h5": [], "h6": []}
        self.links = []
        self.images = []
        self.forms = []
        self.buttons = []
        self.scripts = []
        self.schema_data = []
        self.ctas = []
        self.social_links = []
        self.tracking_scripts = []
        self.canonical = ""
        self.robots_meta = ""
        self.viewport = ""
        self.language = ""
        self.favicon = ""

        # Parse state
        self._in_title = False
        self._in_heading = None
        self._in_button = False
        self._in_a = False
        self._in_script = False
        self._script_type = ""
        self._in_form = False
        self._current_form = {}
        self._form_fields = []
        self._current_text_buf = ""
        self._text_chunks = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)

        if tag == "html":
            self.language = a.get("lang", "")

        elif tag == "title":
            self._in_title = True
            self._current_text_buf = ""

        elif tag == "meta":
            name = a.get("name", "").lower()
            prop = a.get("property", "").lower()
            content = a.get("content", "") or ""
            if name == "description":
                self.meta_description = content
            elif name == "keywords":
                self.meta_keywords = content
            elif name == "viewport":
                self.viewport = content
            elif name == "robots":
                self.robots_meta = content
            elif prop.startswith("og:"):
                self.og_tags[prop] = content
            elif name.startswith("twitter:"):
                self.twitter_tags[name] = content

        elif tag == "link":
            rels = a.get("rel", "")
            href = a.get("href", "")
            if "canonical" in rels:
                self.canonical = href
            if "icon" in rels and not self.favicon:
                self.favicon = href

        elif tag in self.headings:
            self._in_heading = tag
            self._current_text_buf = ""

        elif tag == "a":
            self._in_a = True
            self._current_text_buf = ""
            href = a.get("href", "") or ""
            self.links.append({"href": href, "text": "", "rel": a.get("rel", "")})
            for host, name in SOCIAL_HOSTS.items():
                if host in href:
                    self.social_links.append({"platform": name, "url": href})
                    break

        elif tag == "img":
            self.images.append({
                "src": a.get("src", ""),
                "alt": a.get("alt", ""),
                "has_alt": "alt" in a,
                "loading": a.get("loading", ""),
                "width": a.get("width", ""),
                "height": a.get("height", ""),
            })

        elif tag == "button":
            self._in_button = True
            self._current_text_buf = ""

        elif tag == "form":
            self._in_form = True
            self._current_form = {
                "action": a.get("action", ""),
                "method": a.get("method", "GET").upper(),
            }
            self._form_fields = []

        elif tag in ("input", "textarea", "select") and self._in_form:
            self._form_fields.append({
                "type": a.get("type", tag),
                "name": a.get("name", ""),
                "placeholder": a.get("placeholder", ""),
                "required": "required" in a,
            })

        elif tag == "script":
            self._in_script = True
            self._script_type = a.get("type", "")
            self._current_text_buf = ""
            src = a.get("src", "")
            if src:
                self.scripts.append(src)
                self._classify_tracking(src)

    def handle_endtag(self, tag):
        text = self._current_text_buf.strip()

        if tag == "title":
            self._in_title = False
            self.title = text

        elif tag in self.headings and self._in_heading == tag:
            if text:
                self.headings[tag].append(text)
            self._in_heading = None

        elif tag == "a" and self._in_a:
            self._in_a = False
            if self.links:
                self.links[-1]["text"] = text
                href = self.links[-1]["href"]
                lower = text.lower()
                for phrase in CTA_PHRASES:
                    if phrase in lower:
                        self.ctas.append({"text": text, "href": href, "type": "link"})
                        break

        elif tag == "button" and self._in_button:
            self._in_button = False
            if text:
                self.buttons.append(text)
                lower = text.lower()
                if any(p in lower for p in CTA_PHRASES) or len(text) > 3:
                    self.ctas.append({"text": text, "type": "button"})

        elif tag == "form" and self._in_form:
            self._in_form = False
            self._current_form["fields"] = self._form_fields
            self._current_form["field_count"] = len(self._form_fields)
            self.forms.append(self._current_form)

        elif tag == "script" and self._in_script:
            self._in_script = False
            body = self._current_text_buf
            self._classify_tracking(body)
            if self._script_type == "application/ld+json":
                try:
                    schema = json.loads(body)
                    if isinstance(schema, list):
                        self.schema_data.extend(schema)
                    else:
                        self.schema_data.append(schema)
                except (json.JSONDecodeError, ValueError):
                    pass

    def handle_data(self, data):
        if self._in_title or self._in_heading or self._in_a or self._in_button or self._in_script:
            self._current_text_buf += data
        else:
            self._text_chunks.append(data)

    def _classify_tracking(self, blob):
        low = (blob or "").lower()
        for needle, label in TRACKING_SIGNATURES.items():
            if needle in low and label not in self.tracking_scripts:
                self.tracking_scripts.append(label)
        # Inline GA / fbq without a src
        if "fbq(" in low and "Meta Pixel" not in self.tracking_scripts:
            self.tracking_scripts.append("Meta Pixel (inline)")
        if ("gtag(" in low or "dataLayer" in low) and \
           "Google Analytics (gtag)" not in self.tracking_scripts and \
           "Google Tag Manager" not in self.tracking_scripts:
            self.tracking_scripts.append("Google Analytics / GTM (inline)")

    def full_text(self):
        return re.sub(r"\s+", " ", " ".join(self._text_chunks)).strip()

    def results(self):
        text = self.full_text()
        word_count = len(text.split())

        images_without_alt = sum(
            1 for i in self.images if not i.get("has_alt") or not i.get("alt")
        )
        images_lazy = sum(1 for i in self.images if i.get("loading") == "lazy")
        images_webp = sum(1 for i in self.images if ".webp" in i.get("src", "").lower())

        heading_issues = []
        if not self.headings["h1"]:
            heading_issues.append("Missing H1")
        elif len(self.headings["h1"]) > 1:
            heading_issues.append(f"Multiple H1 tags ({len(self.headings['h1'])})")
        if self.headings["h3"] and not self.headings["h2"]:
            heading_issues.append("H3 used without H2 (skipped level)")
        if self.headings["h4"] and not self.headings["h3"]:
            heading_issues.append("H4 used without H3 (skipped level)")

        schema_types = []
        for s in self.schema_data:
            if isinstance(s, dict):
                t = s.get("@type", "Unknown")
                if isinstance(t, list):
                    schema_types.extend(t)
                else:
                    schema_types.append(t)

        return {
            "seo": {
                "title": self.title,
                "title_length": len(self.title),
                "title_ok": 30 <= len(self.title) <= 60,
                "meta_description": self.meta_description,
                "meta_description_length": len(self.meta_description),
                "meta_description_ok": 120 <= len(self.meta_description) <= 160,
                "canonical": self.canonical,
                "robots_meta": self.robots_meta,
                "has_viewport": bool(self.viewport),
                "viewport": self.viewport,
                "language": self.language,
                "og_tags": self.og_tags,
                "twitter_tags": self.twitter_tags,
                "headings": {k: v for k, v in self.headings.items() if v},
                "heading_issues": heading_issues,
                "images_total": len(self.images),
                "images_without_alt": images_without_alt,
                "images_lazy_loading": images_lazy,
                "images_webp": images_webp,
                "favicon": self.favicon,
            },
            "content": {
                "word_count": word_count,
                "headings_count": sum(len(v) for v in self.headings.values()),
                "h1": self.headings["h1"],
                "h2": self.headings["h2"][:20],
                "reading_time_min": max(1, word_count // 225),
            },
            "conversion": {
                "ctas": self.ctas[:30],
                "cta_count": len(self.ctas),
                "forms": self.forms,
                "form_count": len(self.forms),
                "buttons": self.buttons[:30],
                "button_count": len(self.buttons),
            },
            "trust": {
                "social_links": self.social_links,
                "social_link_count": len(self.social_links),
            },
            "tracking": {
                "tools_detected": sorted(set(self.tracking_scripts)),
                "tools_count": len(set(self.tracking_scripts)),
                "schema_types": schema_types,
                "schema_count": len(self.schema_data),
            },
            "technical": {
                "total_links": len(self.links),
                "scripts_count": len(self.scripts),
            },
        }


def fetch(url, timeout=15):
    """Fetch a URL. Returns (content, error) — error is None on success."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            data = resp.read()
            charset = resp.headers.get_content_charset() or "utf-8"
            return data.decode(charset, errors="replace"), None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code} {e.reason}"
    except urllib.error.URLError as e:
        return None, f"URL error: {e.reason}"
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"


def fetch_robots(origin):
    content, err = fetch(f"{origin}/robots.txt", timeout=10)
    if err:
        return {"exists": False, "error": err}
    low = content.lower()
    blocked_ai_crawlers = [ua for ua in AI_CRAWLER_UAS if f"user-agent: {ua}" in low and "disallow: /" in low.split(f"user-agent: {ua}", 1)[1][:200]]
    return {
        "exists": True,
        "has_sitemap_reference": "sitemap:" in low,
        "blocks_ai_crawlers": blocked_ai_crawlers,
        "length": len(content),
        "preview": content[:500],
    }


def fetch_sitemap(origin):
    content, err = fetch(f"{origin}/sitemap.xml", timeout=10)
    if err:
        return {"exists": False, "error": err}
    url_count = content.count("<url>") or content.count("<loc>")
    is_index = "<sitemapindex" in content
    return {
        "exists": True,
        "is_index": is_index,
        "url_count": url_count,
    }


def fetch_llms_txt(origin):
    content, err = fetch(f"{origin}/llms.txt", timeout=10)
    if err:
        return {"exists": False}
    return {"exists": True, "length": len(content), "preview": content[:500]}


def compute_scores(page):
    """Compute 0–10 sub-scores for SEO, CTA, Trust, Tracking."""
    scores = {}

    seo = page["seo"]
    s = 10
    if not seo["title"]:
        s -= 3
    elif not seo["title_ok"]:
        s -= 1
    if not seo["meta_description"]:
        s -= 3
    elif not seo["meta_description_ok"]:
        s -= 1
    if not seo["headings"].get("h1"):
        s -= 2
    if seo["images_without_alt"] > 0:
        s -= min(2, seo["images_without_alt"] // 2 + 1)
    if seo["heading_issues"]:
        s -= 1
    if not seo["has_viewport"]:
        s -= 1
    scores["seo"] = max(0, s)

    conv = page["conversion"]
    if conv["cta_count"] == 0:
        scores["cta"] = 1
    elif conv["cta_count"] == 1:
        scores["cta"] = 4
    elif conv["cta_count"] < 4:
        scores["cta"] = 6
    elif conv["cta_count"] < 8:
        scores["cta"] = 8
    else:
        scores["cta"] = 9
    if any(len(c.get("text", "")) > 10 for c in conv["ctas"]):
        scores["cta"] = min(10, scores["cta"] + 1)

    trust = 5
    if page["trust"]["social_link_count"] >= 3:
        trust += 2
    elif page["trust"]["social_link_count"] >= 1:
        trust += 1
    if page["tracking"]["schema_count"] > 0:
        trust += 1
    if any("Organization" in t for t in page["tracking"]["schema_types"]):
        trust += 1
    scores["trust"] = min(10, trust)

    tc = page["tracking"]["tools_count"]
    if tc == 0:
        scores["tracking"] = 2
    elif tc == 1:
        scores["tracking"] = 5
    elif tc == 2:
        scores["tracking"] = 7
    else:
        scores["tracking"] = 9

    return scores


def analyze(url):
    html, err = fetch(url)
    if err:
        return {"url": url, "status": "error", "message": err}

    parser = MarketingPageParser()
    try:
        parser.feed(html)
    except Exception as e:
        return {"url": url, "status": "error", "message": f"Parse error: {e}"}

    page = parser.results()

    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    domain = parsed.netloc

    internal = external = 0
    for link in parser.links:
        href = link.get("href", "")
        if href.startswith("/") or domain in href or href.startswith("#"):
            internal += 1
        elif href.startswith("http"):
            external += 1
    page["technical"]["internal_links"] = internal
    page["technical"]["external_links"] = external

    page["robots"] = fetch_robots(origin)
    page["sitemap"] = fetch_sitemap(origin)
    page["llms_txt"] = fetch_llms_txt(origin)

    page["scores"] = compute_scores(page)
    page["overall_score"] = round(sum(page["scores"].values()) / len(page["scores"]), 1)

    return {"url": url, "status": "success", "analysis": page}


def main():
    if len(sys.argv) < 2:
        print(json.dumps({
            "usage": "python3 analyze_page.py <url> [--json]",
            "example": "python3 analyze_page.py https://example.com",
        }, indent=2))
        return

    url = sys.argv[1]
    if not url.startswith("http"):
        url = "https://" + url

    result = analyze(url)
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
