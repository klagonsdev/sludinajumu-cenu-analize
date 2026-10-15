"""Testi ss_list_parser.py.
"""
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from sludinajumi.collector import ss_list_parser as p
from sludinajumi.config.categories import AUTO, IPHONE

BASE = "https://www.ss.lv"
FIXTURES = Path(__file__).parent / "fixtures"


def _soup(html):
    return BeautifulSoup(html, "html.parser")


def _rinda(html):
    """Viena <tr> rinda no HTML teksta (ielikta <table>, lai BeautifulSoup to saprastu kā tabulas rindu)."""
    return _soup("<table>" + html + "</table>").find("tr")


def _paraugs(nosaukums):
    return (FIXTURES / nosaukums).read_text(encoding="utf-8")


# ---------------------------------------------------------------- 1. solis: teksta sakopšana
def test_parser_solis1_clean_text():
    assert p.clean_text("  Audi   A6  ") == "Audi A6"
    assert p.clean_text("Audi\n\nA6") == "Audi A6"  # rindu pārnesumi -> viena atstarpe
    assert p.clean_text("210\xa0tūkst.") == "210 tūkst."  # \xa0 = HTML "&nbsp;" (nedalāmā atstarpe)
    assert p.clean_text("") == ""


# ---------------------------------------------------------------- 2. solis: lapas numurs no adreses
def test_parser_solis2_page_number():
    assert p.page_number("https://www.ss.lv/lv/transport/cars/audi/page2.html") == 2
    assert p.page_number("https://www.ss.lv/lv/transport/cars/audi/page94.html") == 94
    assert p.page_number("/lv/electronics/phones/mobile-phones/apple/page45.html") == 45
    # pirmajai lapai adresē nav /pageN.html
    assert p.page_number("https://www.ss.lv/lv/transport/cars/audi/") == 1


# ---------------------------------------------------------------- 3. solis: kolonnas pēc galvenes
GALVENE = """
<table><tr id="head_line">
  <td class="msg_column" colspan="3"><span>Sludinājumi</span> <a>datums</a></td>
  <td class="msg_column_td"><a>Modelis</a></td>
  <td class="msg_column_td"><a>Gads</a></td>
  <td class="msg_column_td"><a>Krāsa</a></td>
  <td class="msg_column_td"><a>Cena</a></td>
</tr></table>
"""


def test_parser_solis3_kolonnas_pec_galvenes():
    # "Krāsa" nav AUTO profilā -> None, bet vieta sarakstā saglabājas (lai kolonnas nesajūk)
    # Pirmā šūna (class="msg_column", nevis "msg_column_td") nav datu kolonna.
    assert p.column_fields(_soup(GALVENE), AUTO) == ["model", "year", None, "price"]


def test_parser_solis3b_ista_iphone_lapa():
    soup = _soup(_paraugs("ss_iphone_list.html"))
    assert p.column_fields(soup, IPHONE) == ["model", "memory_gb", "condition", "price"]


def test_parser_solis3c_nav_galvenes():
    # Ja ss.lv lapa izskatās citādi (nav tr#head_line), jāmet skaidra kļūda, nevis jāatdod tukšums.
    with pytest.raises(ValueError, match="head_line"):
        p.column_fields(_soup("<html><body><table></table></body></html>"), AUTO)


# ---------------------------------------------------------------- 4. solis: viena sludinājuma rinda
RINDA = """
<tr id="tr_58165891">
  <td class="msga2 pp0"></td>
  <td class="msga2"><a href="/msg/lv/x/cgkgbg.html"></a></td>
  <td class="msg2"><div class="d1"><a class="am" href="/msg/lv/x/cgkgbg.html">IPhone 17 Pro Max

512 GB</a></div><div class="ads_region">Daugavpils un raj.</div></td>
  <td class="msga2-o pp6"><a>iPhone 17 Pro Max</a></td>
  <td class="msga2-o pp6"><a>512</a></td>
  <td class="msga2-o pp6"><a>lietota</a></td>
  <td class="msga2-r pp6"><a>1,290 €</a></td>
</tr>
"""
LAUKI = ["model", "memory_gb", "condition", "price"]


def test_parser_solis4a_id_adrese_nosaukums():
    s = p.parse_row(_rinda(RINDA), LAUKI, BASE)
    assert s.ad_id == 58165891  # skaitlis (int), nevis teksts
    assert s.url == "https://www.ss.lv/msg/lv/x/cgkgbg.html"  # pilna adrese
    assert s.title == "IPhone 17 Pro Max 512 GB"  # sakopts ar clean_text


def test_parser_solis4b_regions():
    assert p.parse_row(_rinda(RINDA), LAUKI, BASE).region == "Daugavpils un raj."
    bez_regiona = RINDA.replace('<div class="ads_region">Daugavpils un raj.</div>', "")
    assert p.parse_row(_rinda(bez_regiona), LAUKI, BASE).region is None


def test_parser_solis4c_lauki():
    s = p.parse_row(_rinda(RINDA), LAUKI, BASE)
    # datu šūnām klase ir "msga2-o" vai "msga2-r" (cenai reizēm ir -r)
    assert s.fields == {"model": "iPhone 17 Pro Max", "memory_gb": "512", "condition": "lietota", "price": "1,290 €"}


def test_parser_solis4d_ignoreta_kolonna():
    # None laukā = kolonna, kuru neglabājam (sk. 3. soli)
    s = p.parse_row(_rinda(RINDA), ["model", None, "condition", "price"], BASE)
    assert s.fields == {"model": "iPhone 17 Pro Max", "condition": "lietota", "price": "1,290 €"}


def test_parser_solis4e_bojata_rinda_dod_none():
    # šūnu skaits neatbilst galvenei -> rindu nevar droši nolasīt -> None (crawler to saskaitīs kā izlaistu)
    assert p.parse_row(_rinda(RINDA), ["model", "memory_gb", "price"], BASE) is None
    # nav nosaukuma saites a.am -> None
    bez_saites = RINDA.replace('class="am"', 'class="cits"')
    assert p.parse_row(_rinda(bez_saites), LAUKI, BASE) is None


# ---------------------------------------------------------------- 5. solis: nākamās lapas saite
def test_parser_solis5a_nakamie():
    html = """<div>
      <a class="navi" href="/lv/x/page45.html"> Iepriekšējie</a>
      <a class="navi" href="/lv/x/page2.html">2</a>
      <a class="navi" href="/lv/x/page3.html">3</a>
      <a class="navi" href="/lv/x/page2.html">Nākamie </a>
      <button class="navia">1</button></div>"""
    # tikai saite ar tekstu "Nākamie" (nevis "Iepriekšējie" vai cipari)
    assert p.next_page_url(_soup(html), 1, BASE) == "https://www.ss.lv/lv/x/page2.html"


def test_parser_solis5b_pedeja_lapa():
    # Uz pēdējās lapas "Nākamie" ved atpakaļ uz sākumu -> tā nav nākamā lapa
    html = """<div><a class="navi" href="/lv/x/">Iepriekšējie</a>
      <a class="navi" href="/lv/x/">Nākamie</a><button class="navia">2</button></div>"""
    assert p.next_page_url(_soup(html), 2, BASE) is None


def test_parser_solis5c_nav_saites():
    assert p.next_page_url(_soup("<div><p>tikai viena lapa</p></div>"), 1, BASE) is None
