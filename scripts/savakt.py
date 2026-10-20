"""Ikdienas vākšanas skripts. Katrai kategorijai un sadaļai apiet visas lapas, saglabā sludinājumus datubāzē un ieraksta vākšanas dienasgrāmatā.
$env:PYTHONPATH="src"; python scripts/savakt.py
"""
from datetime import date
from pathlib import Path
from sludinajumi.collector.crawler import crawl_section
from sludinajumi.config.categories import IPHONE, AUTO
from sludinajumi.storage.db import connect, save_listings, save_crawl_run

today = date.today().isoformat()
Path("data").mkdir(exist_ok=True) # izveido mapi data, ja tās nav; SQLite pats mapi neizveido
conn = connect("data/sludinajumi.db")

for profils in [IPHONE, AUTO]:
    for adrese in profils.entry_urls:
        sadala = adrese.split("/")[-2] # ".../apple/" -> "apple";       [-2], jo pēc pēdējās "/" ir tukšs teksts
        rez = crawl_section(adrese, profils)
        jauni, atkartoti = save_listings(conn, category=profils.key, section=sadala, listings=rez.listings, seen_date=today)
        save_crawl_run(conn, run_date=today, category=profils.key, section=sadala, pages=rez.pages, listings=len(rez.listings), stop_reason=rez.stop_reason)
        print(f"{sadala}: {rez.pages} lapas, {len(rez.listings)} sludinājumi, {jauni} jauni, {atkartoti} atkārtoti, {rez.stop_reason}")

conn.close()