"""Darba testi saglabāšanas modulim (4.2. sadaļa). Testu numuri atbilst tabulai 4.2.1."""
import pytest
from sludinajumi.common.models import RawListing
from sludinajumi.storage import db

AUDI_SADALA = "https://www.ss.lv/lv/transport/cars/audi/"
AUDI = "https://www.ss.lv/msg/lv/transport/cars/audi/a6/abcde.html"


def test_sadala_netiek_dubulteta():
    """1. tests, M2-1 1. līdz 4. punkts. To pašu sadaļu otrreiz nepievieno un atgriež to pašu id."""
    conn = db.connect(":memory:")
    pirma = db.add_section(conn, "auto", "Vieglie Auto", "audi", AUDI_SADALA)
    otra = db.add_section(conn, "auto", "Vieglie Auto", "audi", AUDI_SADALA)
    assert pirma == otra
    assert conn.execute("SELECT COUNT(*) FROM categories").fetchone() == (1,)
    assert conn.execute("SELECT COUNT(*) FROM sections").fetchone() == (1,)


def test_jauns_sludinajums():
    """2. tests, M2-2 5., 6. un 8. punkts. Jaunu auto sludinājumu saglabā ar teksta vērtībām un vākšanas datumu."""
    conn = db.connect(":memory:")
    sadala = db.add_section(conn, "auto", "Vieglie Auto", "audi", AUDI_SADALA)
    sludinajums = RawListing(ad_id=1, url=AUDI, title="audi a6", region="Rīga",
                             fields={"price": "7,750 €", "model": "A6", "year": "2012",
                                     "engine": "3.0D", "mileage": "285 tūkst."})
    assert db.save_listings(conn, sadala, [sludinajums], "2026-12-15") == (1, 0)
    assert conn.execute("SELECT price_raw, first_seen, last_seen FROM listings").fetchone() == ("7,750 €", "2026-12-15", "2026-12-15")
    assert conn.execute("SELECT model, year_raw, engine_raw, mileage_raw FROM car_details").fetchone() == ("A6", "2012", "3.0D", "285 tūkst.")


def test_nezinama_kategorija():
    """3. tests, M2-2 2. punkts. Kategorijai bez īpašību tabulas saglabāšana apstājas ar kļūdu."""
    conn = db.connect(":memory:")
    sadala = db.add_section(conn, "dzivokli", "Dzīvokļi", "riga", "https://www.ss.lv/lv/real-estate/flats/riga/")
    with pytest.raises(ValueError): # kļūda ir pareizais rezultāts
        db.save_listings(conn, sadala, [], "2026-12-15")


def test_atkartots_sludinajums():
    """4. tests, M2-3 1. līdz 3. punkts. Atkārtotam sludinājumam atjauno tikai pēdējās redzēšanas dienu un cenu."""
    conn = db.connect(":memory:")
    sadala = db.add_section(conn, "auto", "Vieglie Auto", "audi", AUDI_SADALA)
    vakar = RawListing(ad_id=1, url=AUDI, title="audi a6", region=None, fields={"price": "7,750 €"})
    sodien = RawListing(ad_id=1, url=AUDI, title="audi a6", region=None, fields={"price": "6,900 €"})
    db.save_listings(conn, sadala, [vakar], "2026-12-15")
    assert db.save_listings(conn, sadala, [sodien], "2026-12-16") == (0, 1)
    assert conn.execute("SELECT price_raw, first_seen, last_seen FROM listings").fetchone() == ("6,900 €", "2026-12-15", "2026-12-16")


def test_vaksanas_reizes():
    """5. tests, M2-4 1. līdz 4. punkts. Saglabā arī bloķētu vākšanu un otru vākšanu tajā pašā dienā."""
    conn = db.connect(":memory:")
    sadala = db.add_section(conn, "auto", "Vieglie Auto", "audi", AUDI_SADALA)
    db.save_crawl_run(conn, "2026-12-16", sadala, 1, 0, "blocked")
    db.save_crawl_run(conn, "2026-12-16", sadala, 97, 2890, "done")
    assert conn.execute("SELECT id, stop_reason FROM crawl_runs ORDER BY id").fetchall() == [(1, "blocked"), (2, "done")]


def test_pedejas_vaksanas_reizes():
    """6. tests, M2-5 2. un 3. punkts. Katrai sadaļai atgriež pēdējo vākšanas reizi alfabēta secībā."""
    conn = db.connect(":memory:")
    bmw = db.add_section(conn, "auto", "Vieglie Auto", "bmw", "https://www.ss.lv/lv/transport/cars/bmw/") # bmw pievieno pirms audi, lai pārbaudītu kārtošanu
    audi = db.add_section(conn, "auto", "Vieglie Auto", "audi", AUDI_SADALA)
    db.save_crawl_run(conn, "2026-12-16", bmw, 50, 1500, "done")
    db.save_crawl_run(conn, "2026-12-16", audi, 1, 0, "blocked")
    db.save_crawl_run(conn, "2026-12-16", audi, 97, 2890, "done")
    assert db.latest_runs(conn) == [
        ("auto", "audi", "2026-12-16", 97, 2890, "done"),
        ("auto", "bmw", "2026-12-16", 50, 1500, "done"),
    ]


def test_parpublicesanas_pari_aizstati():
    """7. tests, M2-6 1. līdz 3. punkts. Jaunie pārpublicēšanas pāri aizstāj vecos."""
    conn = db.connect(":memory:")
    sadala = db.add_section(conn, "auto", "Vieglie Auto", "audi", AUDI_SADALA)
    sludinajumi = [
        RawListing(ad_id=1, url=AUDI, title="audi a6", region=None, fields={}),
        RawListing(ad_id=2, url=AUDI, title="audi a6", region=None, fields={}),
        RawListing(ad_id=3, url=AUDI, title="audi a4", region=None, fields={}),
        RawListing(ad_id=4, url=AUDI, title="audi a4", region=None, fields={}),
    ]
    db.save_listings(conn, sadala, sludinajumi, "2026-12-16")
    assert db.save_reposts(conn, [(1, 2, 0.98)]) == 1
    assert db.save_reposts(conn, [(3, 4, 0.9)]) == 1
    assert conn.execute("SELECT old_ad_id, new_ad_id, similarity FROM reposts").fetchall() == [(3, 4, 0.9)]
