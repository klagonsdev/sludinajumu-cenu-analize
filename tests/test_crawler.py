"""Testi crawler.py (lapu apiešana pa vienai, līdz beidzas).

Tīkla un parsera vietā tiek lietoti neīsti varianti, tāpēc testi
  - neiet internetā,
  - negaida (time.sleep arī ir aizvietots, tikai pieraksta, cik ilgi crawler gribēja gaidīt),
  - un pārbauda tikai paša cikla loģiku: kad iet tālāk, kad apstājas.
"""
import pytest

from sludinajumi.collector import crawler
from sludinajumi.collector.crawler import crawl_section
from sludinajumi.common.models import ListPage, RawListing
from sludinajumi.config.categories import IPHONE

START = "https://www.ss.lv/lv/test/"


def _url(nr):
    """Lapas adrese: pirmā lapa ir START, tālāk .../page2.html, .../page3.html"""
    return START if nr == 1 else f"{START}page{nr}.html"


def _sludinajums(ad_id):
    return RawListing(ad_id=ad_id, url=f"{START}{ad_id}.html", title=f"sludinajums {ad_id}",
                      region=None, fields={})


def _lapa(nr, no_cik, izlaistas=0):
    """Neīsts parsēšanas rezultāts lapai nr (no kopā no_cik lapām).
    Lapā ir divi sludinājumi: nr*10+1 un nr*10+2 (1. lapā 11 un 12, 2. lapā 21 un 22 ...)."""
    nakamais = _url(nr + 1) if nr < no_cik else None
    return ListPage(listings=(_sludinajums(nr * 10 + 1), _sludinajums(nr * 10 + 2)),
                    current_page=nr, next_url=nakamais, skipped_rows=izlaistas)


def _lapas(cik, izlaistas=0):
    return [_lapa(nr, cik, izlaistas) for nr in range(1, cik + 1)]


def _uzstadit(monkeypatch, lapas, atbildes=None):
    """Aizvieto crawler.fetch_page, crawler.parse_list_page un time.sleep ar neīstiem.

    lapas:    ko 'parsētājs' atdos 1., 2., 3. ... lapai (ListPage; ja tur ir izņēmums, tas tiek izmests).
    atbildes: ko 'fetch_page' atdos 1., 2., 3. ... pieprasījumam, piem. [(200, "html"), (403, None)].
              Ja nav dots - visas ir (200, "html").
    Atgriež (pieprasijumi, miegi): adrešu saraksts, ko crawler pieprasīja, un sleep vērtību saraksts.
    """
    pieprasijumi = []
    miegi = []
    if atbildes is None:
        atbildes = [(200, "html")] * len(lapas)

    def viltots_fetch(url):
        pieprasijumi.append(url)
        return atbildes[len(pieprasijumi) - 1]

    def viltots_parse(html, profile, *args, **kwargs):
        lapa = lapas[len(pieprasijumi) - 1]  # parsē to lapu, kas tikko tika "ielādēta"
        if isinstance(lapa, Exception):
            raise lapa
        return lapa

    monkeypatch.setattr(crawler, "fetch_page", viltots_fetch)
    monkeypatch.setattr(crawler, "parse_list_page", viltots_parse)
    monkeypatch.setattr("time.sleep", lambda sekundes: miegi.append(sekundes))
    return pieprasijumi, miegi


def test_crawl_solis1_viena_lapa(monkeypatch):
    pieprasijumi, miegi = _uzstadit(monkeypatch, _lapas(1))
    rez = crawl_section(START, IPHONE)
    assert pieprasijumi == [START]
    assert [x.ad_id for x in rez.listings] == [11, 12]
    assert rez.pages == 1
    assert rez.stop_reason == "done"
    assert miegi == []  # pēc pēdējās lapas negaidām


def test_crawl_solis2_seko_nakamajam_lapam(monkeypatch):
    pieprasijumi, miegi = _uzstadit(monkeypatch, _lapas(3))
    rez = crawl_section(START, IPHONE)
    assert pieprasijumi == [START, _url(2), _url(3)]  # adreses ņemtas no next_url, secībā
    assert [x.ad_id for x in rez.listings] == [11, 12, 21, 22, 31, 32]
    assert rez.pages == 3
    assert rez.stop_reason == "done"


