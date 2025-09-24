import logging
from pathlib import Path

BASE_URL = "https://www.nevainter.com"
LIST_API_URL = f"{BASE_URL}/local/components/decode/exhibitors.list/ajax.php"
LIST_URL = f"{BASE_URL}/for_exhibitor/exhibitor_list/"

HEADERS = {
    'accept': 'text/html, */*; q=0.01',
    'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
    'x-requested-with': 'XMLHttpRequest',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
}

ITEMS_PER_PAGE = 20
REQUEST_TIMEOUT = 30
RETRY_COUNT = 3
RETRY_DELAY = 2

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

EXCEL_FILENAME = "List of exhibitors 2025.xlsx"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(OUTPUT_DIR / 'scraper.log'),
        logging.StreamHandler()
    ]
)