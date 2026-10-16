"""parse_list_page - savieno visas ss_list_parser funkcijas vienā.
"""
from pathlib import Path

import pytest

from sludinajumi.collector import ss_list_parser as p
from sludinajumi.common.models import ListPage, RawListing
from sludinajumi.config.categories import AUTO, IPHONE

FIXTURES = Path(__file__).parent / "fixtures"

# Maza, pašu izveidota lapa ar visām situācijām:
#   - galvene ar 3 kolonnām (Modelis, Gads, Cena), kas ir AUTO profilā
#   - divi parasti sludinājumi (tr_111, tr_222)
#   - reklāmas rinda tr_bnr_712 starp tiem - tā NAV sludinājums
#   - saite "Nākamie" uz 3. lapu un poga ar pašreizējo lapas numuru 2
MAZA_LAPA = """<html><body><table>
<tr id="head_line">
  <td class="msg_column">Sludinājumi</td>
  <td class="msg_column_td">Modelis</td><td class="msg_column_td">Gads</td><td class="msg_column_td">Cena</td>
</tr>
<tr id="tr_111">
  <td class="msg2"><a class="am" href="/msg/a.html">Pirmais auto</a></td>
  <td class="msga2-o">A4</td><td class="msga2-o">2010</td><td class="msga2-r">5,000 €</td>
</tr>
<tr id="tr_bnr_712"><td>reklāma</td></tr>
<tr id="tr_222">
  <td class="msg2"><a class="am" href="/msg/b.html">Otrais auto</a><div class="ads_region">Rīga</div></td>
  <td class="msga2-o">A6</td><td class="msga2-o">2015</td><td class="msga2-r">9,500 €</td>
</tr>
</table>
<a class="navi" href="/lv/x/page3.html">Nākamie</a>
<button class="navia">2</button>
</body></html>"""

BOJATA_RINDA = """<tr id="tr_333">
  <td class="msg2"><a class="am" href="/msg/c.html">Bojāts</a></td>
  <td class="msga2-o">A3</td><td class="msga2-r">1,000 €</td>
</tr>"""


def test_parser_solis6a_atgriez_listpage():
    lapa = p.parse_list_page(MAZA_LAPA, AUTO)
    assert isinstance(lapa, ListPage)
    assert isinstance(lapa.listings, tuple)  # tuple, nevis list
    assert all(isinstance(x, RawListing) for x in lapa.listings)


def test_parser_solis6b_sludinajumi_bez_reklamas():
    lapa = p.parse_list_page(MAZA_LAPA, AUTO)
    # reklāmas rinda tr_bnr_712 izlaista un NETIEK skaitīta kā bojāta
    assert [x.ad_id for x in lapa.listings] == [111, 222]
    assert lapa.skipped_rows == 0
    pirmais = lapa.listings[0]
    assert pirmais.url == "https://www.ss.lv/msg/a.html"  # base_url pēc noklusējuma ir BASE_URL
    assert pirmais.fields == {"model": "A4", "year": "2010", "price": "5,000 €"}
    assert lapa.listings[1].region == "Rīga"


def test_parser_solis6c_lapas_numurs_un_nakama_lapa():
    lapa = p.parse_list_page(MAZA_LAPA, AUTO)
    assert lapa.current_page == 2  # no <button class="navia">2</button>
    assert lapa.next_url == "https://www.ss.lv/lv/x/page3.html"


def test_parser_solis6d_bez_pogas_ir_pirma_lapa():
    bez_pogas = MAZA_LAPA.replace('<button class="navia">2</button>', "")
    assert p.parse_list_page(bez_pogas, AUTO).current_page == 1


def test_parser_solis6e_bojata_rinda_tiek_saskaitita():
    ar_bojatu = MAZA_LAPA.replace("</table>", BOJATA_RINDA + "</table>")
    lapa = p.parse_list_page(ar_bojatu, AUTO)
    assert [x.ad_id for x in lapa.listings] == [111, 222]  # bojātā rinda nav sarakstā
    assert lapa.skipped_rows == 1                           # bet ir saskaitīta


def test_parser_solis6f_nav_galvenes():
    with pytest.raises(ValueError, match="head_line"):
        p.parse_list_page("<html><body><table></table></body></html>", AUTO)


def test_parser_solis6g_ista_iphone_lapa():
    html = (FIXTURES / "ss_iphone_list.html").read_text(encoding="utf-8")
    lapa = p.parse_list_page(html, IPHONE)
    assert [x.ad_id for x in lapa.listings] == [58165891, 58165885, 55802794]
    assert lapa.listings[0].fields == {
        "model": "iPhone 17 Pro Max",
        "memory_gb": "512",
        "condition": "lietota",
        "price": "1,290 €",
    }
    assert lapa.listings[0].region == "Daugavpils un raj."
    assert lapa.current_page == 1
    assert lapa.next_url == "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/page2.html"
    assert lapa.skipped_rows == 0
