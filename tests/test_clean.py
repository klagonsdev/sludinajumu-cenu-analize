"""Testi src/sludinajumi/processing/clean.py (datu apstrāde) un struktūrām CarListing / PhoneListing.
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


def _datubaze():
    """Datubāze ar dažiem auto un iPhone sludinājumiem (tikai teksts, vēl neapstrādāti)."""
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
    db.save_listings(c, audi, [_auto(101, "audi", price="11,900 €")], "2026-10-18")
    db.save_listings(c, apple, [_telefons(301, price="400 €")], "2026-10-18")
    return c


@pytest.fixture
def neapstradata():
    """Datubāze, kurā process vēl nav izsaukts."""
    c = _datubaze()
    yield c
    c.close()


@pytest.fixture
def conn():
    """Datubāze pēc clean.process."""
    c = _datubaze()
    clean.process(c)
    yield c
    c.close()


def _listing(c, ad_id):
    return c.execute("SELECT price_eur, price_note, exclude_reason FROM listings WHERE ad_id = ?", (ad_id,)).fetchone()


def _car(c, ad_id):
    return c.execute("SELECT year, engine_l, fuel, mileage_km FROM car_details WHERE ad_id = ?", (ad_id,)).fetchone()


def _phone(c, ad_id):
    return c.execute("SELECT memory_gb, condition FROM phone_details WHERE ad_id = ?", (ad_id,)).fetchone()


def _pec_id(saraksts):
    return {x.ad_id: x for x in saraksts}


# ---------------------------------------------------------------- 1. solis: struktūras models.py (nemainās)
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
    for klase in (CarListing, PhoneListing):
        assert klase.__dataclass_params__.frozen


# ---------------------------------------------------------------- 2. solis: process -> listings
def test_clean_solis2_process_atgriez_skaitus(neapstradata):
    # (cik sludinājumu apstrādāti, cik no tiem izslēgti)
    assert clean.process(neapstradata) == (12, 5)


def test_clean_solis2b_cena_un_piezime(conn):
    assert _listing(conn, 101) == (11900, None, None)
    assert _listing(conn, 104) == (5990, "maiņai", None)  # "maiņai" paliek analīzē
    assert _listing(conn, 301) == (400, None, None)


def test_clean_solis2c_izslegsanas_iemesli(conn):
    assert _listing(conn, 102)[2] == "buy"          # pērku (nevis "no_price", kaut arī summas nav)
    assert _listing(conn, 103)[2] == "no_price"     # cena "-"
    assert _listing(conn, 105)[2] == "other_brand"  # Peugeot Audi sadaļā
    assert _listing(conn, 302)[2] == "buy"
    assert _listing(conn, 305)[2] == "other_brand"  # Samsung iPhone sadaļā


# ---------------------------------------------------------------- 3. solis: process -> car_details, phone_details
def test_clean_solis3_auto_detalas(conn):
    assert _car(conn, 101) == (2017, 2.0, "diesel", 210000)
    assert _car(conn, 201) == (2014, 2.0, "diesel", 9500)
    assert _car(conn, 106) == (None, None, "electric", None)  # "-" gadā un nobraukumā -> NULL


def test_clean_solis3b_telefona_detalas(conn):
    assert _phone(conn, 301) == (128, "lietota")
    assert _phone(conn, 303) == (None, None)    # "-" -> NULL
    assert _phone(conn, 304) == (1, "jaun.")    # lēmums: 1 / 1000 / 1024 pagaidām nelabo


def test_clean_solis3c_aprekina_ari_izslegtajiem(conn):
    # Izslēgtais sludinājums paliek datubāzē ar aprēķinātām vērtībām; tikai analīze to neņem.
    assert _car(conn, 105) == (2018, 2.0, "diesel", 150000)


def test_clean_solis3d_teksts_paliek_neskarts(conn):
    assert conn.execute("SELECT price_raw FROM listings WHERE ad_id = 104").fetchone() == ("5,990 €maiņai",)
    assert conn.execute("SELECT year_raw, mileage_raw FROM car_details WHERE ad_id = 106").fetchone() == ("-", "-")


# ---------------------------------------------------------------- 4. solis: process atkārtoti
def test_clean_solis4_otra_reize_tas_pats_rezultats(conn):
    pirms = conn.execute("SELECT * FROM listings ORDER BY ad_id").fetchall()
    assert clean.process(conn) == (12, 5)
    assert conn.execute("SELECT * FROM listings ORDER BY ad_id").fetchall() == pirms


def test_clean_solis4b_jauns_sludinajums_tiek_apstradats(conn):
    bmw = conn.execute("SELECT id FROM sections WHERE name = 'bmw'").fetchone()[0]
    db.save_listings(conn, bmw, [_auto(202, "bmw", model="X5", year="2019", engine="3.0D",
                                       mileage="120 tūkst.", price="35,000 €")], "2026-10-19")
    assert _listing(conn, 202) == (None, None, None)  # vēl neapstrādāts
    clean.process(conn)
    assert _listing(conn, 202) == (35000, None, None)
    assert _car(conn, 202) == (2019, 3.0, "diesel", 120000)


# ---------------------------------------------------------------- 5. solis: load_cars
def test_clean_solis5_parasts_auto_sludinajums(conn):
    auto = _pec_id(clean.load_cars(conn))
    assert auto[101] == CarListing(
        ad_id=101, brand="audi", model="A6", year=2017, mileage_km=210000, engine_l=2.0, fuel="diesel",
        price_eur=11900, price_note=None, first_seen="2026-10-17", last_seen="2026-10-18",
        url="https://www.ss.lv/msg/lv/transport/cars/audi/x/101.html",
    )


def test_clean_solis5b_tikai_derigie(conn):
    auto = _pec_id(clean.load_cars(conn))
    assert set(auto) == {101, 104, 106, 201}  # bez 102 (buy), 103 (no_price), 105 (other_brand)
    assert auto[104].price_note == "maiņai"
    assert auto[201].brand == "bmw"
    assert auto[106].year is None and auto[106].fuel == "electric"


def test_clean_solis5c_neapstradatus_neatgriez(neapstradata):
    # Ja process vēl nav izsaukts, apstrādāto vērtību nav, un analīzei tādus nedrīkst dot.
    assert clean.load_cars(neapstradata) == []
    assert clean.load_phones(neapstradata) == []


# ---------------------------------------------------------------- 6. solis: load_phones
def test_clean_solis6_parasts_telefons(conn):
    tel = _pec_id(clean.load_phones(conn))
    assert tel[301] == PhoneListing(
        ad_id=301, model="iPhone 13", memory_gb=128, condition="lietota",
        price_eur=400, price_note=None, first_seen="2026-10-17", last_seen="2026-10-18",
        url="https://www.ss.lv/msg/lv/electronics/phones/mobile-phones/apple/x/301.html",
    )


def test_clean_solis6b_tikai_derigie(conn):
    tel = _pec_id(clean.load_phones(conn))
    assert set(tel) == {301, 303, 304}  # bez 302 (buy), 305 (other_brand)
    assert tel[303].memory_gb is None and tel[303].condition is None


# ---------------------------------------------------------------- 7. solis: tukša datubāze
def test_clean_solis7_tuksa_datubaze():
    c = db.connect(":memory:")
    assert clean.process(c) == (0, 0)
    assert clean.load_cars(c) == []
    assert clean.load_phones(c) == []
