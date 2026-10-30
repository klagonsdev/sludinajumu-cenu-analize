"""Testi src/sludinajumi/storage/db.py (SQLite datubāze, 4. versija).
Struktūra atbilst konceptuālajam modelim: categories, sections, listings,
car_details, phone_details, crawl_runs, reposts.

Testos izmanto ":memory:" (datubāze tikai atmiņā) vai pagaidu failu (tmp_path).

    python -m pytest tests/test_storage.py -k solis8 -v
"""
import sqlite3

import pytest

from sludinajumi.common.models import RawListing
from sludinajumi.storage import db

KOLONNAS = {
    "categories": {"key", "title"},
    "sections": {"id", "category_key", "name", "url"},
    "listings": {"ad_id", "section_id", "url", "title", "region", "price_raw", "first_seen", "last_seen",
                 "price_eur", "price_note", "exclude_reason"},
    "car_details": {"ad_id", "model", "year_raw", "engine_raw", "mileage_raw",
                    "year", "engine_l", "fuel", "mileage_km"},
    "phone_details": {"ad_id", "model", "memory_raw", "condition_raw", "memory_gb", "condition"},
    "crawl_runs": {"id", "run_date", "section_id", "pages", "listing_count", "stop_reason"},
    "reposts": {"old_ad_id", "new_ad_id", "similarity"},
}

# SQLite kolonnas tips nosaka, kā vērtība tiek glabāta: TEXT kolonnā skaitlis 2017 kļūtu par tekstu "2017".
# Tāpēc teksts no lapas ir TEXT, bet apstrādātie skaitļi INTEGER vai REAL.
TIPI = {
    ("listings", "price_raw"): "TEXT",
    ("listings", "price_eur"): "INTEGER",
    ("listings", "price_note"): "TEXT",
    ("listings", "exclude_reason"): "TEXT",
    ("car_details", "year_raw"): "TEXT",
    ("car_details", "engine_raw"): "TEXT",
    ("car_details", "mileage_raw"): "TEXT",
    ("car_details", "year"): "INTEGER",
    ("car_details", "engine_l"): "REAL",
    ("car_details", "fuel"): "TEXT",
    ("car_details", "mileage_km"): "INTEGER",
    ("phone_details", "memory_raw"): "TEXT",
    ("phone_details", "condition_raw"): "TEXT",
    ("phone_details", "memory_gb"): "INTEGER",
    ("phone_details", "condition"): "TEXT",
    ("reposts", "old_ad_id"): "INTEGER",
    ("reposts", "new_ad_id"): "INTEGER",
    ("reposts", "similarity"): "REAL",
}

AUDI_URL = "https://www.ss.lv/lv/transport/cars/audi/"
BMW_URL = "https://www.ss.lv/lv/transport/cars/bmw/"
APPLE_URL = "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/"


def _sludinajums(ad_id, **lauki):
    """RawListing testiem; lauki, piem. model="A6", price="11,900 €"."""
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/{ad_id}.html", title=f"sludinājums {ad_id}",
                      region="Rīga", fields=lauki)


def _kolonnas(conn, tabula):
    return {rinda[1] for rinda in conn.execute(f"PRAGMA table_info({tabula})").fetchall()}


def _skaits(conn, tabula):
    return conn.execute(f"SELECT COUNT(*) FROM {tabula}").fetchone()[0]


def _listing(conn, ad_id):
    return conn.execute(
        "SELECT section_id, url, title, region, price_raw, first_seen, last_seen FROM listings WHERE ad_id = ?",
        (ad_id,),
    ).fetchone()


def _audi(conn):
    return db.add_section(conn, "auto", "Vieglie Auto", "audi", AUDI_URL)


def _apple(conn):
    return db.add_section(conn, "iphone", "Apple iPhone", "apple", APPLE_URL)


# ---------------------------------------------------------------- 1. solis: tabulas
def test_storage_solis1_visas_tabulas_izveidotas():
    conn = db.connect(":memory:")
    tabulas = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()}
    for tabula in KOLONNAS:
        assert tabula in tabulas, f"nav tabulas {tabula}"


def test_storage_solis1b_kolonnas_ka_modeli():
    conn = db.connect(":memory:")
    for tabula, kolonnas in KOLONNAS.items():
        assert _kolonnas(conn, tabula) == kolonnas, f"tabulā {tabula} citas kolonnas"


def test_storage_solis1c_atkartota_atversana_nemet_kludu(tmp_path):
    cels = str(tmp_path / "test.db")
    db.connect(cels).close()
    db.connect(cels).close()  # otrā reize nedrīkst krist ("table already exists")


