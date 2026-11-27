"""Testi src/sludinajumi/analysis/deals.py (izdevīgie un neizdevīgie sludinājumi).

Noteikums (2026-11-04). Sludinājuma cenu salīdzina ar sava segmenta Q1, mediānu un Q3 tajā pašā dienā.
IQR = Q3 - Q1.
    cena < Q1 - 1,5 * IQR   "Aizdomīgi lēts"
    cena < Q1               "Izdevīgs"
    Q1 <= cena <= Q3        "Parasts"
    cena > Q3               "Neizdevīgs"
    cena > Q3 + 1,5 * IQR   "Aizdomīgi dārgs"
Sludinājumus, kuru segmentā ir mazāk par 5 sludinājumiem, nevērtē.
"""
import pytest

from sludinajumi.analysis import deals
from sludinajumi.common.models import RawListing
from sludinajumi.processing import clean
from sludinajumi.storage import db

AUDI_URL = "https://www.ss.lv/lv/transport/cars/audi/"
APPLE_URL = "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/"

# Audi A6 2012 ar 7 cenām 1000, 8000, 9000, 9500, 10000, 11000, 30000
# Q1 = 8500, mediāna = 9500, Q3 = 10500, IQR = 2000, robežas 5500 un 13500
A6 = (7, 8500.0, 9500.0, 10500.0)


# ---------------------------------------------------------------- 1. solis: novirze no mediānas
def test_deals_solis1_lētāks():
    assert deals.deviation(8000, 9500.0) == pytest.approx(-15.789, abs=0.001)


def test_deals_solis1b_dārgāks():
    assert deals.deviation(11000, 9500.0) == pytest.approx(15.789, abs=0.001)


def test_deals_solis1c_vienāds():
    assert deals.deviation(9500, 9500.0) == 0.0


# ---------------------------------------------------------------- 2. solis: atzīme
@pytest.mark.parametrize("cena, atzime", [
    (1000, "Aizdomīgi lēts"),
    (8000, "Izdevīgs"),
    (9000, "Parasts"),
    (9500, "Parasts"),
    (10000, "Parasts"),
    (11000, "Neizdevīgs"),
    (30000, "Aizdomīgi dārgs"),
])
def test_deals_solis2_classify(cena, atzime):
    assert deals.classify(cena, A6) == atzime


@pytest.mark.parametrize("cena, atzime", [
    (8500, "Parasts"),        # tieši Q1 vēl ir parasts
    (10500, "Parasts"),       # tieši Q3 vēl ir parasts
    (5500, "Izdevīgs"),          # tieši apakšējā robeža vēl nav izņēmums
    (5499, "Aizdomīgi lēts"),
    (13500, "Neizdevīgs"),          # tieši augšējā robeža vēl nav izņēmums
    (13501, "Aizdomīgi dārgs"),
])
def test_deals_solis2b_robezas(cena, atzime):
    assert deals.classify(cena, A6) == atzime


# ---------------------------------------------------------------- 3. un 4. solis: no datubāzes
def _auto_raw(ad_id, model="A6", price="10,000 €"):
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/lv/transport/cars/audi/x/{ad_id}.html",
                      title=f"auto {ad_id}", region=None,
                      fields={"model": model, "year": "2012", "engine": "2.0D", "mileage": "200 tūkst.", "price": price})


def _tel_raw(ad_id, price="200 €"):
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/lv/electronics/phones/mobile-phones/apple/x/{ad_id}.html",
                      title=f"tel {ad_id}", region="Rīga",
                      fields={"model": "iPhone 13", "memory_gb": "128", "condition": "lietota", "price": price})


@pytest.fixture
def conn():
    """Jaunākā diena ir 2026-10-25.
    Audi A6 2012 25.10 ir 7 sludinājumi (101..107), 20.10 bija vēl viens (108), kas pazuda.
    Audi A4 2012 ir tikai 2 sludinājumi, par maz segmentam.
    iPhone 13 128 lietota ir 5 sludinājumi ar cenām 150, 180, 195, 210, 300.
    """
    c = db.connect(":memory:")
    audi = db.add_section(c, "auto", "Vieglie Auto", "audi", AUDI_URL)
    apple = db.add_section(c, "iphone", "Apple iPhone", "apple", APPLE_URL)
    cenas = ["1,000 €", "8,000 €", "9,000 €", "9,500 €", "10,000 €", "11,000 €", "30,000 €"]
    auto = [_auto_raw(101 + i, price=p) for i, p in enumerate(cenas)] + [_auto_raw(120, model="A4"), _auto_raw(121, model="A4")]
    tel = [_tel_raw(301 + i, price=p) for i, p in enumerate(["150 €", "180 €", "195 €", "210 €", "300 €"])]
    db.save_listings(c, audi, auto + [_auto_raw(108, price="9,500 €")], "2026-10-20")
    db.save_listings(c, apple, tel, "2026-10-20")
    db.save_listings(c, audi, auto, "2026-10-25")
    db.save_listings(c, apple, tel, "2026-10-25")
    clean.process(c)
    yield c
    c.close()


