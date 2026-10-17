"""SQLite datubāze. Tabula listings (katrs sludinājums vienreiz, ar first_seen un last_seen) 
un crawl_runs (vākšanas dienasgrāmata)."""

import sqlite3

def connect(path):
    """Atver vai izveido datubāzi un izveido abas tabulas, ja to vēl nav."""
    conn = sqlite3.connect(path)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS listings (
            ad_id INTEGER PRIMARY KEY,
            category TEXT, 
            section TEXT,
            url TEXT, 
            title TEXT, 
            region TEXT, 
            model TEXT, 
            year TEXT, 
            engine TEXT, 
            mileage TEXT, 
            price TEXT, 
            memory_gb TEXT, 
            condition TEXT, 
            first_seen TEXT, 
            last_seen TEXT
            )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS crawl_runs (
            id INTEGER PRIMARY KEY,
            run_date TEXT,
            category TEXT,
            section TEXT,
            stop_reason TEXT,
            pages INTEGER,
            listings INTEGER
            )
    """)

    conn.commit()
    return conn


def save_listings(conn, category, section, listings, seen_date):
    """Saglabā sludinājumus. Jaunus pievieno, zināmiem atjauno last_seen. Atgriež (jauni, atkārtoti)."""
    jauni = 0
    atkartoti = 0
    for s in listings:
        if not conn.execute("SELECT 1 FROM listings where ad_id = ?", (s.ad_id,)).fetchone(): # (s.ad_id,) ar komatu ir tuple. Bez komata tas ir tikai skaitlis.
            conn.execute(
                """INSERT INTO listings (
                       ad_id, category, section, url, title, region,
                       model, year, engine, mileage, price, memory_gb, condition,
                       first_seen, last_seen)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (s.ad_id, category, section, s.url, s.title, s.region,
                 s.fields.get("model"), s.fields.get("year"), s.fields.get("engine"),  # ja lauka nav (piem. iPhone nav gada lauks), atdod None, datubāzē NULL.
                 s.fields.get("mileage"), s.fields.get("price"), s.fields.get("memory_gb"),
                 s.fields.get("condition"),
                 seen_date, seen_date),
            )
            jauni += 1
        else:
            conn.execute(
                """UPDATE listings SET last_seen = ? WHERE ad_id = ?""",
                (seen_date, s.ad_id)
            )
            atkartoti += 1
    conn.commit()
    return jauni, atkartoti


def save_crawl_run(conn, run_date, category, section, pages, listings, stop_reason):
    """Ieraksta vienu vākšanas reizi dienasgrāmatā crawl_runs."""
    conn.execute(
        """INSERT INTO crawl_runs (
                run_date, category, section, pages, listings, stop_reason)
            VALUES (?, ?, ?, ?, ?, ?)""",
        (run_date, category, section, pages, listings, stop_reason)
    )
    conn.commit()