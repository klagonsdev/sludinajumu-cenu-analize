"""Darba testi vākšanas modulim (4.1. sadaļa). Testu numuri atbilst tabulai 4.1.1."""

import pytest
from pathlib import Path

from sludinajumi.collector import crawler
from sludinajumi.collector.ss_list_parser import parse_list_page
from sludinajumi.config.categories import IPHONE

# īstas ss.lv servera atbildes
IPHONE_LAPA = Path("tests/fixtures/ss_iphone_lapa.html").read_text(encoding="utf-8")
PEDEJA_LAPA = Path("tests/fixtures/ss_iphone_pedeja_lapa.html").read_text(encoding="utf-8")

SAKUMS = "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/" # iPhone sadaļas pirmās lapas adrese, tāda pati kā konfigurācijas failā

def test_lapas_sludinajumi():
    """1. tests, M1-2 2. līdz 4. punkts. No saglabātas īstas ss.lv lapas nolasa visus 30 sludinājumus ar numuru, adresi, virsrakstu, reģionu un laukiem."""
    lapa = parse_list_page(IPHONE_LAPA, IPHONE)
    assert len(lapa.listings) == 30
    assert lapa.skipped_rows == 0
    pirmais = lapa.listings[0]
    assert pirmais.ad_id == 58398041
    assert pirmais.url == "https://www.ss.lv/msg/lv/electronics/phones/mobile-phones/apple/iphone-15-pro-max/cccxmf.html"
    assert "Pārdodu Apple iPhone 15 Pro Max" in pirmais.title
    assert pirmais.region == "Rīgas rajons"
    assert pirmais.fields == {"model": "iPhone 15 Pro Max", "memory_gb": "256", "condition": "lietota", "price": "430 €"}
    perku = lapa.listings[5]
    assert perku.fields["memory_gb"] == "-"
    assert perku.fields["condition"] == "-"
    assert perku.fields["price"] == "pērku"


def test_nav_tabulas_galvenes():
    """2. tests, M1-2 1. punkts. Lapa bez tabulas galvenes rada nolasīšanas kļūdu."""
    with pytest.raises(ValueError):
        parse_list_page("<html><body></body></html>", IPHONE) # lapa bez galvenes


def test_bojatas_rindas():
    """3. tests, M1-2 5. punkts. Rindu bez saites un rindu ar nepareizu šūnu skaitu izlaiž."""
    html = Path("tests/fixtures/bojatas_rindas.html").read_text(encoding="utf-8")
    lapa = parse_list_page(html, IPHONE)
    assert len(lapa.listings) == 30
    assert lapa.skipped_rows == 2


def test_nakama_lapa():
    """4. tests, M1-2 6. punkts. No 1. lapas nolasa 2. lapas adresi."""
    lapa = parse_list_page(IPHONE_LAPA, IPHONE)
    assert lapa.current_page == 1
    assert lapa.next_url == "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/page2.html"


def test_pedeja_lapa():
    """5. tests, M1-2 6. punkts. Pēdējā lapā, kur saite Nākamie ved uz 1. lapu, nākamās lapas nav."""
    lapa = parse_list_page(PEDEJA_LAPA, IPHONE)
    assert lapa.current_page == 47
    assert lapa.next_url is None


def test_divas_lapas():
    """6. tests, M1-1 3. līdz 5. punkts un M1-3 1. punkts. Divu lapu sadaļu savāc līdz galam ar beigu iemeslu done."""
    def neista_ielade(url): # atdarina fetch_page, bet nesūta pieprasījumu uz ss.lv
        if url == SAKUMS:
            return 200, IPHONE_LAPA
        else:
            return 200, PEDEJA_LAPA

    rezultats = crawler.crawl_section(SAKUMS, IPHONE, pause_s=0, fetch=neista_ielade)
    assert rezultats.stop_reason == "done"
    assert rezultats.pages == 2
    assert len(rezultats.listings) == 35


def test_bloketa_piekluve():
    """7. tests, M1-3 1. punkts. Ja ss.lv atbild ar kodu 403, vākšana beidzas ar blocked."""
    def neista_ielade(url):
        return 403, None

    rezultats = crawler.crawl_section(SAKUMS, IPHONE, pause_s=0, fetch=neista_ielade)
    assert rezultats.stop_reason == "blocked"
    assert rezultats.pages == 0
    assert len(rezultats.listings) == 0


def test_kluda_otraja_lapa():
    """8. tests, M1-3 1. un 3. punkts. Kļūda otrajā lapā beidz vākšanu ar error, bet pirmās lapas sludinājumi netiek pazaudēti."""
    def neista_ielade(url):
        if url == SAKUMS:
            return 200, IPHONE_LAPA
        else:
            return 200, "<html><body></body></html>" # lapa bez galvenes

    rezultats = crawler.crawl_section(SAKUMS, IPHONE, pause_s=0, fetch=neista_ielade)
    assert rezultats.stop_reason == "error"
    assert rezultats.pages == 1
    assert len(rezultats.listings) == 30


def test_lapu_robeza():
    """9. tests, M1-1 4. un 5. punkts un M1-3 1. punkts. Sasniedzot lapu robežu, vākšana beidzas ar max_pages."""
    def neista_ielade(url):
        return 200, IPHONE_LAPA

    rezultats = crawler.crawl_section(SAKUMS, IPHONE, pause_s=0, max_pages=1, fetch=neista_ielade)
    assert rezultats.stop_reason == "max_pages"
    assert rezultats.pages == 1
    assert len(rezultats.listings) == 30