def test_crawl_solis3_pauze_starp_lapam(monkeypatch):
    pieprasijumi, miegi = _uzstadit(monkeypatch, _lapas(3))
    crawl_section(START, IPHONE, pause_s=2.5)
    assert miegi == [2.5, 2.5]  # starp 1.-2. un 2.-3. lapu; ne pirms pirmās, ne pēc pēdējās


def test_crawl_solis3b_noklusejuma_pauze_nav_par_mazu(monkeypatch):
    pieprasijumi, miegi = _uzstadit(monkeypatch, _lapas(2))
    crawl_section(START, IPHONE)
    assert crawler.PAUSE_S >= 1  # pieklājība pret ss.lv: vismaz sekunde starp pieprasījumiem
    assert miegi == [crawler.PAUSE_S]


@pytest.mark.parametrize("statuss", [403, 429])
def test_crawl_solis4_apstajas_ja_liedz(monkeypatch, statuss):
    atbildes = [(200, "html"), (statuss, None), (200, "html")]
    pieprasijumi, miegi = _uzstadit(monkeypatch, _lapas(3), atbildes)
    rez = crawl_section(START, IPHONE)
    assert len(pieprasijumi) == 2  # trešo lapu vairs neprasa
    assert rez.stop_reason == "blocked"
    assert [x.ad_id for x in rez.listings] == [11, 12]  # kas jau savākts, paliek
    assert rez.pages == 1


@pytest.mark.parametrize("atbilde", [(404, None), (500, None), (None, None)])
def test_crawl_solis5_citas_kludas(monkeypatch, atbilde):
    # (None, None) = tīkla kļūda: nav interneta, timeout
    atbildes = [(200, "html"), atbilde, (200, "html")]
    pieprasijumi, miegi = _uzstadit(monkeypatch, _lapas(3), atbildes)
    rez = crawl_section(START, IPHONE)
    assert len(pieprasijumi) == 2
    assert rez.stop_reason == "error"
    assert [x.ad_id for x in rez.listings] == [11, 12]


def test_crawl_solis6_lapas_struktura_mainijusies(monkeypatch):
    # parse_list_page met ValueError, ja lapā nav tabulas galvenes (sk. ss_list_parser.py);
    # ss.lv var atdot arī "200", bet ar pavisam citu lapu - crawler nedrīkst nokrist.
    lapas = [_lapa(1, 3), ValueError("nav galvenes")]
    pieprasijumi, miegi = _uzstadit(monkeypatch, lapas)
    rez = crawl_section(START, IPHONE)
    assert len(pieprasijumi) == 2
    assert rez.stop_reason == "error"
    assert [x.ad_id for x in rez.listings] == [11, 12]
    assert rez.pages == 1


def test_crawl_solis7_max_pages_aptur(monkeypatch):
    pieprasijumi, miegi = _uzstadit(monkeypatch, _lapas(10))
    rez = crawl_section(START, IPHONE, max_pages=2)
    assert len(pieprasijumi) == 2
    assert rez.pages == 2
    assert rez.stop_reason == "max_pages"


def test_crawl_solis7b_ja_lapas_beidzas_tiesi_uz_limita(monkeypatch):
    # Ir tiesi 2 lapas un limits ir 2 - tas nav "pārtraukts", bet "pabeigts".
    pieprasijumi, miegi = _uzstadit(monkeypatch, _lapas(2))
    rez = crawl_section(START, IPHONE, max_pages=2)
    assert rez.pages == 2
    assert rez.stop_reason == "done"


def test_crawl_solis8_saskaita_izlaistas_rindas(monkeypatch):
    pieprasijumi, miegi = _uzstadit(monkeypatch, _lapas(3, izlaistas=2))
    rez = crawl_section(START, IPHONE)
    assert rez.skipped_rows == 6  # 3 lapas pa 2
