# NevaInter Exhibitor Scraper

A modular Python scraper for extracting exhibitor information from nevainter.com and exporting it to Excel.

## Features

- Scrapes exhibitor listings and detail pages
- Exports data to Excel with proper formatting
- Includes CSV backup
- Caching mechanism to avoid re-scraping
- Configurable delays and retry logic
- Comprehensive logging

## Installation

```bash
pip install -r requirements.txt
```

## Usage

Basic usage:
```bash
python main.py
```

Use cached data (if available):
```bash
python main.py --use-cache
```

Adjust delay between requests:
```bash
python main.py --delay 1.0
```

## Output

The scraper generates:
- **Excel file**: `output/List of exhibitors 2025.xlsx`
- **CSV backup**: `output/List of exhibitors 2025.csv`
- **Cache file**: `output/exhibitors_cache.json`
- **Log file**: `output/scraper.log`

## Data Fields

Each exhibitor record contains:
- Name
- Logo URL
- Stand number
- Heading/Categories
- Address
- Email
- Phone
- Website
- Description

## Project Structure

```
nevainter/
├── main.py                 # Entry point
├── requirements.txt        # Dependencies
├── src/
│   ├── __init__.py
│   ├── config.py          # Configuration settings
│   ├── models.py          # Data models
│   ├── list_scraper.py    # List page scraper
│   ├── detail_scraper.py  # Detail page scraper
│   └── excel_exporter.py  # Excel export functionality
└── output/                # Output directory (created automatically)
```