def test_storage_solis1d_arejas_atslegas_ieslegtas():
    # SQLite pēc noklusējuma saites (REFERENCES) nepārbauda; connect tās jāieslēdz.
    conn = db.connect(":memory:")
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_storage_solis1e_kolonnu_tipi():
    conn = db.connect(":memory:")
    for (tabula, kolonna), tips in TIPI.items():
        tipi = {r[1]: r[2] for r in conn.execute(f"PRAGMA table_info({tabula})").fetchall()}
        assert tipi[kolonna] == tips, f"{tabula}.{kolonna} jābūt {tips}, nevis {tipi[kolonna]}"


# ---------------------------------------------------------------- 2. solis: kategorijas un sadaļas
def test_storage_solis2_add_section_izveido_kategoriju_un_sadalu():
    conn = db.connect(":memory:")
    section_id = _audi(conn)
    assert isinstance(section_id, int)
    assert conn.execute("SELECT key, title FROM categories").fetchall() == [("auto", "Vieglie Auto")]
    assert conn.execute("SELECT id, category_key, name, url FROM sections").fetchall() == [
        (section_id, "auto", "audi", AUDI_URL)
    ]


def test_storage_solis2b_otra_reize_atgriez_to_pasu_id():
    # savakt.py add_section izsauks katru dienu; dublikāti nedrīkst rasties.
    conn = db.connect(":memory:")
    pirmais = _audi(conn)
    otrais = _audi(conn)
    assert pirmais == otrais
    assert _skaits(conn, "categories") == 1
    assert _skaits(conn, "sections") == 1


def test_storage_solis2c_divas_sadalas_viena_kategorija():
    conn = db.connect(":memory:")
    audi = _audi(conn)
    bmw = db.add_section(conn, "auto", "Vieglie Auto", "bmw", BMW_URL)
    assert audi != bmw
    assert _skaits(conn, "categories") == 1  # "auto" tikai vienreiz
    assert _skaits(conn, "sections") == 2


# ---------------------------------------------------------------- 3. solis: jauns sludinājums
def test_storage_solis3_jauns_auto_sludinajums():
    conn = db.connect(":memory:")
    audi = _audi(conn)
    s = _sludinajums(111, model="A6", year="2017", engine="2.0D", mileage="210 tūkst.", price="11,900 €")
    assert db.save_listings(conn, audi, [s], "2026-10-17") == (1, 0)  # 1 jauns, 0 atkārtoti

    assert _listing(conn, 111) == (
        audi, "https://www.ss.lv/msg/111.html", "sludinājums 111", "Rīga", "11,900 €", "2026-10-17", "2026-10-17",
    )
    assert conn.execute(
        "SELECT model, year_raw, engine_raw, mileage_raw FROM car_details WHERE ad_id = 111"
    ).fetchone() == ("A6", "2017", "2.0D", "210 tūkst.")
    assert _skaits(conn, "phone_details") == 0  # auto nedrīkst nonākt telefonu tabulā


def test_storage_solis3b_jauns_iphone_sludinajums():
    conn = db.connect(":memory:")
    apple = _apple(conn)
    s = _sludinajums(222, model="iPhone 13", memory_gb="128", condition="lietota", price="400 €")
    assert db.save_listings(conn, apple, [s], "2026-10-17") == (1, 0)

    assert _listing(conn, 222)[4] == "400 €"
    assert conn.execute(
        "SELECT model, memory_raw, condition_raw FROM phone_details WHERE ad_id = 222"
    ).fetchone() == ("iPhone 13", "128", "lietota")
    assert _skaits(conn, "car_details") == 0


def test_storage_solis3c_trukstosais_lauks_ir_null():
    conn = db.connect(":memory:")
    audi = _audi(conn)
    s = _sludinajums(333, model="Q7", year="2015", mileage="-", price="15,000 €")  # nav "engine"
    db.save_listings(conn, audi, [s], "2026-10-17")
    assert conn.execute("SELECT engine_raw FROM car_details WHERE ad_id = 333").fetchone() == (None,)


def test_storage_solis3e_apstradatas_kolonnas_sakuma_tuksas():
    # save_listings glabā tikai tekstu no lapas; skaitļus vēlāk aprēķina clean.process.
    conn = db.connect(":memory:")
    audi = _audi(conn)
    apple = _apple(conn)
    db.save_listings(conn, audi, [_sludinajums(111, model="A6", year="2017", engine="2.0D",
                                               mileage="210 tūkst.", price="11,900 €")], "2026-10-17")
    db.save_listings(conn, apple, [_sludinajums(222, model="iPhone 13", memory_gb="128",
                                                condition="lietota", price="400 €")], "2026-10-17")
    assert conn.execute(
        "SELECT price_eur, price_note, exclude_reason FROM listings WHERE ad_id = 111"
    ).fetchone() == (None, None, None)
    assert conn.execute(
        "SELECT year, engine_l, fuel, mileage_km FROM car_details WHERE ad_id = 111"
    ).fetchone() == (None, None, None, None)
    assert conn.execute(
        "SELECT memory_gb, condition FROM phone_details WHERE ad_id = 222"
    ).fetchone() == (None, None)


