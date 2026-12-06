"""Competitor Ad & Pricing Scraper.

Fetches a webpage, cleans visible text with BeautifulSoup, and uses Gemini
(gemini-3.5-flash-lite) with Pydantic structured outputs to extract pricing and
promotional details into results.json.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

DEFAULT_URL = "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
OUTPUT_FILE = Path(__file__).parent / "results.json"
MODEL_NAME = "gemini-3.5-flash-lite"

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


class CompetitorInfo(BaseModel):
    """Structured schema for competitor pricing and ad copy extraction."""

    competitor_name: str = Field(
        description="Name of the competitor, brand, or website."
    )
    product_or_plan_name: str = Field(
        description="Name of the main product, service, or pricing plan."
    )
    price: str = Field(
        description="Displayed price including currency symbol (e.g., '$29/mo', '£51.77')."
    )
    billing_cycle: Optional[str] = Field(
        default=None,
        description="Billing cycle or purchase type (e.g., 'monthly', 'annual', 'one-time').",
    )
    promotional_banner_or_ad_copy: Optional[str] = Field(
        default=None,
        description="Promotional banner text, tagline, discount callout, or ad copy on the page.",
    )
    key_features: list[str] = Field(
        default_factory=list,
        description="List of key features, specifications, or product highlights.",
    )


def fetch_webpage(url: str, timeout: int = 15) -> str:
    """Download raw HTML from the target URL using a standard browser User-Agent."""
    response = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
    response.raise_for_status()
    # Ensure proper decoding when servers omit charset in headers.
    if response.encoding is None or response.encoding.lower() == "iso-8859-1":
        response.encoding = response.apparent_encoding or "utf-8"
    return response.text


def clean_visible_text(html: str, max_chars: int = 20000) -> str:
    """Strip non-visible elements and normalize whitespace from HTML."""
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript", "svg", "iframe", "template"]):
        tag.decompose()

    raw_text = soup.get_text(separator="\n")
    lines = [line.strip() for line in raw_text.splitlines()]
    non_empty_lines = [line for line in lines if line]
    cleaned = "\n".join(non_empty_lines)

    if len(cleaned) > max_chars:
        return cleaned[:max_chars] + "\n...[truncated]"
    return cleaned


def extract_competitor_info(
    page_text: str, url: str, api_key: str
) -> CompetitorInfo:
    """Send cleaned webpage text to Gemini and return structured output."""
    client = genai.Client(api_key=api_key)

    prompt = (
        "Analyze the following webpage text and extract the competitor, pricing, "
        "promotional copy, and key features. If a field such as billing_cycle or "
        "promotional_banner_or_ad_copy is not explicitly present, infer a concise "
        "one-time/unspecified value or return null.\n\n"
        f"Source URL: {url}\n\n"
        f"Webpage Text:\n{page_text}"
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=CompetitorInfo,
            temperature=0.1,
        ),
    )

    if response.parsed is not None:
        return response.parsed
    if response.text:
        return CompetitorInfo.model_validate_json(response.text)
    raise ValueError("Gemini returned an empty response.")


def load_results_history(output_path: Path = OUTPUT_FILE) -> list[dict]:
    """Load saved scrape results from JSON, normalizing single objects into a list."""
    if not output_path.exists():
        return []

    try:
        raw = output_path.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        parsed = json.loads(raw)
    except (OSError, json.JSONDecodeError):
        return []

    if isinstance(parsed, dict):
        return [parsed]
    if isinstance(parsed, list):
        return [item for item in parsed if isinstance(item, dict)]
    return []


def save_results(
    data: CompetitorInfo,
    output_path: Path = OUTPUT_FILE,
    source_url: Optional[str] = None,
) -> dict:
    """Prepend extracted CompetitorInfo to the JSON history in results.json."""
    entry = data.model_dump()
    if source_url:
        entry["source_url"] = source_url
    entry["scraped_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    history = load_results_history(output_path)
    updated_history = [entry, *history]

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(updated_history, file, indent=2, ensure_ascii=False)
        file.write("\n")

    return entry


def print_summary(data: CompetitorInfo, url: str, output_path: Path) -> None:
    """Print a clean, human-readable summary of extracted details."""
    separator = "=" * 60
    print(f"\n{separator}")
    print("Competitor Ad & Pricing Scraper - Summary")
    print(separator)
    print(f"Source URL            : {url}")
    print(f"Competitor Name       : {data.competitor_name}")
    print(f"Product / Plan        : {data.product_or_plan_name}")
    print(f"Price                 : {data.price}")
    print(f"Billing Cycle         : {data.billing_cycle or 'N/A'}")
    print(f"Promo / Ad Copy       : {data.promotional_banner_or_ad_copy or 'N/A'}")
    print("Key Features          :")
    if data.key_features:
        for idx, feature in enumerate(data.key_features, start=1):
            print(f"  {idx}. {feature}")
    else:
        print("  (none extracted)")
    print(separator)
    print(f"Saved JSON output to  : {output_path}\n")


def parse_args() -> argparse.Namespace:
    """Parse optional CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Scrape a competitor/product page and extract pricing with Gemini."
    )
    parser.add_argument(
        "url",
        nargs="?",
        default=DEFAULT_URL,
        help=f"Target webpage URL (default: {DEFAULT_URL})",
    )
    return parser.parse_args()


def main() -> int:
    load_dotenv()
    args = parse_args()

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print(
            "Error: GEMINI_API_KEY is not set.\n"
            "Copy .env.example to .env (or set GEMINI_API_KEY in your environment) "
            "and try again.",
            file=sys.stderr,
        )
        return 1

    print(f"Fetching webpage: {args.url}")
    try:
        html = fetch_webpage(args.url)
    except requests.RequestException as exc:
        print(f"Error fetching webpage: {exc}", file=sys.stderr)
        return 1

    cleaned_text = clean_visible_text(html)
    if not cleaned_text:
        print("Error: No visible text could be extracted from the page.", file=sys.stderr)
        return 1

    print(f"Extracted {len(cleaned_text)} characters of visible text. Calling {MODEL_NAME}...")
    try:
        result = extract_competitor_info(cleaned_text, args.url, api_key)
    except Exception as exc:
        print(f"Error extracting data with Gemini: {exc}", file=sys.stderr)
        return 1

    save_results(result, OUTPUT_FILE, source_url=args.url)
    print_summary(result, args.url, OUTPUT_FILE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
