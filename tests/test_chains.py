"""Testi src/sludinajumi/analysis/chains.py (pārpublicēšanas ķēdes un cenu vēsture).

Ķēde ir viens produkts, kas pārpublicēts vienu vai vairākas reizes.
No pāriem (A, B) un (B, C) tabulā reposts veidojas ķēde [A, B, C].
"""
import pytest

from sludinajumi.analysis import chains
from sludinajumi.common.models import RawListing
from sludinajumi.processing import clean
from sludinajumi.storage import db

AUDI_URL = "https://www.ss.lv/lv/transport/cars/audi/"
APPLE_URL = "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/"


# ---------------------------------------------------------------- 1. solis: ķēžu salikšana no pāriem
def test_chains_solis1_viens_paris():
    assert chains.build_chains([(1, 2)]) == [[1, 2]]


def test_chains_solis1b_tris_sludinajumi():
    assert chains.build_chains([(1, 2), (2, 3)]) == [[1, 2, 3]]


def test_chains_solis1c_paru_seciba_nav_svariga():
    # pāri var nākt jebkurā secībā, ķēdei tik un tā jāsākas ar 1
    assert chains.build_chains([(2, 3), (1, 2)]) == [[1, 2, 3]]


def test_chains_solis1d_divas_kedes():
    rez = chains.build_chains([(1, 2), (5, 6), (2, 3)])
    assert sorted(rez) == [[1, 2, 3], [5, 6]]


def test_chains_solis1e_gara_kede():
    assert chains.build_chains([(4, 5), (1, 2), (3, 4), (2, 3)]) == [[1, 2, 3, 4, 5]]


def test_chains_solis1f_tukss():
    assert chains.build_chains([]) == []


# ---------------------------------------------------------------- 2. un 3. solis: no datubāzes
def _auto_raw(ad_id, price):
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/lv/transport/cars/audi/x/{ad_id}.html",
                      title=f"auto {ad_id}", region=None,
                      fields={"model": "A6", "year": "2012", "engine": "2.0D", "mileage": "200 tūkst.", "price": price})


def _tel_raw(ad_id, price):
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/lv/electronics/phones/mobile-phones/apple/x/{ad_id}.html",
                      title=f"tel {ad_id}", region="Rīga",
                      fields={"model": "iPhone 13", "memory_gb": "128", "condition": "lietota", "price": price})


def _saglaba(c, section_id, raw, first_seen, last_seen):
    """Saglabā sludinājumu tā, lai tam būtu norādītie first_seen un last_seen."""
    db.save_listings(c, section_id, [raw], first_seen)
    db.save_listings(c, section_id, [raw], last_seen)


@pytest.fixture
def conn():
    """Trīs ķēdes.
    Auto 101 -> 102 -> 103 ar cenām 10000, 9500, 9000 (kritums 10 %), no 17.10 līdz 30.10.
    Auto 104 -> 105 ar cenām 5000, 5500 (pieaugums 10 %), no 17.10 līdz 28.10.
    iPhone 201 -> 202 ar cenām 300, 300 (bez izmaiņām), no 17.10 līdz 26.10.
    """
    c = db.connect(":memory:")
    audi = db.add_section(c, "auto", "Vieglie Auto", "audi", AUDI_URL)
    apple = db.add_section(c, "iphone", "Apple iPhone", "apple", APPLE_URL)
    _saglaba(c, audi, _auto_raw(101, "10,000 €"), "2026-10-17", "2026-10-19")
    _saglaba(c, audi, _auto_raw(102, "9,500 €"), "2026-10-20", "2026-10-24")
    _saglaba(c, audi, _auto_raw(103, "9,000 €"), "2026-10-25", "2026-10-30")
    _saglaba(c, audi, _auto_raw(104, "5,000 €"), "2026-10-17", "2026-10-18")
    _saglaba(c, audi, _auto_raw(105, "5,500 €"), "2026-10-21", "2026-10-28")
    _saglaba(c, apple, _tel_raw(201, "300 €"), "2026-10-17", "2026-10-18")
    _saglaba(c, apple, _tel_raw(202, "300 €"), "2026-10-20", "2026-10-26")
    clean.process(c)
    db.save_reposts(c, [(101, 102, 0.8), (102, 103, 0.8), (104, 105, 0.7), (201, 202, 0.95)])
    yield c
    c.close()


