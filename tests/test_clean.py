"""Testi src/sludinajumi/processing/clean.py un jaunajām struktūrām CarListing / PhoneListing (src/sludinajumi/common/models.py).
"""
import dataclasses

import pytest

from sludinajumi.common.models import CarListing, PhoneListing, RawListing
from sludinajumi.processing import clean
from sludinajumi.storage import db

AUTO_URL = "https://www.ss.lv/lv/transport/cars/"
APPLE_URL = "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/"


def _auto(ad_id, marka, **lauki):
    """Auto RawListing; adrese satur marku tāpat kā ss.lv (.../cars/<marka>/...)."""
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/lv/transport/cars/{marka}/x/{ad_id}.html",
                      title=f"auto {ad_id}", region=None, fields=lauki)


def _telefons(ad_id, marka="apple", **lauki):
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/lv/electronics/phones/mobile-phones/{marka}/x/{ad_id}.html",
                      title=f"telefons {ad_id}", region="Rīga", fields=lauki)


@pytest.fixture
def conn():
    """Datubāze ar dažiem auto un iPhone sludinājumiem; daļa redzēta divās dienās."""
    c = db.connect(":memory:")
    audi = db.add_section(c, "auto", "Vieglie Auto", "audi", AUTO_URL + "audi/")
    bmw = db.add_section(c, "auto", "Vieglie Auto", "bmw", AUTO_URL + "bmw/")
    apple = db.add_section(c, "iphone", "Apple iPhone", "apple", APPLE_URL)

    db.save_listings(c, audi, [
        _auto(101, "audi", model="A6", year="2017", engine="2.0D", mileage="210 tūkst.", price="11,900 €"),
        _auto(102, "audi", model="A4", year="2010", engine="1.8", mileage="250 tūkst.", price="pērku"),
        _auto(103, "audi", model="A3", year="2012", engine="1.6", mileage="190 tūkst.", price="-"),
        _auto(104, "audi", model="Q5", year="2015", engine="2.0D", mileage="180 tūkst.", price="5,990 €maiņai"),
        _auto(105, "peugeot", model="Traveller", year="2018", engine="2.0D", mileage="150 tūkst.", price="9,000 €"),
        _auto(106, "audi", model="e-tron", year="-", engine="E", mileage="-", price="25,000 €"),
    ], "2026-10-17")
    db.save_listings(c, bmw, [
        _auto(201, "bmw", model="320", year="2014", engine="2.0D", mileage="9.5 tūkst.", price="8,500 €"),
    ], "2026-10-17")
    db.save_listings(c, apple, [
        _telefons(301, model="iPhone 13", memory_gb="128", condition="lietota", price="400 €"),
        _telefons(302, model="iPhone 12", memory_gb="64", condition="lietota", price="pērku"),
        _telefons(303, model="iPhone 11", memory_gb="-", condition="-", price="150 €"),
        _telefons(304, model="iPhone 15 Pro", memory_gb="1", condition="jaun.", price="900 €"),
        _telefons(305, marka="samsung", model="Galaxy S23", memory_gb="256", condition="lietota", price="500 €"),
    ], "2026-10-17")

    # Otrā diena: 101 un 301 redzēti vēlreiz -> last_seen 2026-10-18
    db.save_listings(c, audi, [_auto(101, "audi")], "2026-10-18")
    db.save_listings(c, apple, [_telefons(301)], "2026-10-18")
    yield c
    c.close()


def _pec_id(saraksts):
    return {x.ad_id: x for x in saraksts}


# ---------------------------------------------------------------- 1. solis: struktūras models.py
def test_clean_solis1_car_listing_lauki():
    lauki = [f.name for f in dataclasses.fields(CarListing)]
    assert lauki == [
        "ad_id", "brand", "model", "year", "mileage_km", "engine_l", "fuel",
        "price_eur", "price_note", "first_seen", "last_seen", "url",
    ]


