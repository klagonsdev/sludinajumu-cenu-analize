"""Lapu apiešana: sākot no vienas adreses, ielādē lapu pēc lapas, līdz saraksts beidzas.
Šis modulis tikai ved procesu (ielādēt -> nolasīt -> iet tālāk). Pašu ielādi dara fetcher.py, lapas nolasīšanu ss_list_parser.py.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from sludinajumi.collector.fetcher import fetch_page
from sludinajumi.collector.ss_list_parser import parse_list_page
from sludinajumi.config.categories import CategoryProfile

PAUSE_S = 2  # sekundes starp diviem pieprasījumiem
MAX_PAGES = 300  # robeža (garākajam sarakstam ~100 lapu)


@dataclass(frozen=True)
class CrawlResult:
    """Vienas sadaļas vākšanas rezultāts ar sludinājumiem, lapu skaitu un beigu iemeslu."""
    listings: tuple  # visi RawListing no visām nolasītajām lapām, tādā secībā, kādā bija
    pages: int  # cik lapas veiksmīgi ielādētas un nolasītas
    stop_reason: str  # "done" | "blocked" | "error" | "max_pages"
    skipped_rows: int = 0  # visu lapu ListPage.skipped_rows summa


def crawl_section(
    start_url: str,
    profile: CategoryProfile,
    pause_s: float = PAUSE_S,
    max_pages: int = MAX_PAGES,
    fetch=None,
) -> CrawlResult:
    """Apiet sludinājumu lapas no pirmās līdz pēdējai.
    stop_reason skaidrojumi:
        "done"      nākamās lapas nav (next_url ir None)
        "blocked"   ss.lv atbildēja 403 vai 429
        "error"     cita ielādes kļūda (404, 500, nav interneta) vai lapas nolasīšana met ValueError
        "max_pages" sasniegts max_pages, bet ir vēl lapas
        "fetch"     šis nav dots pēc noklusējuma, tiek izmantots testiem
    """

    if fetch is None:
        fetch = fetch_page
    
    url = start_url
    sludinajumi =[]
    lapas = 0
    izlaistas_rindas = 0

    while True:
        statuss, html = fetch(url)
        if statuss != 200:
            if statuss == 403 or statuss == 429:
                return CrawlResult(listings=tuple(sludinajumi), pages=lapas, stop_reason="blocked", skipped_rows=izlaistas_rindas)
            else:
                return CrawlResult(listings=tuple(sludinajumi), pages=lapas, stop_reason="error", skipped_rows=izlaistas_rindas)
        try:
            page = parse_list_page(html, profile)
        except ValueError:
            return CrawlResult(listings=tuple(sludinajumi), pages=lapas, stop_reason="error", skipped_rows=izlaistas_rindas)
        
        sludinajumi.extend(page.listings)
        lapas += 1
        izlaistas_rindas+=page.skipped_rows

        if page.next_url is None:
            return CrawlResult(
                listings=tuple(sludinajumi),
                pages=lapas,
                stop_reason="done",
                skipped_rows=izlaistas_rindas
            )
        if lapas >= max_pages:
            return CrawlResult(listings=tuple(sludinajumi), pages=lapas, stop_reason="max_pages", skipped_rows=izlaistas_rindas)
        else:
            time.sleep(pause_s)
            url = page.next_url