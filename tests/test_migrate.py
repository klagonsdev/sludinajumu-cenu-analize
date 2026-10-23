"""Testi src/sludinajumi/storage/migrate.py (vecās datubāzes pārnešana uz jauno struktūru).

Vecā struktūra: viena plata tabula listings + crawl_runs ar tekstiem category/section.
Jaunā struktūra: 6 tabulas, ko izveido db.connect.

    python -m pytest tests/test_migrate.py -k solis1 -v
"""
import sqlite3

import pytest

from sludinajumi.config.categories import AUTO, IPHONE
from sludinajumi.storage import migrate

# Tieši tā, kā tabulas izveidoja vecais db.py (līdz 2026-10-22).
VECAS_TABULAS = [
    """CREATE TABLE listings (
        ad_id INTEGER PRIMARY KEY, category TEXT, section TEXT, url TEXT, title TEXT, region TEXT,
        model TEXT, year TEXT, engine TEXT, mileage TEXT, price TEXT, memory_gb TEXT, condition TEXT,
        first_seen TEXT, last_seen TEXT)""",
    """CREATE TABLE crawl_runs (
        id INTEGER PRIMARY KEY, run_date TEXT, category TEXT, section TEXT,
        stop_reason TEXT, pages INTEGER, listings INTEGER)""",
]

# (ad_id, category, section, url, title, region, model, year, engine, mileage, price, memory_gb, condition,
#  first_seen, last_seen)
VECIE_SLUDINAJUMI = [
    (111, "auto", "audi", "https://www.ss.lv/msg/111.html", "Audi A6 labā stāvoklī", None,
     "A6", "2017", "2.0D", "210 tūkst.", "11,900 €", None, None, "2026-10-17", "2026-10-22"),
    (112, "auto", "audi", "https://www.ss.lv/msg/112.html", "Audi Q7", None,
     "Q7", "2015", None, "-", "pērku", None, None, "2026-10-18", "2026-10-18"),
    (221, "auto", "bmw", "https://www.ss.lv/msg/221.html", "BMW 520", None,
     "520", "2012", "2.0D", "300 tūkst.", "6,500 €maiņai", None, None, "2026-10-17", "2026-10-20"),
    (331, "iphone", "apple", "https://www.ss.lv/msg/331.html", "iPhone 13 128GB", "Rīga",
     "iPhone 13", None, None, None, "400 €", "128", "lietota", "2026-10-19", "2026-10-22"),
]

# (run_date, category, section, stop_reason, pages, listings)
VECAS_VAKSANAS = [
    ("2026-10-17", "iphone", "apple", "done", 46, 1378),
    ("2026-10-17", "auto", "audi", "done", 93, 2773),
    ("2026-10-18", "auto", "bmw", "blocked", 3, 90),
]

VISAS_SADALAS = len(IPHONE.entry_urls) + len(AUTO.entry_urls)


def _veca_db(cels):
    """Izveido failu ar veco struktūru un dažām rindām, tieši kā serverī pirms migrācijas."""
    conn = sqlite3.connect(cels)
    for sql in VECAS_TABULAS:
        conn.execute(sql)
    conn.executemany("INSERT INTO listings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", VECIE_SLUDINAJUMI)
    conn.executemany(
        "INSERT INTO crawl_runs (run_date, category, section, stop_reason, pages, listings) VALUES (?, ?, ?, ?, ?, ?)",
        VECAS_VAKSANAS,
    )
    conn.commit()
    conn.close()


@pytest.fixture
def celi(tmp_path):
    """Vecās datubāzes ceļš (ar datiem) un jaunās datubāzes ceļš (vēl nav)."""
    veca = str(tmp_path / "veca.db")
    jauna = str(tmp_path / "jauna.db")
    _veca_db(veca)
    return veca, jauna


@pytest.fixture
def jauna(celi):
    """Izpilda migrāciju un atdod savienojumu ar jauno datubāzi."""
    veca, jauna = celi
    migrate.migrate(veca, jauna)
    conn = sqlite3.connect(jauna)
    yield conn
    conn.close()


def _skaits(conn, tabula):
    return conn.execute(f"SELECT COUNT(*) FROM {tabula}").fetchone()[0]


# ---------------------------------------------------------------- 1. solis: jaunais fails un atgrieztie skaiti
def test_migrate_solis1_atgriez_parnesto_skaitu(celi):
    veca, jauna = celi
    assert migrate.migrate(veca, jauna) == (4, 3)  # (sludinājumi, vākšanas reizes)


def test_migrate_solis1b_jaunajam_failam_ir_jauna_struktura(jauna):
    tabulas = {r[0] for r in jauna.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()}
    assert {"categories", "sections", "listings", "car_details", "phone_details", "crawl_runs"} <= tabulas