def test_clean_solis1b_phone_listing_lauki():
    lauki = [f.name for f in dataclasses.fields(PhoneListing)]
    assert lauki == [
        "ad_id", "model", "memory_gb", "condition",
        "price_eur", "price_note", "first_seen", "last_seen", "url",
    ]


def test_clean_solis1c_strukturas_nemainamas():
    # Tāpat kā RawListing: frozen=True, lai analīze nejauši nesabojā datus.
    for klase in (CarListing, PhoneListing):
        assert klase.__dataclass_params__.frozen


# ---------------------------------------------------------------- 2. solis: load_cars
def test_clean_solis2_parasts_auto_sludinajums(conn):
    auto = _pec_id(clean.load_cars(conn))
    assert auto[101] == CarListing(
        ad_id=101, brand="audi", model="A6", year=2017, mileage_km=210000, engine_l=2.0, fuel="diesel",
        price_eur=11900, price_note=None, first_seen="2026-10-17", last_seen="2026-10-18",
        url="https://www.ss.lv/msg/lv/transport/cars/audi/x/101.html",
    )


def test_clean_solis2b_marka_no_sadalas(conn):
    auto = _pec_id(clean.load_cars(conn))
    assert auto[201].brand == "bmw"
    assert auto[201].mileage_km == 9500  # values.py darbojas arī šeit


def test_clean_solis2c_tikai_auto(conn):
    assert set(_pec_id(clean.load_cars(conn))) <= {101, 102, 103, 104, 105, 106, 201}


# ---------------------------------------------------------------- 3. solis: ko izmet un ko patur (auto)
def test_clean_solis3_izmet_perku_bez_cenas_un_citu_marku(conn):
    ids = set(_pec_id(clean.load_cars(conn)))
    assert 102 not in ids  # "pērku"
    assert 103 not in ids  # cena "-"
    assert 105 not in ids  # Peugeot Audi sadaļā
    assert ids == {101, 104, 106, 201}


def test_clean_solis3b_mainai_paliek_ar_piezimi(conn):
    auto = _pec_id(clean.load_cars(conn))
    assert auto[104].price_eur == 5990
    assert auto[104].price_note == "maiņai"


def test_clean_solis3c_trukstosas_vertibas_ir_none(conn):
    a = _pec_id(clean.load_cars(conn))[106]  # elektroauto bez gada un nobraukuma
    assert a.year is None
    assert a.mileage_km is None
    assert a.engine_l is None
    assert a.fuel == "electric"
    assert a.price_eur == 25000


# ---------------------------------------------------------------- 4. solis: load_phones
def test_clean_solis4_parasts_telefons(conn):
    tel = _pec_id(clean.load_phones(conn))
    assert tel[301] == PhoneListing(
        ad_id=301, model="iPhone 13", memory_gb=128, condition="lietota",
        price_eur=400, price_note=None, first_seen="2026-10-17", last_seen="2026-10-18",
        url="https://www.ss.lv/msg/lv/electronics/phones/mobile-phones/apple/x/301.html",
    )


def test_clean_solis4b_izmet_perku_un_citu_marku(conn):
    ids = set(_pec_id(clean.load_phones(conn)))
    assert 302 not in ids  # "pērku"
    assert 305 not in ids  # Samsung iPhone sadaļā
    assert ids == {301, 303, 304}


def test_clean_solis4c_trukstosas_un_divainas_vertibas(conn):
    tel = _pec_id(clean.load_phones(conn))
    assert tel[303].memory_gb is None and tel[303].condition is None  # "-" -> None
    assert tel[304].memory_gb == 1  # lēmums: pagaidām nelabo (1 / 1000 / 1024)
    assert tel[304].condition == "jaun."


# ---------------------------------------------------------------- 5. solis: tukša datubāze
def test_clean_solis5_tuksa_datubaze():
    c = db.connect(":memory:")
    assert clean.load_cars(c) == []
    assert clean.load_phones(c) == []