def test_storage_solis3d_nezinama_kategorija_met_kludu():
    # Ja kategorijai nav detaļu tabulas, labāk apstāties ar kļūdu nekā klusi zaudēt laukus.
    conn = db.connect(":memory:")
    cits = db.add_section(conn, "dzivokli", "Dzīvokļi", "riga", "https://www.ss.lv/lv/real-estate/flats/riga/")
    with pytest.raises(ValueError):
        db.save_listings(conn, cits, [_sludinajums(444, price="100,000 €")], "2026-10-17")


# ---------------------------------------------------------------- 4. solis: jau zināms sludinājums
def test_storage_solis4_otra_diena_atjauno_tikai_last_seen():
    conn = db.connect(":memory:")
    audi = _audi(conn)
    s = _sludinajums(111, model="A6", price="11,900 €")
    db.save_listings(conn, audi, [s], "2026-10-17")
    assert db.save_listings(conn, audi, [s], "2026-10-18") == (0, 1)  # 0 jauni, 1 atkārtots

    assert _skaits(conn, "listings") == 1     # joprojām viena rinda
    assert _skaits(conn, "car_details") == 1  # detaļas otrreiz netiek pievienotas
    rinda = _listing(conn, 111)
    assert rinda[5] == "2026-10-17"  # first_seen nemainās
    assert rinda[6] == "2026-10-18"  # last_seen = jaunākā diena


def test_storage_solis4b_jauni_un_atkartoti_kopa():
    conn = db.connect(":memory:")
    audi = _audi(conn)
    a, b, c = _sludinajums(1), _sludinajums(2), _sludinajums(3)
    assert db.save_listings(conn, audi, [a, b], "2026-10-17") == (2, 0)
    assert db.save_listings(conn, audi, [b, c], "2026-10-18") == (1, 1)
    assert _listing(conn, 1)[6] == "2026-10-17"  # A otrajā dienā neredzējām
    assert _listing(conn, 2)[6] == "2026-10-18"  # B redzējām abās dienās
    assert _listing(conn, 3)[5] == "2026-10-18"  # C parādījās otrajā dienā


# ---------------------------------------------------------------- 5. solis: vākšanas dienasgrāmata
def test_storage_solis5_crawl_run():
    conn = db.connect(":memory:")
    apple = _apple(conn)
    db.save_crawl_run(conn, "2026-10-17", apple, 45, 1350, "done")
    db.save_crawl_run(conn, "2026-10-18", apple, 3, 90, "blocked")
    rindas = conn.execute(
        "SELECT run_date, section_id, pages, listing_count, stop_reason FROM crawl_runs ORDER BY id"
    ).fetchall()
    assert rindas == [
        ("2026-10-17", apple, 45, 1350, "done"),
        ("2026-10-18", apple, 3, 90, "blocked"),
    ]


# ---------------------------------------------------------------- 6. solis: saites starp tabulām
def test_storage_solis6_no_sludinajuma_var_atrast_kategoriju():
    # Tas pats, ko konceptuālajā modelī rāda rombi "Satur" un "Ietver".
    conn = db.connect(":memory:")
    audi = _audi(conn)
    db.save_listings(conn, audi, [_sludinajums(111, model="A6")], "2026-10-17")
    rinda = conn.execute(
        "SELECT categories.title, sections.name, car_details.model "
        "FROM listings "
        "JOIN sections ON sections.id = listings.section_id "
        "JOIN categories ON categories.key = sections.category_key "
        "JOIN car_details ON car_details.ad_id = listings.ad_id "
        "WHERE listings.ad_id = 111"
    ).fetchone()
    assert rinda == ("Vieglie Auto", "audi", "A6")


# ---------------------------------------------------------------- 7. solis: dati paliek failā
def test_storage_solis7_dati_saglabajas_faila(tmp_path):
    # Ja aizmirsts conn.commit(), dati pazūd, kad savienojumu aizver.
    cels = str(tmp_path / "test.db")
    conn = db.connect(cels)
    audi = _audi(conn)
    db.save_listings(conn, audi, [_sludinajums(111, model="A6")], "2026-10-17")
    db.save_crawl_run(conn, "2026-10-17", audi, 1, 1, "done")
    conn.close()

    conn2 = db.connect(cels)
    for tabula in ("categories", "sections", "listings", "car_details", "crawl_runs"):
        assert _skaits(conn2, tabula) == 1, f"tabula {tabula} pēc aizvēršanas tukša"


