"""Testi funkcijai db.latest_runs (vākšanas pārskats saskarnei).
"""
import pytest

from sludinajumi.storage import db

AUDI_URL = "https://www.ss.lv/lv/transport/cars/audi/"
BMW_URL = "https://www.ss.lv/lv/transport/cars/bmw/"
APPLE_URL = "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/"


@pytest.fixture
def conn():
    """Audi savākta 20.10 un 21.10, BMW 21.10 beidzās ar kļūdu, Apple pēdējo reizi savākta 20.10."""
    c = db.connect(":memory:")
    audi = db.add_section(c, "auto", "Vieglie Auto", "audi", AUDI_URL)
    bmw = db.add_section(c, "auto", "Vieglie Auto", "bmw", BMW_URL)
    apple = db.add_section(c, "iphone", "Apple iPhone", "apple", APPLE_URL)
    db.save_crawl_run(c, run_date="2026-10-20", section_id=audi, pages=90, listing_count=2690, stop_reason="done")
    db.save_crawl_run(c, run_date="2026-10-20", section_id=bmw, pages=150, listing_count=4480, stop_reason="done")
    db.save_crawl_run(c, run_date="2026-10-20", section_id=apple, pages=40, listing_count=1190, stop_reason="done")
    db.save_crawl_run(c, run_date="2026-10-21", section_id=audi, pages=91, listing_count=2700, stop_reason="done")
    db.save_crawl_run(c, run_date="2026-10-21", section_id=bmw, pages=12, listing_count=360, stop_reason="error")
    yield c
    c.close()


def test_latest_runs_solis1_pa_vienai_rindai_katrai_sadalai(conn):
    assert len(db.latest_runs(conn)) == 3


def test_latest_runs_solis1b_pedeja_reize(conn):
    assert db.latest_runs(conn)[0] == ("auto", "audi", "2026-10-21", 91, 2700, "done")


def test_latest_runs_solis1c_kluda_redzama(conn):
    # BMW pēdējā reize beidzās ar kļūdu, un tieši to administratoram jāredz
    assert db.latest_runs(conn)[1] == ("auto", "bmw", "2026-10-21", 12, 360, "error")


def test_latest_runs_solis1d_novecojusi_sadala(conn):
    # Apple 21.10 netika savākta, tāpēc tās pēdējā reize ir 20.10
    assert db.latest_runs(conn)[2] == ("iphone", "apple", "2026-10-20", 40, 1190, "done")


def test_latest_runs_solis1e_sakartots(conn):
    assert [(r[0], r[1]) for r in db.latest_runs(conn)] == [("auto", "audi"), ("auto", "bmw"), ("iphone", "apple")]


def test_latest_runs_solis1f_tuksa_datubaze():
    assert db.latest_runs(db.connect(":memory:")) == []
