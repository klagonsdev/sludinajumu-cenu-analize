"""Testi src/sludinajumi/storage/db.py (SQLite datubāze).
Testos izmanto ":memory:" (datubāze tikai atmiņā) vai pagaidu failu (tmp_path).

    python -m pytest tests/test_storage.py -k solis1 -v
"""
from sludinajumi.common.models import RawListing
from sludinajumi.storage import db

LISTINGS_KOLONNAS = {
    "ad_id", "category", "section", "url", "title", "region",
    "model", "year", "engine", "mileage", "price", "memory_gb", "condition",
    "first_seen", "last_seen",
}
CRAWL_RUNS_KOLONNAS = {"id", "run_date", "category", "section", "pages", "listings", "stop_reason"}


def _sludinajums(ad_id, **lauki):
    """RawListing testiem; lauki, piem. model="A6", price="11,900 €"."""
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/{ad_id}.html", title=f"sludinājums {ad_id}",
                      region="Rīga", fields=lauki)


def _kolonnas(conn, tabula):
    return {rinda[1] for rinda in conn.execute(f"PRAGMA table_info({tabula})").fetchall()}


def _rinda(conn, ad_id):
    return conn.execute(
        "SELECT category, section, url, title, region, model, year, engine, mileage, price, "
        "memory_gb, condition, first_seen, last_seen FROM listings WHERE ad_id = ?", (ad_id,)
    ).fetchone()


# ---------------------------------------------------------------- 1. solis: tabulas
def test_storage_solis1_tabulas_izveidotas():
    conn = db.connect(":memory:")
    tabulas = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()}
    assert "listings" in tabulas
    assert "crawl_runs" in tabulas


def test_storage_solis1b_kolonnas_ka_norunats():
    conn = db.connect(":memory:")
    assert _kolonnas(conn, "listings") == LISTINGS_KOLONNAS
    assert _kolonnas(conn, "crawl_runs") == CRAWL_RUNS_KOLONNAS


def test_storage_solis1c_atkartota_atversana_nemet_kludu(tmp_path):
    cels = str(tmp_path / "test.db")
    db.connect(cels).close()
    db.connect(cels).close()  # otrā reize nedrīkst krist ("table already exists")


# ---------------------------------------------------------------- 2. solis: jauns sludinājums
def test_storage_solis2_jauns_sludinajums():
    conn = db.connect(":memory:")
    s = _sludinajums(111, model="A6", year="2017", engine="2.0D", mileage="210 tūkst.", price="11,900 €")
    rezultats = db.save_listings(conn, "auto", "audi", [s], "2026-10-17")
    assert rezultats == (1, 0)  # 1 jauns, 0 atkārtoti
    assert _rinda(conn, 111) == (
        "auto", "audi", "https://www.ss.lv/msg/111.html", "sludinājums 111", "Rīga",
        "A6", "2017", "2.0D", "210 tūkst.", "11,900 €", None, None,
        "2026-10-17", "2026-10-17",
    )


def test_storage_solis2b_trukstosie_lauki_ir_null():
    conn = db.connect(":memory:")
    s = _sludinajums(222, model="iPhone 13", memory_gb="128", condition="lietota", price="400 €")
    db.save_listings(conn, "iphone", "apple", [s], "2026-10-17")
    rinda = _rinda(conn, 222)
    # iPhone nav gada, tilpuma, nobraukuma -> NULL (Pythonā None)
    assert rinda[6] is None and rinda[7] is None and rinda[8] is None
    assert rinda[10] == "128" and rinda[11] == "lietota"


# ---------------------------------------------------------------- 3. solis: jau zināms sludinājums
def test_storage_solis3_otra_diena_atjauno_tikai_last_seen():
    conn = db.connect(":memory:")
    s = _sludinajums(111, model="A6", price="11,900 €")
    db.save_listings(conn, "auto", "audi", [s], "2026-10-17")
    rezultats = db.save_listings(conn, "auto", "audi", [s], "2026-10-18")
    assert rezultats == (0, 1)  # 0 jauni, 1 atkārtots
    assert conn.execute("SELECT COUNT(*) FROM listings").fetchone()[0] == 1  # joprojām viena rinda
    rinda = _rinda(conn, 111)
    assert rinda[12] == "2026-10-17"  # first_seen nemainās
    assert rinda[13] == "2026-10-18"  # last_seen = jaunākā diena


def test_storage_solis3b_jauni_un_atkartoti_kopa():
    conn = db.connect(":memory:")
    a, b, c = _sludinajums(1), _sludinajums(2), _sludinajums(3)
    assert db.save_listings(conn, "auto", "audi", [a, b], "2026-10-17") == (2, 0)
    assert db.save_listings(conn, "auto", "audi", [b, c], "2026-10-18") == (1, 1)
    assert _rinda(conn, 1)[13] == "2026-10-17"  # A otrajā dienā neredzējām
    assert _rinda(conn, 2)[13] == "2026-10-18"  # B redzējām abās dienās
    assert _rinda(conn, 3)[12] == "2026-10-18"  # C parādījās otrajā dienā


# ---------------------------------------------------------------- 4. solis: vākšanas dienasgrāmata
def test_storage_solis4_crawl_run():
    conn = db.connect(":memory:")
    db.save_crawl_run(conn, "2026-10-17", "iphone", "apple", 45, 1350, "done")
    db.save_crawl_run(conn, "2026-10-18", "iphone", "apple", 3, 90, "blocked")
    rindas = conn.execute(
        "SELECT run_date, category, section, pages, listings, stop_reason FROM crawl_runs ORDER BY id"
    ).fetchall()
    assert rindas == [
        ("2026-10-17", "iphone", "apple", 45, 1350, "done"),
        ("2026-10-18", "iphone", "apple", 3, 90, "blocked"),
    ]


# ---------------------------------------------------------------- 5. solis: dati paliek failā
def test_storage_solis5_dati_saglabajas_faila(tmp_path):
    # Ja aizmirsts conn.commit(), dati pazūd, kad savienojumu aizver.
    cels = str(tmp_path / "test.db")
    conn = db.connect(cels)
    db.save_listings(conn, "auto", "audi", [_sludinajums(111)], "2026-10-17")
    db.save_crawl_run(conn, "2026-10-17", "auto", "audi", 1, 1, "done")
    conn.close()

    conn2 = db.connect(cels)
    assert conn2.execute("SELECT COUNT(*) FROM listings").fetchone()[0] == 1
    assert conn2.execute("SELECT COUNT(*) FROM crawl_runs").fetchone()[0] == 1
