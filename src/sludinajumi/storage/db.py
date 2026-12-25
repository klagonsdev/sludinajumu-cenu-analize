"""SQLite datubāze ar kategorijām, sadaļām, sludinājumiem, vākšanas dienasgrāmatu un pārpublicēšanas pāriem.
Kolonnās ar galotni _raw glabājas teksts no lapas, pārējās vērtības aprēķina processing/clean.py."""

import sqlite3

def connect(path):
    """Atver vai izveido datubāzi, ieslēdz ārējo atslēgu pārbaudi un izveido visas 7 tabulas, ja to vēl nav."""
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON") # SQLite REFERENCES pārbauda tikai, ja to ieslēdz katram savienojumam

    conn.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    key TEXT PRIMARY KEY,
                    title TEXT
                    )
            """)

    conn.execute("""
                CREATE TABLE IF NOT EXISTS sections (
                    id INTEGER PRIMARY KEY,
                    category_key TEXT REFERENCES categories(key),
                    url TEXT,
                    name TEXT
                    )
            """)

    conn.execute("""
                CREATE TABLE IF NOT EXISTS crawl_runs (
                    id INTEGER PRIMARY KEY,
                    section_id INTEGER REFERENCES sections(id),
                    run_date TEXT,
                    pages INTEGER,
                    stop_reason TEXT,
                    listing_count INTEGER
                    )
            """)

    conn.execute("""
                CREATE TABLE IF NOT EXISTS listings (
                    ad_id INTEGER PRIMARY KEY,
                    section_id INTEGER REFERENCES sections(id),
                    url TEXT,
                    title TEXT,
                    region TEXT,
                    price_raw TEXT,
                    first_seen TEXT,
                    last_seen TEXT,
                    price_eur INTEGER,
                    price_note TEXT,
                    exclude_reason TEXT
                    )
            """)

    conn.execute("""
                CREATE TABLE IF NOT EXISTS phone_details (
                    ad_id INTEGER PRIMARY KEY REFERENCES listings(ad_id),
                    model TEXT,
                    memory_raw TEXT,
                    condition_raw TEXT,
                    memory_gb INTEGER,
                    condition TEXT
                    )
            """)

    conn.execute("""
                CREATE TABLE IF NOT EXISTS car_details (
                    ad_id INTEGER PRIMARY KEY REFERENCES listings(ad_id),
                    model TEXT,
                    year_raw TEXT,
                    engine_raw TEXT,
                    mileage_raw TEXT,
                    year INTEGER,
                    engine_l REAL,
                    fuel TEXT,
                    mileage_km INTEGER
                    )
            """)

    conn.execute("""
                    CREATE TABLE IF NOT EXISTS reposts (
                        old_ad_id INTEGER PRIMARY KEY REFERENCES listings(ad_id),
                        new_ad_id INTEGER NOT NULL UNIQUE REFERENCES listings(ad_id),
                        similarity REAL
                        )
                """)                    # old_ad_id katram sludinājumam var būt tikai viens nākamais. new_ad_id katram sludinājumam var būt tikai viens iepriekšējais
    
    conn.commit()
    return conn

def add_section(conn, category_key, category_title, name, url):
    """Atrod sadaļu datubāzē vai pievieno to (un tās kategoriju), ja vēl nav. Atgriež sadaļas id."""
    conn.execute("INSERT OR IGNORE INTO categories (key, title) VALUES (?, ?)", (category_key, category_title)) # kategoriju pievieno tikai pirmajā reizē. ja key jau ir, OR IGNORE to izlaiž
    rinda = conn.execute("SELECT id FROM sections WHERE category_key = ? AND name = ?", (category_key, name)).fetchone() # vai šī sadaļa jau ir? fetchone() atdod (id,) vai None
    if rinda is not None:
        return rinda[0]

    kursors = conn.execute("INSERT INTO sections (category_key, name, url) VALUES (?, ?, ?)", (category_key, name, url))
    conn.commit()
    return kursors.lastrowid # id, ko SQLite tikko piešķīra jaunajai sadaļai

def save_listings(conn, section_id, listings, seen_date):
    """Saglabā sadaļas sludinājumus. Jaunus ieraksta listings un car_details vai phone_details tekstā (_raw kolonnās), zināmiem atjauno last_seen un price_raw. Atgriež (jauni, atkārtoti)."""

    category_key = conn.execute("SELECT category_key FROM sections WHERE id = ?", (section_id,)).fetchone()[0] # no sadaļas uzzina kategoriju ("auto"/"iphone"), lai zinātu, kurā detaļu tabulā rakstīt
    if category_key not in ("auto", "iphone"):
        raise ValueError("Kategorijai nav sava tabula: " + category_key) # programma apstātājas nevis nezinot zaudē laukus kategorijai bez savas tabulas
    jauni = 0
    atkartoti = 0
    for s in listings:
        if not conn.execute("SELECT 1 FROM listings where ad_id = ?", (s.ad_id,)).fetchone(): # (s.ad_id,) ar komatu ir tuple. Bez komata tas ir tikai skaitlis.
            conn.execute(
                """INSERT INTO listings (
                    ad_id, section_id, url, title, region, price_raw, first_seen, last_seen)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (s.ad_id, section_id, s.url, s.title, s.region, s.fields.get("price"), seen_date, seen_date),
            )
            if category_key == "auto": # specifiskas detaļas tikai pēc listings rindas, jo ad_id rāda uz listings
                conn.execute(
                    """INSERT INTO car_details (
                        ad_id, model, year_raw, engine_raw, mileage_raw)
                        VALUES (?, ?, ?, ?, ?)""",
                        (s.ad_id, s.fields.get("model"), s.fields.get("year"), s.fields.get("engine"), 	s.fields.get("mileage"))        
                )
            elif category_key == "iphone":
                conn.execute("""INSERT INTO phone_details (
                        ad_id, model, memory_raw, condition_raw)
                        VALUES (?, ?, ?, ?)""",
                        (s.ad_id, s.fields.get("model"), s.fields.get("memory_gb"), s.fields.get("condition"))        
                )
            jauni += 1
        else:
            conn.execute(
                """UPDATE listings SET last_seen = ?, price_raw = ? WHERE ad_id = ?""",
                (seen_date, s.fields.get("price"), s.ad_id) # ss.lv pārdevējs var mainīt cenu esošā sludinājumā, tāpēc saglabā jaunāko
            )
            atkartoti += 1
    conn.commit()
    return jauni, atkartoti


