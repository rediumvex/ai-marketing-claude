#!/usr/bin/env python3
"""
social_calendar.py — Pillar-based social content calendar generator

Produces a balanced N-day calendar across selected content pillars and platforms.
Output is a JSON schedule the model can fill in with specific topics.

Usage:
    python3 social_calendar.py --days 30 --pillars educational,story,social_proof,product
    python3 social_calendar.py --days 14 --platforms linkedin,x,instagram
"""

import sys
import json
import argparse
from datetime import date, timedelta


PILLARS = {
    "educational": {
        "purpose": "Teach the audience, build trust, earn authority.",
        "formats": {
            "linkedin": "Long-form breakdown with framework",
            "x": "Tactical thread (5–10 tweets)",
            "instagram": "Carousel with 7–10 slides",
            "tiktok": "60s explainer with b-roll",
            "youtube_shorts": "30s quick tip",
            "threads": "Conversational how-to",
        },
    },
    "story": {
        "purpose": "Humanize the brand, build emotional connection.",
        "formats": {
            "linkedin": "Personal narrative post",
            "x": "Story thread",
            "instagram": "Reel with voiceover + on-screen text",
            "tiktok": "Talking-head narrative",
            "youtube_shorts": "Vertical story snippet",
            "threads": "Personal anecdote",
        },
    },
    "social_proof": {
        "purpose": "Credibility via customer outcomes.",
        "formats": {
            "linkedin": "Customer case study",
            "x": "Testimonial + screenshot",
            "instagram": "Before/after carousel",
            "tiktok": "Customer walkthrough",
            "youtube_shorts": "30s result showcase",
            "threads": "Quick win highlight",
        },
    },
    "behind_the_scenes": {
        "purpose": "Show process, team, craft.",
        "formats": {
            "linkedin": "Process breakdown",
            "x": "BTS thread",
            "instagram": "Reel + carousel combo",
            "tiktok": "Day in the life",
            "youtube_shorts": "Office/work snippet",
            "threads": "Live update",
        },
    },
    "tactical": {
        "purpose": "Immediate-value tips audience can apply today.",
        "formats": {
            "linkedin": "Numbered list with examples",
            "x": "Tips thread",
            "instagram": "Single image with value",
            "tiktok": "Rapid tips format",
            "youtube_shorts": "One tip under 30s",
            "threads": "Quick tactic",
        },
    },
    "contrarian": {
        "purpose": "Challenge common beliefs, earn attention.",
        "formats": {
            "linkedin": "Hot take with reasoning",
            "x": "Contrarian tweet + thread",
            "instagram": "Text post / quote card",
            "tiktok": "Opinion video",
            "youtube_shorts": "Bold statement + proof",
            "threads": "Spicy take",
        },
    },
    "product": {
        "purpose": "Direct promotion — use sparingly (20% max).",
        "formats": {
            "linkedin": "Feature announcement",
            "x": "Product update",
            "instagram": "Product reel",
            "tiktok": "Demo video",
            "youtube_shorts": "Feature highlight",
            "threads": "Update note",
        },
    },
    "entertainment": {
        "purpose": "Pure reach — memes, humor, pattern breaks (if on-brand).",
        "formats": {
            "linkedin": "Skip (rarely on-brand for LinkedIn)",
            "x": "Joke / meme",
            "instagram": "Meme post or reel",
            "tiktok": "Trend participation",
            "youtube_shorts": "Short humorous clip",
            "threads": "Witty observation",
        },
    },
}

DEFAULT_PILLARS = ["educational", "story", "social_proof", "tactical", "product"]
DEFAULT_PLATFORMS = ["linkedin", "x", "instagram", "tiktok"]


def build_calendar(days, pillars, platforms, start=None):
    if start is None:
        start = date.today()
    calendar = []
    for i in range(days):
        day = start + timedelta(days=i)
        pillar = pillars[i % len(pillars)]
        platform = platforms[i % len(platforms)]
        calendar.append({
            "day": i + 1,
            "date": day.isoformat(),
            "day_of_week": day.strftime("%A"),
            "pillar": pillar,
            "pillar_purpose": PILLARS.get(pillar, {}).get("purpose", ""),
            "platform": platform,
            "format": PILLARS.get(pillar, {}).get("formats", {}).get(platform, ""),
            "topic": "",  # to be filled by the model
            "hook": "",
            "status": "draft",
        })
    return calendar


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--pillars", type=str, default=",".join(DEFAULT_PILLARS),
                    help="comma-separated pillar names")
    ap.add_argument("--platforms", type=str, default=",".join(DEFAULT_PLATFORMS),
                    help="comma-separated platform names")
    ap.add_argument("--list-pillars", action="store_true")
    args = ap.parse_args()

    if args.list_pillars:
        print(json.dumps({k: v["purpose"] for k, v in PILLARS.items()}, indent=2))
        return

    pillars = [p.strip() for p in args.pillars.split(",") if p.strip()]
    platforms = [p.strip() for p in args.platforms.split(",") if p.strip()]

    unknown = [p for p in pillars if p not in PILLARS]
    if unknown:
        print(json.dumps({
            "error": f"Unknown pillars: {unknown}",
            "available": list(PILLARS.keys()),
        }, indent=2))
        sys.exit(1)

    calendar = build_calendar(args.days, pillars, platforms)
    print(json.dumps({
        "days": args.days,
        "pillars": pillars,
        "platforms": platforms,
        "calendar": calendar,
    }, indent=2))


if __name__ == "__main__":
    main()
