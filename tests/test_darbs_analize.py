"""Darba testi analīzes modulim (4.4. sadaļa). Testu numuri atbilst tabulai 4.4.1."""

from sludinajumi.analysis.reposts import title_similarity, phone_conflict, choose_best, drop_ambiguous, find_reposts
from sludinajumi.analysis.prices import quartiles, segment_stats, price_change
from sludinajumi.analysis.deals import classify
from sludinajumi.analysis.chains import build_chains
from sludinajumi.common.models import RawListing
from sludinajumi.processing import clean
from sludinajumi.storage import db


def test_virsrakstu_lidziba():
    """1. tests, M4-1 7. punkts. Virsrakstu līdzību aprēķina ar mazajiem burtiem, un tukšam virsrakstam tā ir 0."""
    assert round(title_similarity("audi a6 2.0 tdi, labā stāvoklī", "audi a6 2.0 tdi labā stāvoklī, cena runājama"), 2) == 0.78
    assert title_similarity("AUDI A6", "audi a6") == 1.0
    assert title_similarity("", "audi a6") == 0.0


def test_telefonu_pretrunas():
    """2. tests, M4-1 6. punkts. Dažāda krāsa vai akumulatora stāvoklis virsrakstos nozīmē, ka tie ir dažādi telefoni."""
    assert phone_conflict("iPhone 13 Blue 128GB", "iPhone 13 Black 128GB") is True
    assert phone_conflict("iPhone 13 battery 100%", "iPhone 13 battery 83%") is True
    assert phone_conflict("iPhone 13 Blue battery 90%", "iPhone 13 blue, battery 89%") is False


def test_labaka_para_izvele():
    """3. tests, M4-1 9. punkts. Katrs auto sludinājums var būt vecais tikai vienā pārī un jaunais tikai vienā, un uzvar līdzīgākais pāris."""
    pari = [(1, 2, 0.9), (1, 3, 0.95), (4, 3, 0.8)]
    assert choose_best(pari) == [(1, 3, 0.95)]


def test_neskaidri_telefonu_pari():
    """4. tests, M4-1 10. punkts. Telefonu pārus, kuros sludinājums atkārtojas, izmet visus."""
    pari = [(1, 2, 0.95), (1, 3, 0.92), (4, 5, 0.97)]
    assert drop_ambiguous(pari) == [(4, 5, 0.97)]


def test_kvartiles():
    """5. tests, M4-2 5. punkts. Aprēķina cenu pirmo kvartili, mediānu un trešo kvartili."""
    assert quartiles([1000, 2000, 3000, 4000, 5000]) == (2000, 3000, 4000)


def test_min_listings_segmentiem():
    """6. tests, M4-2 4. un 5. punkts. Segmentus ar mazāk nekā pieciem sludinājumiem izlaiž."""
    segmenti = {
        ("audi", "A6", 2012): [1000, 2000, 3000, 4000, 5000],
        ("bmw", "320", 2010): [1000, 2000, 3000, 4000],
    }
    assert segment_stats(segmenti) == {("audi", "A6", 2012): (5, 2000, 3000, 4000)}


def test_cenas_izmaina():
    """7. tests, M4-3 8. punkts. Mediānas izmaiņu aprēķina tikai tad, ja vēsturē ir vismaz divas dienas."""
    assert price_change([("2026-10-17", 65, 10000), ("2026-11-18", 60, 9700)]) == -3.0
    assert price_change([("2026-10-17", 65, 10000)]) is None


def test_izdevigums():
    """8. tests, M4-4 5. līdz 7. punkts. Katrai cenai piešķir izdevīgumu pēc segmenta kvartilēm un starpkvartiļu diapazona."""
    stats = (20, 9000, 9500, 10000) # skaits, Q1, mediāna, Q3, tātad IQR ir 1000 un robežas ir 7500 un 11500
    assert classify(7000, stats) == "Aizdomīgi lēts"
    assert classify(8500, stats) == "Izdevīgs"
    assert classify(9500, stats) == "Parasts"
    assert classify(10500, stats) == "Neizdevīgs"
    assert classify(12000, stats) == "Aizdomīgi dārgs"


def test_kedes():
    """9. tests, M4-5 1. līdz 3. punkts. No pārpublicēšanas pāriem saliek sludinājumu ķēdes."""
    assert build_chains([(1, 2), (2, 3), (5, 6)]) == [[1, 2, 3], [5, 6]]


def test_parpublicesana_datubaze():
    """10. tests, M4-1 1. līdz 4. un 7. līdz 9. punkts. Pazudušu un no jauna ievietotu auto sludinājumu atrod kā pārpublicēšanas pāri."""
    conn = db.connect(":memory:")
    sadala = db.add_section(conn, "auto", "Vieglie Auto", "audi", "https://www.ss.lv/lv/transport/cars/audi/")
    adrese = "https://www.ss.lv/msg/lv/transport/cars/audi/a6/abcde.html"
    vecais = RawListing(ad_id=1, url=adrese, title="Audi A6 2.0 TDI, labā stāvoklī", region=None,
                        fields={"model": "A6", "year": "2012", "engine": "2.0D", "mileage": "285 tūkst.", "price": "8,000 €"})
    jaunais = RawListing(ad_id=2, url=adrese, title="Audi A6 2.0 TDI labā stāvoklī, cena runājama", region=None,
                         fields={"model": "A6", "year": "2012", "engine": "2.0D", "mileage": "286 tūkst.", "price": "7,800 €"})
    db.save_listings(conn, sadala, [vecais], "2026-12-01")
    db.save_listings(conn, sadala, [jaunais], "2026-12-02")
    db.save_listings(conn, sadala, [jaunais], "2026-12-04")
    clean.process(conn)
    assert find_reposts(conn) == 1
    pari = conn.execute("SELECT old_ad_id, new_ad_id, similarity FROM reposts").fetchall()
    assert len(pari) == 1
    assert pari[0][0] == 1
    assert pari[0][1] == 2
    assert round(pari[0][2], 2) == 0.78
