"""Darba testi apstrādes modulim (4.3. sadaļa). Testu numuri atbilst tabulai 4.3.1."""
from sludinajumi.processing.values import parse_price, parse_engine, parse_mileage
from sludinajumi.common.models import RawListing
from sludinajumi.processing import clean
from sludinajumi.storage import db

AUDI = "https://www.ss.lv/msg/lv/transport/cars/audi/a6/abcde.html"
BMW = "https://www.ss.lv/msg/lv/transport/cars/bmw/320/abcde.html"


def test_cena_ar_komatu():
    """1. tests, M3-1 2. punkts. Cenu ar komatu pārvērš skaitlī bez piezīmes."""
    assert parse_price("5,990 €") == (5990, None, False)


def test_cena_ar_piezimi():
    """2. tests, M3-1 2. punkts. Tekstu aiz € saglabā kā piezīmi."""
    assert parse_price("1,899 €maiņai") == (1899, "maiņai", False)


def test_perku_sludinajums():
    """3. tests, M3-1 3. punkts. Sludinājumu ar cenu „pērku” atzīmē kā pirkšanas sludinājumu."""
    assert parse_price("pērku") == (None, None, True)


def test_dzinejs():
    """4. tests, M3-1 5. punkts. No dzinēja teksta nolasa tilpumu un degvielas veidu."""
    assert parse_engine("3.0D") == (3.0, "diesel")
    assert parse_engine("E") == (None, "electric")


def test_nobraukums_tukstosos():
    """5. tests, M3-1 6. punkts. Nobraukumu tūkstošos pārvērš kilometros."""
    assert parse_mileage("285 tūkst.") == 285000


def test_nobraukums_tukss():
    """6. tests, M3-1 9. punkts. Svītru nobraukuma vietā pārvērš par tukšu vērtību."""
    assert parse_mileage("-") is None


def datubaze_ar_4_auto():
    """Izveido datubāzi atmiņā ar 4 audi sadaļas sludinājumiem un izpilda apstrādi."""
    conn = db.connect(":memory:")
    sadala = db.add_section(conn, "auto", "Vieglie auto", "audi", "https://www.ss.lv/lv/transport/cars/audi/")
    sludinajumi = [
        RawListing(ad_id=1, url=AUDI, title="pērk audi", region=None, fields={"price": "pērku"}),
        RawListing(ad_id=2, url=AUDI, title="audi bez cenas", region=None, fields={"price": "-"}),
        RawListing(ad_id=3, url=BMW, title="bmw audi sadaļā", region=None, fields={"price": "8,000 €"}),
        RawListing(ad_id=4, url=AUDI, title="parasts audi", region=None, fields={"price": "5,990 €"}),
    ]
    db.save_listings(conn, sadala, sludinajumi, "2026-12-16")
    clean.process(conn)
    return conn


def test_izslegsanas_iemesli():
    """7. tests, M3-2 1. līdz 4. punkts. Katram nederīgajam sludinājumam ieraksta pareizo izslēgšanas iemeslu."""
    conn = datubaze_ar_4_auto()
    rindas = conn.execute("SELECT ad_id, exclude_reason FROM listings ORDER BY ad_id").fetchall()
    assert rindas == [(1, "buy"), (2, "no_price"), (3, "other_brand"), (4, None)]


def test_iphone_atmina_un_stavoklis():
    """8. tests, M3-1 7. un 8. punkts. iPhone atmiņu pārvērš skaitlī, bet svītru stāvokļa vietā par tukšu vērtību."""
    conn = db.connect(":memory:")
    sadala = db.add_section(conn, "iphone", "Apple iPhone", "apple", "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/")
    telefons = RawListing(ad_id=1, url="https://www.ss.lv/msg/lv/electronics/phones/mobile-phones/apple/abcde.html",
                          title="iphone 13", region=None, fields={"price": "300 €", "memory_gb": "128", "condition": "-"})
    db.save_listings(conn, sadala, [telefons], "2026-12-16")
    clean.process(conn)
    rinda = conn.execute("SELECT memory_gb, condition FROM phone_details").fetchone()
    assert rinda == (128, None)


def test_load_cars_tikai_derigie():
    """9. tests, M3-3 2. punkts. Analīzei nolasa tikai derīgo sludinājumu ar cenu skaitļos."""
    conn = datubaze_ar_4_auto()
    auto = clean.load_cars(conn)
    assert len(auto) == 1
    assert auto[0].ad_id == 4
    assert auto[0].price_eur == 5990
