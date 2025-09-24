import re
import logging
import time
from typing import List, Tuple
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from tqdm import tqdm
import requests

from src.config import LIST_API_URL, HEADERS, ITEMS_PER_PAGE, REQUEST_TIMEOUT, RETRY_COUNT, RETRY_DELAY, LIST_URL

logger = logging.getLogger(__name__)


class ExhibitorListScraper:
    def __init__(self):
        # Store headers for individual requests
        self.headers = HEADERS

    def _make_request(self, page: int) -> str:
        """Make a request to the API with retry logic - no session"""
        data = {
            'company': '',
            'rubric': '0',
            'country': '0',
            'char': '',
            'page': str(page),
            'action': 'submitFilter',
            'resType': 'list'
        }

        for attempt in range(RETRY_COUNT):
            try:
                # Make individual request without session
                response = requests.post(
                    LIST_API_URL,
                    headers=self.headers,
                    data=data,
                    timeout=REQUEST_TIMEOUT
                )
                response.raise_for_status()
                return response.text
            except requests.RequestException as e:
                logger.warning(f"Request failed (attempt {attempt + 1}/{RETRY_COUNT}): {e}")
                if attempt < RETRY_COUNT - 1:
                    time.sleep(RETRY_DELAY)
                else:
                    raise

    def _extract_total_items(self, html: str) -> int:
        """Extract total number of exhibitors from HTML"""
        soup = BeautifulSoup(html, 'lxml')
        all_items_div = soup.find('div', class_='allItems')

        if all_items_div:
            match = re.search(r'(\d+)', all_items_div.text)
            if match:
                return int(match.group(1))

        logger.warning("Could not extract total items count, defaulting to 0")
        return 0

    def _extract_exhibitor_urls(self, html: str) -> List[Tuple[str, str]]:
        """Extract exhibitor URLs and names from HTML page"""
        soup = BeautifulSoup(html, 'lxml')
        exhibitors = []

        body_table = soup.find('div', class_='body-table')
        if not body_table:
            logger.warning("No body-table found in HTML")
            return exhibitors

        for item in body_table.find_all('div', recursive=False):
            # Look for h2 tags that contain links
            h2_tag = item.find('h2')
            if h2_tag:
                link = h2_tag.find('a', href=True)
                if link:
                    url = link.get('href', '').strip()
                    name = link.text.strip()
                    url = urljoin(LIST_URL, url)

                    if name and url:
                        exhibitors.append((url, name))
                        logger.debug(f"Found exhibitor: {name} -> {url}")

        return exhibitors

    def scrape_all_exhibitors(self) -> List[Tuple[str, str]]:
        """Scrape all exhibitor URLs from all pages"""
        logger.info("Starting to scrape exhibitor list...")

        first_page_html = self._make_request(1)
        total_items = self._extract_total_items(first_page_html)
        total_pages = (total_items + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE

        logger.info(f"Total exhibitors: {total_items}, Total pages: {total_pages}")

        all_exhibitors = []

        for page in tqdm(range(1, total_pages + 1), desc="Scraping pages"):
            try:
                if page == 1:
                    html = first_page_html
                else:
                    html = self._make_request(page)

                exhibitors = self._extract_exhibitor_urls(html)
                all_exhibitors.extend(exhibitors)

                # logger.info(f"Page {page}: Found {len(exhibitors)} exhibitors")

                # if page < total_pages:
                #     time.sleep(0.5)

            except Exception as e:
                logger.error(f"Failed to scrape page {page}: {e}")
                continue

        logger.info(f"Total exhibitors collected: {len(all_exhibitors)}")
        return all_exhibitors