# ---------------------------------------------------------------- 2. solis: kategorijas un sadaļas
def test_migrate_solis2_visas_sadalas_no_profiliem(jauna):
    # Sadaļas izveido no categories.py, tāpat kā savakt.py, nevis tikai tās, kas ir vecajos datos.
    assert _skaits(jauna, "categories") == 2
    assert _skaits(jauna, "sections") == VISAS_SADALAS
    assert jauna.execute("SELECT title FROM categories WHERE key = 'auto'").fetchone() == (AUTO.title,)


# ---------------------------------------------------------------- 3. solis: sludinājumi
def test_migrate_solis3_visi_sludinajumi_parnesti(jauna):
    assert _skaits(jauna, "listings") == len(VECIE_SLUDINAJUMI)


def test_migrate_solis3b_datumi_nemainas(jauna):
    # Svarīgākais: first_seen un last_seen nedrīkst kļūt par šodienu.
    rindas = jauna.execute("SELECT ad_id, first_seen, last_seen FROM listings ORDER BY ad_id").fetchall()
    assert rindas == [
        (111, "2026-10-17", "2026-10-22"),
        (112, "2026-10-18", "2026-10-18"),
        (221, "2026-10-17", "2026-10-20"),
        (331, "2026-10-19", "2026-10-22"),
    ]


def test_migrate_solis3c_kopigie_lauki(jauna):
    assert jauna.execute("SELECT url, title, region, price FROM listings WHERE ad_id = 331").fetchone() == (
        "https://www.ss.lv/msg/331.html", "iPhone 13 128GB", "Rīga", "400 €",
    )
    assert jauna.execute("SELECT price FROM listings WHERE ad_id = 221").fetchone() == ("6,500 €maiņai",)


def test_migrate_solis3d_pareiza_sadala(jauna):
    rindas = jauna.execute(
        "SELECT listings.ad_id, sections.category_key, sections.name "
        "FROM listings JOIN sections ON sections.id = listings.section_id ORDER BY listings.ad_id"
    ).fetchall()
    assert rindas == [(111, "auto", "audi"), (112, "auto", "audi"), (221, "auto", "bmw"), (331, "iphone", "apple")]


# ---------------------------------------------------------------- 4. solis: detaļas
def test_migrate_solis4_auto_detalas(jauna):
    assert _skaits(jauna, "car_details") == 3
    assert jauna.execute("SELECT model, year, engine, mileage FROM car_details WHERE ad_id = 111").fetchone() == (
        "A6", "2017", "2.0D", "210 tūkst.",
    )
    assert jauna.execute("SELECT engine FROM car_details WHERE ad_id = 112").fetchone() == (None,)  # NULL paliek NULL


def test_migrate_solis4b_telefona_detalas(jauna):
    assert _skaits(jauna, "phone_details") == 1
    assert jauna.execute("SELECT model, memory_gb, condition FROM phone_details WHERE ad_id = 331").fetchone() == (
        "iPhone 13", "128", "lietota",
    )


# ---------------------------------------------------------------- 5. solis: vākšanas dienasgrāmata
def test_migrate_solis5_crawl_runs(jauna):
    rindas = jauna.execute(
        "SELECT crawl_runs.run_date, sections.name, crawl_runs.pages, crawl_runs.listing_count, crawl_runs.stop_reason "
        "FROM crawl_runs JOIN sections ON sections.id = crawl_runs.section_id ORDER BY crawl_runs.id"
    ).fetchall()
    assert rindas == [
        ("2026-10-17", "apple", 46, 1378, "done"),
        ("2026-10-17", "audi", 93, 2773, "done"),
        ("2026-10-18", "bmw", 3, 90, "blocked"),
    ]


# ---------------------------------------------------------------- 6. solis: drošība
def test_migrate_solis6_vecais_fails_netiek_mainits(celi):
    veca, jauna = celi
    migrate.migrate(veca, jauna)
    conn = sqlite3.connect(veca)
    tabulas = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()}
    assert tabulas == {"listings", "crawl_runs"}  # vecajā failā nav pievienotas jaunās tabulas
    assert _skaits(conn, "listings") == len(VECIE_SLUDINAJUMI)
    conn.close()


def test_migrate_solis6b_neparraksta_esosu_failu(celi):
    # Ja jaunais fails jau ir (piem., migrāciju palaiž otrreiz), labāk apstāties nekā sajaukt datus.
    veca, jauna = celi
    migrate.migrate(veca, jauna)
    with pytest.raises(FileExistsError):
        migrate.migrate(veca, jauna)