def test_chains_solis2_load_pairs(conn):
    assert sorted(chains.load_pairs(conn)) == [(101, 102), (102, 103), (104, 105), (201, 202)]


def test_chains_solis2b_tuksa_datubaze():
    assert chains.load_pairs(db.connect(":memory:")) == []


def test_chains_solis3_summary(conn):
    rez = chains.chain_summary(conn, [101, 102, 103])
    assert rez["ads"] == [101, 102, 103]
    assert rez["prices"] == [10000, 9500, 9000]
    assert rez["dates"] == ["2026-10-17", "2026-10-20", "2026-10-25"]  # katra sludinājuma first_seen
    assert rez["change"] == pytest.approx(-10.0)                       # no pirmās līdz pēdējai cenai, %
    assert rez["days"] == 13                                           # 17.10 līdz 30.10
    assert rez["title"] == "auto 103"                                  # jaunākā sludinājuma virsraksts
    assert rez["url"].endswith("/103.html")                            # jaunākā sludinājuma adrese
    assert rez["category"] == "auto"


def test_chains_solis3b_cena_pieaug(conn):
    rez = chains.chain_summary(conn, [104, 105])
    assert rez["change"] == pytest.approx(10.0)
    assert rez["days"] == 11


def test_chains_solis3c_cena_nemainas(conn):
    rez = chains.chain_summary(conn, [201, 202])
    assert rez["change"] == 0.0
    assert rez["days"] == 9
    assert rez["category"] == "iphone"


# ---------------------------------------------------------------- 4. solis: visas ķēdes kopā
def test_chains_solis4_visas_kedes(conn):
    rez = chains.repost_chains(conn)
    # sakārtots no lielākā krituma līdz lielākajam pieaugumam
    assert [r["ads"] for r in rez] == [[101, 102, 103], [201, 202], [104, 105]]


def test_chains_solis4b_tikai_ar_cenas_mainu(conn):
    rez = chains.repost_chains(conn, only_changed=True)
    assert [r["ads"] for r in rez] == [[101, 102, 103], [104, 105]]


def test_chains_solis4c_tuksa_datubaze():
    assert chains.repost_chains(db.connect(":memory:")) == []


# ---------------------------------------------------------------- 5. solis: tikai ķēdes, kas vēl ir pārdošanā
def test_chains_solis5_last_seen(conn):
    rez = chains.chain_summary(conn, [101, 102, 103])
    assert rez["last_seen"] == "2026-10-30"                            # jaunākā sludinājuma (103) pēdējā diena


def test_chains_solis5b_tikai_aktivas(conn):
    # jaunākā diena datubāzē ir 30.10, un tajā redzēts tikai 103, tāpēc paliek tikai viena ķēde
    rez = chains.repost_chains(conn, only_active=True)
    assert [r["ads"] for r in rez] == [[101, 102, 103]]


def test_chains_solis5c_aktivas_un_ar_cenas_mainu(conn):
    rez = chains.repost_chains(conn, only_changed=True, only_active=True)
    assert [r["ads"] for r in rez] == [[101, 102, 103]]


def test_chains_solis5d_bez_parametra_visas(conn):
    # bez only_active rezultāts ir tāds pats kā iepriekš, tātad vecie izsaukumi nemainās
    rez = chains.repost_chains(conn)
    assert len(rez) == 3


def test_chains_solis5e_tuksa_datubaze():
    assert chains.repost_chains(db.connect(":memory:"), only_active=True) == []