def test_deals_solis3_car_deals(conn):
    rez = deals.car_deals(conn)  # bez dienas izmanto jaunāko dienu
    pirmais = rez[0]
    assert pirmais[0] == 101                                   # ad_id
    assert pirmais[1] == 1000                                  # cena
    assert pirmais[2] == 9500.0                                # segmenta mediāna
    assert pirmais[3] == pytest.approx(-89.474, abs=0.001)     # novirze %
    assert pirmais[4] == "Aizdomīgi lēts"                         # atzīme


def test_deals_solis3b_sakartots_no_izdevigaka(conn):
    assert [r[0] for r in deals.car_deals(conn)] == [101, 102, 103, 104, 105, 106, 107]
    assert [r[4] for r in deals.car_deals(conn)] == [
        "Aizdomīgi lēts", "Izdevīgs", "Parasts", "Parasts", "Parasts", "Neizdevīgs", "Aizdomīgi dārgs",
    ]


def test_deals_solis3c_maza_segmenta_sludinajumus_nevērtē(conn):
    # A4 2012 ir tikai 2 sludinājumi
    assert 120 not in [r[0] for r in deals.car_deals(conn)]


def test_deals_solis3d_cita_diena(conn):
    # 20.10 segmentā bija 8 sludinājumi, ieskaitot 108
    assert len(deals.car_deals(conn, "2026-10-20")) == 8
    assert 108 in [r[0] for r in deals.car_deals(conn, "2026-10-20")]


def test_deals_solis3e_tuksa_datubaze():
    assert deals.car_deals(db.connect(":memory:")) == []


def test_deals_solis4_phone_deals(conn):
    rez = deals.phone_deals(conn)
    assert [(r[0], r[1], r[4]) for r in rez] == [
        (301, 150, "Izdevīgs"),
        (302, 180, "Parasts"),
        (303, 195, "Parasts"),
        (304, 210, "Parasts"),
        (305, 300, "Aizdomīgi dārgs"),
    ]
    assert rez[0][3] == pytest.approx(-23.077, abs=0.001)


def test_deals_solis4b_tuksa_datubaze():
    assert deals.phone_deals(db.connect(":memory:")) == []


# ---------------------------------------------------------------- 5. solis: cik katras atzīmes
def test_deals_solis5_count_labels(conn):
    assert deals.count_labels(deals.car_deals(conn)) == {
        "Aizdomīgi lēts": 1, "Izdevīgs": 1, "Parasts": 3, "Neizdevīgs": 1, "Aizdomīgi dārgs": 1,
    }


def test_deals_solis5b_count_labels_tikai_esosas(conn):
    # atzīmes, kuru nav, vārdnīcā nav
    assert deals.count_labels(deals.phone_deals(conn)) == {"Izdevīgs": 1, "Parasts": 3, "Aizdomīgi dārgs": 1}


def test_deals_solis5c_tukss():
    assert deals.count_labels([]) == {}


# ---------------------------------------------------------------- 6. solis: sludinājums rezultātā (izdevīguma lapai)
def test_deals_solis6_auto_sludinajums(conn):
    pirmais = deals.car_deals(conn)[0]
    auto = pirmais[5]                                           # sestais elements ir pats sludinājums
    assert auto.ad_id == pirmais[0] == 101
    assert (auto.brand, auto.model, auto.year) == ("audi", "A6", 2012)
    assert auto.url.endswith("/101.html")                        # saite uz sludinājumu ss.lv


def test_deals_solis6b_telefona_sludinajums(conn):
    pirmais = deals.phone_deals(conn)[0]
    tel = pirmais[5]
    assert tel.ad_id == pirmais[0] == 301
    assert (tel.model, tel.memory_gb, tel.condition) == ("iPhone 13", 128, "lietota")
    assert tel.url.endswith("/301.html")