def save_crawl_run(conn, run_date, section_id, pages, listing_count, stop_reason):
    """Ieraksta vienu vākšanas reizi dienasgrāmatā crawl_runs."""
    conn.execute(
        """INSERT INTO crawl_runs (
                run_date, section_id, pages, listing_count, stop_reason)
            VALUES (?, ?, ?, ?, ?)""",
        (run_date, section_id, pages, listing_count, stop_reason)
    )
    conn.commit()

def save_reposts(conn, pairs):
    """Aizstāj visus pārpublicēšanas pārus ar jaunajiem un atgriež saglabāto pāru skaitu."""
    conn.execute("""DELETE FROM reposts""") # pārus katru reizi aprēķina no jauna, tāpēc vecos vispirms izdzēš
    conn.executemany(
            """INSERT INTO reposts (
                    old_ad_id, new_ad_id, similarity)
                VALUES (?, ?, ?)""",
            (pairs)
        )
    conn.commit()
    return len(pairs)

def latest_runs(conn):
    """Katrai sadaļai atgriež tās pēdējo vākšanas reizi, sakārtotu pēc kategorijas un sadaļas."""
    rindas = conn.execute(
                """SELECT sections.category_key, sections.name, crawl_runs.run_date,
                crawl_runs.pages, crawl_runs.listing_count, crawl_runs.stop_reason
                FROM crawl_runs
                JOIN sections ON sections.id = crawl_runs.section_id
                ORDER BY crawl_runs.id""").fetchall()
    pedejas = {}
    for rinda in rindas:
        pedejas[(rinda[0], rinda[1])] = rinda  # katrai sadaļai vārdnīcā paliek viena rinda. Rindas nāk no vecākās uz jaunāko, tāpēc jaunākā pārraksta vecāko
    return sorted(pedejas.values())