"""Vienreizēja vecās datubāzes pārnešana uz jauno struktūru ar 6 tabulām."""

from pathlib import Path
from sludinajumi.config.categories import IPHONE, AUTO
from sludinajumi.storage import db
import sqlite3


def migrate(old_path, new_path):
    """Pārnes visus sludinājumus un vākšanas reizes no old_path uz jaunu failu new_path. Vecais fails netiek mainīts. Atgriež (sludinājumi, vākšanas reizes)."""
    if Path(new_path).exists():
        raise FileExistsError("Fails jau ir") # lai migrāciju nevarētu nejauši palaist divreiz un sajaukt datus

    vecais = sqlite3.connect(old_path)
    jaunais = db.connect(new_path)
    id_vardnica = {}

    for profils in [IPHONE, AUTO]:
        for adrese in profils.entry_urls:
            sadala = adrese.split("/")[-2]
            id_vardnica[(profils.key, sadala)] = db.add_section(conn=jaunais, category_key=profils.key, category_title=profils.title, name=sadala, url=adrese)

    rindas = vecais.execute("""SELECT ad_id, category, section, url, title, region, model, year, engine, mileage, price, memory_gb, condition, first_seen, last_seen FROM listings""").fetchall()
    for (ad_id, category, section, url, title, region, model, year, engine,
    mileage, price, memory_gb, condition, first_seen, last_seen) in rindas:
        section_id = id_vardnica[(category, section)]
        jaunais.execute(
            """INSERT INTO listings (  
            ad_id, section_id, url, title, region, price, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (ad_id, section_id, url, title, region, price, first_seen, last_seen), # datumi no vecās rindas, nevis šodiena, tāpēc šeit neizmanto save_listings
        )
        if category == "auto": # specifiskas detaļas tikai pēc listings rindas, jo ad_id rāda uz listings
            jaunais.execute(
                """INSERT INTO car_details (
                    ad_id, model, year, engine, mileage)
                    VALUES (?, ?, ?, ?, ?)""",
                    (ad_id, model, year, engine, mileage)        
            )
        elif category == "iphone":
            jaunais.execute("""INSERT INTO phone_details (
                    ad_id, model, memory_gb, condition)
                    VALUES (?, ?, ?, ?)""",
                    (ad_id, model, memory_gb, condition)        
            )

    vaksanas = vecais.execute("""SELECT run_date, category, section, pages, listings, stop_reason FROM crawl_runs ORDER BY id""").fetchall()
    for (run_date, category, section, pages, listings, stop_reason) in vaksanas:
        section_id = id_vardnica[(category, section)]
        db.save_crawl_run(jaunais, run_date, section_id, pages, listings, stop_reason)

    jaunais.commit()
    vecais.close()
    jaunais.close()
    return len(rindas), len(vaksanas)