# ---------------------------------------------------------------- 8. solis: pārpublicēšanas pāri (reposts)
def _cetri_sludinajumi(conn):
    """Datubāze ar sludinājumiem 1, 2, 3, 4 (pāriem vajag īstus sludinājumus, jo reposts uz tiem norāda)."""
    audi = _audi(conn)
    db.save_listings(conn, audi, [_sludinajums(i, model="A6") for i in (1, 2, 3, 4)], "2026-10-17")


def _pari(conn):
    return conn.execute("SELECT old_ad_id, new_ad_id, similarity FROM reposts ORDER BY old_ad_id").fetchall()


def test_storage_solis8_save_reposts_saglaba_parus():
    conn = db.connect(":memory:")
    _cetri_sludinajumi(conn)
    assert db.save_reposts(conn, [(1, 2, 0.95), (3, 4, 0.61)]) == 2  # atgriež saglabāto pāru skaitu
    assert _pari(conn) == [(1, 2, 0.95), (3, 4, 0.61)]


def test_storage_solis8b_otra_reize_aizstaj_vecos_parus():
    # Pārus katru dienu aprēķina no jauna, tāpēc vecie jāizdzēš, nevis jāpieliek klāt.
    conn = db.connect(":memory:")
    _cetri_sludinajumi(conn)
    db.save_reposts(conn, [(1, 2, 0.95)])
    assert db.save_reposts(conn, [(3, 4, 0.80)]) == 1
    assert _pari(conn) == [(3, 4, 0.80)]


def test_storage_solis8c_tukss_saraksts_izdzes_visu():
    conn = db.connect(":memory:")
    _cetri_sludinajumi(conn)
    db.save_reposts(conn, [(1, 2, 0.95)])
    assert db.save_reposts(conn, []) == 0
    assert _pari(conn) == []


def test_storage_solis8d_vecais_sludinajums_tikai_viena_pari():
    # old_ad_id ir PRIMARY KEY: vienu pazudušo sludinājumu nevar sasaistīt ar diviem jauniem.
    conn = db.connect(":memory:")
    _cetri_sludinajumi(conn)
    conn.execute("INSERT INTO reposts (old_ad_id, new_ad_id, similarity) VALUES (1, 2, 0.9)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO reposts (old_ad_id, new_ad_id, similarity) VALUES (1, 3, 0.9)")


def test_storage_solis8e_jaunais_sludinajums_tikai_viena_pari():
    # new_ad_id ir UNIQUE: vienu jauno sludinājumu nevar piesaistīt diviem pazudušajiem.
    conn = db.connect(":memory:")
    _cetri_sludinajumi(conn)
    conn.execute("INSERT INTO reposts (old_ad_id, new_ad_id, similarity) VALUES (1, 2, 0.9)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO reposts (old_ad_id, new_ad_id, similarity) VALUES (3, 2, 0.9)")


def test_storage_solis8f_neeksistejoss_sludinajums_met_kludu():
    # REFERENCES listings(ad_id): pārī var būt tikai sludinājumi, kas ir tabulā listings.
    conn = db.connect(":memory:")
    _cetri_sludinajumi(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO reposts (old_ad_id, new_ad_id, similarity) VALUES (1, 999, 0.9)")


def test_storage_solis8g_pari_saglabajas_faila(tmp_path):
    cels = str(tmp_path / "test.db")
    conn = db.connect(cels)
    _cetri_sludinajumi(conn)
    db.save_reposts(conn, [(1, 2, 0.95)])
    conn.close()
    assert _pari(db.connect(cels)) == [(1, 2, 0.95)]


def test_storage_solis8h_kede_viens_sludinajums_ka_jaunais_un_vecais():
    # Cena 10000 -> 9500 -> 9000: sludinājums 2 ir jaunais pirmajā pārī un vecais otrajā.
    # PRIMARY KEY un UNIQUE ir dažādās kolonnās, tāpēc tas ir atļauts, un ķēdi var izsekot.
    conn = db.connect(":memory:")
    _cetri_sludinajumi(conn)
    assert db.save_reposts(conn, [(1, 2, 0.95), (2, 3, 0.90)]) == 2
    assert _pari(conn) == [(1, 2, 0.95), (2, 3, 0.90)]
