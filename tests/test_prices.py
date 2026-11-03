"""Testi src/sludinajumi/analysis/prices.py (segmentu cenas).
"""
import pytest

from sludinajumi.analysis import prices
from sludinajumi.common.models import CarListing, PhoneListing, RawListing
from sludinajumi.processing import clean
from sludinajumi.storage import db

AUDI_URL = "https://www.ss.lv/lv/transport/cars/audi/"
APPLE_URL = "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/"


def _car(ad_id, model="A6", year=2012, price=10000, first="2026-10-17", last="2026-10-25", brand="audi"):
    return CarListing(ad_id=ad_id, brand=brand, model=model, year=year, mileage_km=200000, engine_l=2.0,
                      fuel="diesel", price_eur=price, price_note=None, first_seen=first, last_seen=last, url="")


def _phone(ad_id, model="iPhone 13", memory=128, condition="lietota", price=200,
           first="2026-10-17", last="2026-10-25"):
    return PhoneListing(ad_id=ad_id, model=model, memory_gb=memory, condition=condition, price_eur=price,
                        price_note=None, first_seen=first, last_seen=last, url="")


# ---------------------------------------------------------------- 1. solis: kvartiles
def test_prices_solis1_nepara_skaits():
    assert prices.quartiles([1, 2, 3, 4, 5]) == (2.0, 3.0, 4.0)  # (Q1, mediāna, Q3)


def test_prices_solis1b_para_skaits():
    # mediāna starp 20 un 30, kvartiles arī starp blakus esošajām vērtībām
    assert prices.quartiles([10, 20, 30, 40]) == pytest.approx((17.5, 25.0, 32.5))


def test_prices_solis1c_secibai_nav_nozimes():
    assert prices.quartiles([5, 1, 4, 2, 3]) == (2.0, 3.0, 4.0)


def test_prices_solis1d_visas_cenas_vienadas():
    assert prices.quartiles([7, 7, 7, 7, 7]) == (7.0, 7.0, 7.0)


def test_prices_solis1e_atgriez_tuple():
    assert isinstance(prices.quartiles([1, 2, 3, 4, 5]), tuple)


# ---------------------------------------------------------------- 2. solis: aktīvie sludinājumi dienā
def test_prices_solis2_aktivs_dienas_vidu():
    s = _car(1, first="2026-10-20", last="2026-10-25")
    assert prices.active_on([s], "2026-10-22") == [s]


def test_prices_solis2b_robezas_ieskaitot():
    s = _car(1, first="2026-10-20", last="2026-10-25")
    assert prices.active_on([s], "2026-10-20") == [s]  # pirmā diena
    assert prices.active_on([s], "2026-10-25") == [s]  # pēdējā diena


def test_prices_solis2c_ne_aktivs():
    s = _car(1, first="2026-10-20", last="2026-10-25")
    assert prices.active_on([s], "2026-10-19") == []   # vēl nebija
    assert prices.active_on([s], "2026-10-26") == []   # jau pazudis


def test_prices_solis2d_der_ari_telefoniem():
    t = _phone(1, first="2026-10-20", last="2026-10-25")
    assert prices.active_on([t], "2026-10-21") == [t]


# ---------------------------------------------------------------- 3. solis: auto segmenti
def test_prices_solis3_auto_segmenti():
    auto = [_car(1, price=9000), _car(2, price=9500), _car(3, model="A4", price=5000), _car(4, year=2013, price=11000)]
    assert prices.car_segments(auto) == {
        ("audi", "A6", 2012): [9000, 9500],
        ("audi", "A4", 2012): [5000],
        ("audi", "A6", 2013): [11000],
    }


def test_prices_solis3b_auto_bez_gada_vai_modela_izlaiz():
    # bez gada vai modeļa nevar zināt, kuram segmentam auto pieder
    auto = [_car(1, year=None), _car(2, model=None), _car(3, price=8000)]
    assert prices.car_segments(auto) == {("audi", "A6", 2012): [8000]}


def test_prices_solis3c_marka_ir_dala_no_segmenta():
    auto = [_car(1, brand="audi", model="320"), _car(2, brand="bmw", model="320")]
    assert set(prices.car_segments(auto)) == {("audi", "320", 2012), ("bmw", "320", 2012)}


# ---------------------------------------------------------------- 4. solis: telefonu segmenti
def test_prices_solis4_telefonu_segmenti():
    tel = [_phone(1, price=190), _phone(2, price=210), _phone(3, condition="jaun.", price=400), _phone(4, memory=256, price=250)]
    assert prices.phone_segments(tel) == {
        ("iPhone 13", 128, "lietota"): [190, 210],
        ("iPhone 13", 128, "jaun."): [400],
        ("iPhone 13", 256, "lietota"): [250],
    }


