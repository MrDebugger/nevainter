import logging
import time
import json
from pathlib import Path
from typing import List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm

from src.config import OUTPUT_DIR
from src.list_scraper import ExhibitorListScraper
from src.detail_scraper import ExhibitorDetailScraper
from src.excel_exporter import ExcelExporter
from src.models import Exhibitor

logger = logging.getLogger(__name__)


class NevaInterScraper:
    def __init__(self, max_workers: int = 10):
        self.list_scraper = ExhibitorListScraper()
        self.detail_scraper = ExhibitorDetailScraper()
        self.exporter = ExcelExporter()
        self.max_workers = max_workers
        self.cache_file = OUTPUT_DIR / 'exhibitors_cache.json'

    def save_cache(self, exhibitors: List[Exhibitor]):
        """Save exhibitors to cache file"""
        try:
            cache_data = [
                {
                    **ex.to_dict(),
                    'detail_url': ex.detail_url
                }
                for ex in exhibitors
            ]
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            logger.info(f"Saved {len(exhibitors)} exhibitors to cache")
        except Exception as e:
            logger.error(f"Failed to save cache: {e}")

    def load_cache(self) -> Optional[List[Exhibitor]]:
        """Load exhibitors from cache file"""
        if not self.cache_file.exists():
            return None

        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)

            exhibitors = []
            for item in cache_data:
                ex = Exhibitor(
                    name=item.get('Name', ''),
                    logo=item.get('Logo', ''),
                    stand=item.get('Stand', ''),
                    heading=item.get('Heading', '').split(', ') if item.get('Heading') else [],
                    address=item.get('Address', ''),
                    email=item.get('Email', ''),
                    phone=item.get('Phone', ''),
                    website=item.get('Website', ''),
                    description=item.get('Description', ''),
                    detail_url=item.get('detail_url', '')
                )
                exhibitors.append(ex)

            logger.info(f"Loaded {len(exhibitors)} exhibitors from cache")
            return exhibitors
        except Exception as e:
            logger.error(f"Failed to load cache: {e}")
            return None

    def _scrape_single_exhibitor(self, url: str, name: str) -> Tuple[Optional[Exhibitor], Optional[Tuple[str, str]]]:
        """Scrape a single exhibitor detail page - creates its own scraper instance"""
        try:
            # Create a new scraper instance for thread safety
            scraper = ExhibitorDetailScraper()
            exhibitor = scraper.scrape_exhibitor_detail(url, name)
            if exhibitor:
                return exhibitor, None
            else:
                return None, (url, name)
        except Exception as e:
            logger.error(f"Failed to scrape {url}: {e}")
            return None, (url, name)

    def scrape_all(self, use_cache: bool = False) -> List[Exhibitor]:
        """Main method to scrape all exhibitors using threading"""
        if use_cache:
            cached_exhibitors = self.load_cache()
            if cached_exhibitors:
                return cached_exhibitors

        exhibitor_urls = self.list_scraper.scrape_all_exhibitors()

        if not exhibitor_urls:
            logger.error("No exhibitor URLs found")
            return []

        logger.info(f"Found {len(exhibitor_urls)} exhibitors to scrape")
        logger.info(f"Using {self.max_workers} threads for parallel scraping")

        exhibitors = []
        failed_urls = []

        # Use ThreadPoolExecutor for parallel scraping
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            futures = {
                executor.submit(self._scrape_single_exhibitor, url, name): (url, name)
                for url, name in exhibitor_urls
            }

            # Process results with progress bar
            for future in tqdm(as_completed(futures), total=len(futures), desc="Scraping exhibitor details"):
                exhibitor, failed = future.result()
                if exhibitor:
                    exhibitors.append(exhibitor)
                if failed:
                    failed_urls.append(failed)

        logger.info(f"Successfully scraped {len(exhibitors)} exhibitors")
        if failed_urls:
            logger.warning(f"Failed to scrape {len(failed_urls)} exhibitors")

        if exhibitors:
            self.save_cache(exhibitors)

        return exhibitors

    def run(self, use_cache: bool = False):
        """Run the complete scraping and export process"""
        logger.info("Starting Neva Inter exhibitor scraper...")

        try:
            exhibitors = self.scrape_all(use_cache=use_cache)

            if not exhibitors:
                logger.error("No exhibitors scraped")
                return

            excel_path = self.exporter.export_to_excel(exhibitors)
            csv_path = self.exporter.export_to_csv(exhibitors)

            print(f"\n✅ Scraping completed successfully!")
            print(f"📊 Total exhibitors: {len(exhibitors)}")
            print(f"📁 Excel file: {excel_path}")
            print(f"📁 CSV backup: {csv_path}")
            print(f"📁 Cache file: {self.cache_file}")

        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            raise


def main():
    """Entry point for the scraper"""
    import argparse

    parser = argparse.ArgumentParser(description='Scrape exhibitor data from nevainter.com')
    parser.add_argument('--use-cache', action='store_true', help='Use cached data if available')
    parser.add_argument('--max-workers', type=int, default=10, help='Maximum concurrent threads for scraping (default: 10)')

    args = parser.parse_args()

    scraper = NevaInterScraper(
        max_workers=args.max_workers
    )

    scraper.run(use_cache=args.use_cache)


if __name__ == '__main__':
    main()