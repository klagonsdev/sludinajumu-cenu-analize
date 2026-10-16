"""Tests ar ss.lv: apiet tikai 2 iPhone lapas (max_pages=2) un parāda, ko savāca.
Palaišana: $env:PYTHONPATH="src"; python scripts/vaksanas_tests.py
"""
from sludinajumi.collector.crawler import crawl_section
from sludinajumi.config.categories import IPHONE

result = crawl_section(IPHONE.entry_urls[0], IPHONE, max_pages = 2)
print(result.pages, len(result.listings), result.stop_reason, result.skipped_rows)
for listings in result.listings[:3]:
    print(listings)