def test_prices_solis4b_telefons_bez_atminas_vai_stavokla_izlaiz():
    tel = [_phone(1, memory=None), _phone(2, condition=None), _phone(3, model=None), _phone(4, price=180)]
    assert prices.phone_segments(tel) == {("iPhone 13", 128, "lietota"): [180]}


# ---------------------------------------------------------------- 5. solis: statistika segmentiem
def test_prices_solis5_robeza():
    assert prices.MIN_LISTINGS == 5


def test_prices_solis5b_segment_stats():
    segmenti = {
        ("audi", "A6", 2012): [8000, 9000, 9500, 10000, 12000],   # 5 sludinājumi, paliek
        ("audi", "A4", 2012): [4000, 4500, 5000, 5500],           # tikai 4, izmet
    }
    assert prices.segment_stats(segmenti) == {
        ("audi", "A6", 2012): (5, 9000.0, 9500.0, 10000.0),      # (skaits, Q1, mediāna, Q3)
    }


def test_prices_solis5c_cita_robeza():
    segmenti = {("iPhone 13", 128, "lietota"): [150, 180, 195]}
    assert prices.segment_stats(segmenti, min_listings=3) == {
        ("iPhone 13", 128, "lietota"): (3, pytest.approx(165.0), 180.0, pytest.approx(187.5)),
    }


def test_prices_solis5d_tukss():
    assert prices.segment_stats({}) == {}


# ---------------------------------------------------------------- 6. un 7. solis: no datubāzes
def _auto_raw(ad_id, model="A6", year="2012", price="10,000 €"):
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/lv/transport/cars/audi/x/{ad_id}.html",
                      title=f"auto {ad_id}", region=None,
                      fields={"model": model, "year": year, "engine": "2.0D", "mileage": "200 tūkst.", "price": price})


def _tel_raw(ad_id, condition="lietota", price="200 €"):
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/lv/electronics/phones/mobile-phones/apple/x/{ad_id}.html",
                      title=f"tel {ad_id}", region="Rīga",
                      fields={"model": "iPhone 13", "memory_gb": "128", "condition": condition, "price": price})


@pytest.fixture
def conn():
    """Jaunākā diena ir 2026-10-25. 20.10 aktīvi 6 Audi A6 2012, 25.10 tikai 5."""
    c = db.connect(":memory:")
    audi = db.add_section(c, "auto", "Vieglie Auto", "audi", AUDI_URL)
    apple = db.add_section(c, "iphone", "Apple iPhone", "apple", APPLE_URL)
    cenas = ["8,000 €", "9,000 €", "9,500 €", "10,000 €", "12,000 €"]
    db.save_listings(c, audi, [_auto_raw(100 + i, price=p) for i, p in enumerate(cenas)], "2026-10-17")
    db.save_listings(c, audi, [_auto_raw(110, price="20,000 €")], "2026-10-17")      # pazūd pēc 20.10
    db.save_listings(c, audi, [_auto_raw(110, price="20,000 €")], "2026-10-20")
    db.save_listings(c, audi, [_auto_raw(120, model="A4"), _auto_raw(121, model="A4")], "2026-10-17")  # par maz
    db.save_listings(c, audi, [_auto_raw(130, price="pērku")], "2026-10-17")         # izslēgts (buy)
    tel_cenas = ["150 €", "180 €", "195 €", "210 €", "300 €"]
    db.save_listings(c, apple, [_tel_raw(300 + i, price=p) for i, p in enumerate(tel_cenas)], "2026-10-17")
    db.save_listings(c, apple, [_tel_raw(310, condition="jaun.", price="500 €")], "2026-10-17")
    # 25.10 vēlreiz redzēti visi, izņemot 110
    db.save_listings(c, audi, [_auto_raw(100 + i, price=p) for i, p in enumerate(cenas)]
                     + [_auto_raw(120, model="A4"), _auto_raw(121, model="A4")], "2026-10-25")
    db.save_listings(c, apple, [_tel_raw(300 + i, price=p) for i, p in enumerate(tel_cenas)]
                     + [_tel_raw(310, condition="jaun.", price="500 €")], "2026-10-25")
    clean.process(c)
    yield c
    c.close()


def test_prices_solis6_latest_day(conn):
    assert prices.latest_day(conn) == "2026-10-25"


def test_prices_solis6b_latest_day_tuksa_datubaze():
    assert prices.latest_day(db.connect(":memory:")) is None


def test_prices_solis7_segment_prices_jaunaka_diena(conn):
    auto, tel = prices.segment_prices(conn)  # bez dienas izmanto jaunāko dienu
    assert auto == {("audi", "A6", 2012): (5, 9000.0, 9500.0, 10000.0)}
    assert tel == {("iPhone 13", 128, "lietota"): (5, 180.0, 195.0, 210.0)}


def test_prices_solis7b_segment_prices_agraka_diena(conn):
    # 20.10 bija aktīvs arī sludinājums 110 par 20 000 €, tāpēc segmentā ir 6 sludinājumi
    auto, _ = prices.segment_prices(conn, "2026-10-20")
    assert auto[("audi", "A6", 2012)] == (6, pytest.approx(9125.0), 9750.0, pytest.approx(11500.0))


