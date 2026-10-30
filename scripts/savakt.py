"""Ikdienas vākšanas skripts. Katrai kategorijai un sadaļai apiet visas lapas, saglabā sludinājumus datubāzē,
ieraksta vākšanas dienasgrāmatā un beigās apstrādā visus sludinājumus un atrod pārpublicētos.
$env:PYTHONPATH="src"; python scripts/savakt.py
"""
from datetime import date
from pathlib import Path
from sludinajumi.collector.crawler import crawl_section
from sludinajumi.config.categories import IPHONE, AUTO
from sludinajumi.storage.db import connect, save_listings, save_crawl_run, add_section
from sludinajumi.processing.clean import process
from sludinajumi.analysis.reposts import find_reposts

today = date.today().isoformat()
Path("data").mkdir(exist_ok=True) # izveido mapi data, ja tās nav; SQLite pats mapi neizveido
conn = connect("data/sludinajumi.db")

for profils in [IPHONE, AUTO]:
    for adrese in profils.entry_urls:
        sadala = adrese.split("/")[-2] # ".../apple/" -> "apple";       [-2], jo pēc pēdējās "/" ir tukšs teksts
        section_id = add_section(conn=conn, category_key=profils.key, category_title=profils.title, name=sadala, url=adrese)
        rez = crawl_section(adrese, profils)
        jauni, atkartoti = save_listings(conn, section_id=section_id, listings=rez.listings, seen_date=today)
        save_crawl_run(conn, run_date=today, section_id=section_id, pages=rez.pages, listing_count=len(rez.listings), stop_reason=rez.stop_reason)
        print(f"{sadala}: {rez.pages} lapas, {len(rez.listings)} sludinājumi, {jauni} jauni, {atkartoti} atkārtoti, {rez.stop_reason}")

kopa, izslegti = process(conn)          # pēc vākšanas pārrēķina apstrādātās vērtības visiem sludinājumiem
reposts = find_reposts(conn)
print()
print(f"Apstrādāti kopā {kopa} sludinājumi no kuriem izslēgti ir {izslegti} sludinājumi. Tika atrasti {reposts} pārpublicēšanas pāri.")
conn.close()