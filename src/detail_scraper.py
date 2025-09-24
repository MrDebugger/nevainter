import logging
import time
import re
from typing import Optional
from bs4 import BeautifulSoup
import requests

from src.config import REQUEST_TIMEOUT, RETRY_COUNT, RETRY_DELAY, BASE_URL
from src.models import Exhibitor

logger = logging.getLogger(__name__)


class ExhibitorDetailScraper:
    # Field mapping configuration
    FIELD_MAPPINGS = {
        'stand': ['stand', 'стенд'],
        'heading': ['heading', 'рубрика'],
        'address': ['address', 'адрес'],
        'email': ['e-mail', 'email'],
        'phone': ['telephone', 'phone', 'телефон'],
        'website': ['website', 'сайт', 'site']
    }

    def __init__(self):
        # Headers for detail page requests
        self.headers = {
            'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'accept-language': 'en-US,en;q=0.9',
            'cache-control': 'no-cache',
            'pragma': 'no-cache',
            'priority': 'u=0, i',
            'referer': 'https://www.nevainter.com/for_exhibitor/exhibitor_list/',
            'sec-ch-ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'sec-fetch-dest': 'document',
            'sec-fetch-mode': 'navigate',
            'sec-fetch-site': 'same-origin',
            'sec-fetch-user': '?1',
            'upgrade-insecure-requests': '1',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
        }

    def _make_request(self, url: str) -> str:
        """Make a request to the detail page with retry logic - no session"""
        for attempt in range(RETRY_COUNT):
            try:
                # Make individual request without session
                response = requests.get(
                    url,
                    headers=self.headers,
                    timeout=REQUEST_TIMEOUT
                )
                response.raise_for_status()
                return response.text
            except requests.RequestException as e:
                logger.warning(f"Request failed for {url} (attempt {attempt + 1}/{RETRY_COUNT}): {e}")
                if attempt < RETRY_COUNT - 1:
                    time.sleep(RETRY_DELAY)
                else:
                    raise

    def _clean_text(self, text: str) -> str:
        """Clean extracted text by removing extra whitespace and font tags"""
        if not text:
            return ""
        text = re.sub(r'<font[^>]*>|</font>', '', text)
        text = ' '.join(text.split())
        return text.strip()

    def _extract_logo(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract logo URL from the detail page"""
        logo_field = soup.find('div', class_='logoField')
        if logo_field:
            img = logo_field.find('img')
            if img and img.get('src'):
                logo_url = img['src']
                if not logo_url.startswith('http'):
                    logo_url = BASE_URL + logo_url
                if 'nologo' not in logo_url.lower():
                    return logo_url
        return None

    def _extract_name(self, soup: BeautifulSoup) -> str:
        """Extract exhibitor name"""
        name_elem = soup.find('h1', class_='exName')
        if name_elem:
            return self._clean_text(name_elem.get_text())
        return ""

    def _find_field_by_title(self, soup: BeautifulSoup, title_keywords: list):
        """Find a field element by matching title keywords"""
        for item in soup.find_all('div', class_='exItem'):
            title = item.find('div', class_='exTitle')
            if title:
                title_content = self._clean_text(title.get_text()).lower()
                for keyword in title_keywords:
                    if keyword.lower() in title_content:
                        return item.find('div', class_='exText')
        return None

    def _extract_field_value(self, soup: BeautifulSoup, title_keywords: list) -> Optional[str]:
        """Extract a field value by its title keywords"""
        value_elem = self._find_field_by_title(soup, title_keywords)
        return self._clean_text(value_elem.get_text()) if value_elem else None

    def _extract_phone(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract phone numbers - handles multiple phones"""
        value_elem = self._find_field_by_title(soup, self.FIELD_MAPPINGS['phone'])
        if value_elem:
            phones = []
            for span in value_elem.find_all('span'):
                phone_text = self._clean_text(span.get_text())
                if phone_text:
                    phones.append(phone_text)
            return ', '.join(phones) if phones else self._clean_text(value_elem.get_text())
        return None

    def _extract_headings(self, soup: BeautifulSoup) -> list:
        """Extract all heading/rubric categories"""
        headings = []
        value_elem = self._find_field_by_title(soup, self.FIELD_MAPPINGS['heading'])
        if value_elem:
            for link in value_elem.find_all('a'):
                heading_text = self._clean_text(link.get_text())
                if heading_text:
                    headings.append(heading_text)
        return headings

    def _extract_email(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract email address"""
        value_elem = self._find_field_by_title(soup, self.FIELD_MAPPINGS['email'])
        if value_elem:
            email_link = value_elem.find('a', href=lambda x: x and x.startswith('mailto:'))
            if email_link:
                return email_link.get_text(strip=True)
        return None

    def _extract_website(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract website URL"""
        value_elem = self._find_field_by_title(soup, self.FIELD_MAPPINGS['website'])
        if value_elem:
            website_link = value_elem.find('a', target='_blank')
            if website_link:
                return website_link.get_text(strip=True)
        return None

    def _extract_description(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract exhibitor description if available"""
        # Try to find description in multiple possible locations
        desc_elem = soup.find('div', class_='exDescription')
        if desc_elem:
            return self._clean_text(desc_elem.get_text())

        # Also check for exBlockDesc
        desc_elem = soup.find('div', class_='exBlockDesc')
        if desc_elem:
            return self._clean_text(desc_elem.get_text())

        return None

    def scrape_exhibitor_detail(self, url: str, name: str = "") -> Optional[Exhibitor]:
        """Scrape exhibitor details from a detail page"""
        try:
            html = self._make_request(url)
            soup = BeautifulSoup(html, 'lxml')

            ex_block = soup.find('div', class_='exBlockData')
            if not ex_block:
                logger.warning(f"No exhibitor data block found for {url}")
                return None

            exhibitor = Exhibitor(
                name=self._extract_name(ex_block) or name,
                logo=self._extract_logo(ex_block),
                stand=self._extract_field_value(ex_block, self.FIELD_MAPPINGS['stand']),
                heading=self._extract_headings(ex_block),
                address=self._extract_field_value(ex_block, self.FIELD_MAPPINGS['address']),
                email=self._extract_email(ex_block),
                phone=self._extract_phone(ex_block),
                website=self._extract_website(ex_block),
                description=self._extract_description(soup),
                detail_url=url
            )

            return exhibitor

        except Exception as e:
            logger.error(f"Failed to scrape details from {url}: {e}")
            return None