def test_prices_solis7c_tuksa_datubaze():
    assert prices.segment_prices(db.connect(":memory:")) == ({}, {})


# ---------------------------------------------------------------- 8. līdz 10. solis: cenu izmaiņas laikā
@pytest.fixture
def vesture():
    """Vākšana notika 17.10, 20.10 un 25.10.
    Audi A6 2012:  17.10 aktīvi 101..105 un 107 (6 gab., mediāna 10 500)
                   20.10 aktīvi 101..106          (6 gab., mediāna 9 500)
                   25.10 aktīvi 101..104 un 106   (5 gab., mediāna 9 000)
    Audi Q5 2015:  5 sludinājumi līdz 20.10, 25.10 palikuši tikai 3 (par maz).
    iPhone 13 128 lietota: 5 sludinājumi visas dienas, 25.10 klāt vēl viens par 100 €.
    """
    c = db.connect(":memory:")
    audi = db.add_section(c, "auto", "Vieglie Auto", "audi", AUDI_URL)
    apple = db.add_section(c, "iphone", "Apple iPhone", "apple", APPLE_URL)

    def redzets(section, raw, dienas):
        for d in dienas:
            db.save_listings(c, section, [raw], f"2026-10-{d}")

    for i, cena in enumerate(["8,000 €", "9,000 €", "10,000 €", "11,000 €"]):
        redzets(audi, _auto_raw(101 + i, price=cena), [17, 25])
    redzets(audi, _auto_raw(105, price="12,000 €"), [17, 20])
    redzets(audi, _auto_raw(106, price="7,000 €"), [20, 25])
    redzets(audi, _auto_raw(107, price="15,000 €"), [17])
    for i in range(3):
        redzets(audi, _auto_raw(201 + i, model="Q5", year="2015"), [17, 25])
    for i in range(2):
        redzets(audi, _auto_raw(204 + i, model="Q5", year="2015"), [17, 20])
    for i, cena in enumerate(["150 €", "180 €", "195 €", "210 €", "300 €"]):
        redzets(apple, _tel_raw(301 + i, price=cena), [17, 25])
    redzets(apple, _tel_raw(306, price="100 €"), [25])

    for d in ("2026-10-17", "2026-10-20", "2026-10-25"):
        db.save_crawl_run(c, d, audi, 1, 10, "done")
        db.save_crawl_run(c, d, apple, 1, 6, "done")
    clean.process(c)
    yield c
    c.close()


def test_prices_solis8_collection_days(vesture):
    # katra diena tikai vienreiz, kaut gan tajā ir divas vākšanas reizes (audi un apple)
    assert prices.collection_days(vesture) == ["2026-10-17", "2026-10-20", "2026-10-25"]


def test_prices_solis8b_collection_days_tuksa_datubaze():
    assert prices.collection_days(db.connect(":memory:")) == []


def test_prices_solis9_car_price_history(vesture):
    assert prices.car_price_history(vesture, ("audi", "A6", 2012)) == [
        ("2026-10-17", 6, 10500.0),   # (diena, skaits, mediāna)
        ("2026-10-20", 6, 9500.0),
        ("2026-10-25", 5, 9000.0),
    ]


def test_prices_solis9b_dienas_ar_par_maz_sludinajumiem_izlaiz(vesture):
    # 25.10 Q5 2015 bija tikai 3 sludinājumi
    assert [d for d, _, _ in prices.car_price_history(vesture, ("audi", "Q5", 2015))] == ["2026-10-17", "2026-10-20"]


def test_prices_solis9c_nezinams_segments(vesture):
    assert prices.car_price_history(vesture, ("audi", "A8", 2020)) == []


def test_prices_solis9d_phone_price_history(vesture):
    assert prices.phone_price_history(vesture, ("iPhone 13", 128, "lietota")) == [
        ("2026-10-17", 5, 195.0),
        ("2026-10-20", 5, 195.0),
        ("2026-10-25", 6, 187.5),
    ]


def test_prices_solis10_price_change():
    # mediānas izmaiņa procentos no pirmās līdz pēdējai dienai
    vesture = [("2026-10-17", 6, 10500.0), ("2026-10-20", 6, 9500.0), ("2026-10-25", 5, 9000.0)]
    assert prices.price_change(vesture) == pytest.approx(-14.2857, abs=0.001)


def test_prices_solis10b_price_change_cena_augusi():
    assert prices.price_change([("2026-10-17", 5, 200.0), ("2026-10-25", 5, 210.0)]) == pytest.approx(5.0)


def test_prices_solis10c_par_maz_dienu():
    # ar vienu vai nevienu dienu izmaiņu nevar aprēķināt
    assert prices.price_change([("2026-10-17", 5, 200.0)]) is None
    assert prices.price_change([]) is None
