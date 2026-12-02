"""
STEP 1 - SCRAPING
=================
What this script does (in simple words):
  1. Opens the first listing page of https://books.toscrape.com
  2. Reads every book card on the page (title, price, star rating, link).
  3. Opens each book's own page to read its category, UPC and stock text.
  4. Clicks "next" (follows the pagination link) until there are no more pages.
  5. Saves everything to data/raw/books_raw.csv

We are polite to the website:
  - We send a User-Agent header so the site knows who is visiting.
  - We wait about 0.5 seconds between requests.
  - If a request fails, we retry a few times before giving up.

Run it from the project root folder:
    python src/scrape.py

Note: the site has ~1,000 books, so the script makes ~1,050 requests.
With the 0.5 s delay, expect it to take roughly 10-15 minutes.
"""

import csv
import logging
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

# ----------------------------------------------------------------------
# Settings (change these here, not inside the functions)
# ----------------------------------------------------------------------
BASE_URL = "https://books.toscrape.com/"
START_URL = urljoin(BASE_URL, "catalogue/page-1.html")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (portfolio project; learning web scraping)"
}
DELAY_SECONDS = 0.5      # pause between requests
MAX_RETRIES = 3          # how many times to try a URL before giving up
TIMEOUT_SECONDS = 15     # how long to wait for the server to answer

# Paths are built from this file's location, so the script works
# no matter which folder you run it from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "books_raw.csv"
LOG_FILE = PROJECT_ROOT / "logs" / "scrape.log"

# Columns in the output CSV (in this order)
FIELDNAMES = [
    "title", "category", "price", "star_rating",
    "availability", "upc", "product_url",
]

# ----------------------------------------------------------------------
# Logging: messages go to the screen AND to logs/scrape.log
# ----------------------------------------------------------------------
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"),
              logging.StreamHandler()],
)
log = logging.getLogger(__name__)


def get_page(session, url):
    """Download one page and return it as a BeautifulSoup object.

    Retries up to MAX_RETRIES times. Returns None if every try fails,
    so one bad page does not crash the whole scrape.
    """
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = session.get(url, headers=HEADERS, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()          # raise an error for 404, 500, ...
            response.encoding = "utf-8"          # so "£" is read correctly
            time.sleep(DELAY_SECONDS)            # be polite
            return BeautifulSoup(response.text, "html.parser")
        except requests.RequestException as error:
            log.warning("Attempt %d/%d failed for %s: %s",
                        attempt, MAX_RETRIES, url, error)
            time.sleep(DELAY_SECONDS * attempt * 2)   # wait a bit longer each retry
    log.error("Giving up on %s", url)
    return None


def parse_listing_page(soup, page_url):
    """Read all book cards on one listing page.

    Returns a list of dicts with title, price, star_rating, product_url.
    """
    books = []
    for card in soup.select("article.product_pod"):
        link = card.select_one("h3 a")
        price = card.select_one("p.price_color")
        rating = card.select_one("p.star-rating")

        # The rating is stored as a CSS class, e.g. class="star-rating Three"
        rating_word = None
        if rating is not None:
            other_classes = [c for c in rating.get("class", []) if c != "star-rating"]
            rating_word = other_classes[0] if other_classes else None

        books.append({
            # The full title is in the "title" attribute (the visible text is shortened)
            "title": link.get("title") if link else None,
            "price": price.get_text(strip=True) if price else None,
            "star_rating": rating_word,
            # Links on the page are relative, so turn them into full URLs
            "product_url": urljoin(page_url, link.get("href")) if link else None,
        })
    return books


def parse_product_page(soup):
    """Read category, availability text and UPC from a single book page."""
    details = {"category": None, "availability": None, "upc": None}

    # Breadcrumb looks like: Home > Books > Poetry > Book title
    # so the category is the 3rd link (index 2).
    crumbs = soup.select("ul.breadcrumb li a")
    if len(crumbs) >= 3:
        details["category"] = crumbs[2].get_text(strip=True)

    # The "Product Information" table has rows like: UPC | a897fe39b1053632
    for row in soup.select("table.table-striped tr"):
        header = row.find("th")
        value = row.find("td")
        if not header or not value:
            continue
        key = header.get_text(strip=True)
        if key == "UPC":
            details["upc"] = value.get_text(strip=True)
        elif key == "Availability":
            details["availability"] = value.get_text(strip=True)

    return details


def find_next_page(soup, page_url):
    """Return the full URL of the next listing page, or None on the last page."""
    next_link = soup.select_one("li.next a")
    if next_link is None:
        return None
    return urljoin(page_url, next_link.get("href"))


def scrape_all_books():
    """Walk through every listing page (via pagination) and every book page."""
    all_books = []
    page_url = START_URL
    page_number = 0

    with requests.Session() as session:      # a Session re-uses the connection (faster)
        while page_url:
            page_number += 1
            log.info("Listing page %d: %s", page_number, page_url)

            listing_soup = get_page(session, page_url)
            if listing_soup is None:
                log.error("Could not load listing page %s. Stopping.", page_url)
                break

            books_on_page = parse_listing_page(listing_soup, page_url)

            # Visit each book's page to add category, stock text and UPC
            for book in books_on_page:
                product_soup = get_page(session, book["product_url"]) if book["product_url"] else None
                if product_soup is not None:
                    book.update(parse_product_page(product_soup))
                else:
                    # Keep the book; the missing fields are handled in clean.py
                    book.update({"category": None, "availability": None, "upc": None})
                all_books.append(book)

            log.info("  -> %d books on this page, %d in total so far",
                     len(books_on_page), len(all_books))

            page_url = find_next_page(listing_soup, page_url)

    log.info("Finished: %d listing pages visited", page_number)
    return all_books


def save_to_csv(books, path):
    """Write the list of book dicts to a CSV file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(books)


def main():
    start = time.time()
    books = scrape_all_books()
    save_to_csv(books, RAW_CSV)
    minutes = (time.time() - start) / 60
    log.info("Saved %s", RAW_CSV)
    print(f"\nTotal records collected: {len(books)}  (took {minutes:.1f} minutes)")


if __name__ == "__main__":
    main()
