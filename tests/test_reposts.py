"""Testi src/sludinajumi/analysis/reposts.py (pārpublicēšanas noteikšana).

Noteikumi (2026-10-30, izvēlēti pēc manuāli novērtētiem pāriem):
  Vecais sludinājums A nav redzēts vismaz 2 dienas (skaitot no jaunākās dienas datubāzē),
  jaunais B tajā pašā sadaļā parādās 0 līdz 3 dienas pēc A pēdējās redzēšanas
  un vēlāk nekā A (B first_seen ir lielāks par A first_seen),
  abi der analīzei (exclude_reason ir NULL).
  Auto     jāsakrīt modelim, gadam, dzinēja tilpumam un degvielai, nobraukuma starpība līdz 2000 km,
           abiem nobraukums vismaz 1000 km, virsrakstu līdzība vismaz 0,50.
           Ja kandidāti ir vairāki, izvēlas vislīdzīgāko, katru sludinājumu izmanto tikai vienreiz.
  iPhone   jāsakrīt modelim, atmiņai un stāvoklim, krāsas un akumulatora % nedrīkst būt pretrunā,
           virsrakstu līdzība vismaz 0,90. Ja kandidāti ir vairāki, pāri neveido (tirgotāju veidnes).
  Reģionu nesalīdzina, jo pie 0,90 tas izmeta tikai vienu pāri, kas visticamāk bija tas pats telefons.

"""
import pytest

from sludinajumi.analysis import reposts
from sludinajumi.common.models import RawListing
from sludinajumi.processing import clean
from sludinajumi.storage import db

AUDI_URL = "https://www.ss.lv/lv/transport/cars/audi/"
BMW_URL = "https://www.ss.lv/lv/transport/cars/bmw/"
APPLE_URL = "https://www.ss.lv/lv/electronics/phones/mobile-phones/apple/"


def _auto(ad_id, title, model="A6", year="2015", engine="2.0D", mileage="200 tūkst.", price="10,000 €", marka="audi"):
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/lv/transport/cars/{marka}/x/{ad_id}.html",
                      title=title, region=None,
                      fields={"model": model, "year": year, "engine": engine, "mileage": mileage, "price": price})


def _tel(ad_id, title, model="iPhone 13", memory="128", condition="lietota", price="300 €", region="Rīga"):
    return RawListing(ad_id=ad_id, url=f"https://www.ss.lv/msg/lv/electronics/phones/mobile-phones/apple/x/{ad_id}.html",
                      title=title, region=region,
                      fields={"model": model, "memory_gb": memory, "condition": condition, "price": price})


def _redzets(conn, section_id, sludinajums, no, lidz):
    """Saglabā sludinājumu tā, it kā tas būtu redzēts no oktobra dienas `no` līdz dienai `lidz`."""
    db.save_listings(conn, section_id, [sludinajums], f"2026-10-{no}")
    if lidz != no:
        db.save_listings(conn, section_id, [sludinajums], f"2026-10-{lidz}")


def _pari(saraksts):
    """No kandidātiem (old, new, virsraksts, virsraksts) atstāj tikai (old, new)."""
    return {(k[0], k[1]) for k in saraksts}


# ---------------------------------------------------------------- 1. solis: virsrakstu līdzība
def test_reposts_solis1_vienadi_virsraksti():
    assert reposts.title_similarity("Pārdodu Opel Vivaro 1.6d", "Pārdodu Opel Vivaro 1.6d") == 1.0


def test_reposts_solis1b_lielie_un_mazie_burti_nav_svarigi():
    assert reposts.title_similarity("BMW 320D Touring", "bmw 320d touring") == 1.0


def test_reposts_solis1c_pilnigi_atskirigi():
    assert reposts.title_similarity("abc", "xyz") == 0.0


def test_reposts_solis1d_formula():
    # difflib: 2 * (sakritušo simbolu skaits) / (abu virsrakstu garumu summa) = 2 * 3 / 8
    assert reposts.title_similarity("abcd", "abce") == pytest.approx(0.75)


def test_reposts_solis1e_tukss_virsraksts_nav_lidzigs():
    # Divi tukši virsraksti difflib skatījumā ir "vienādi" (1.0), bet tas nenozīmē, ka tas ir tas pats auto.
    assert reposts.title_similarity(None, "abc") == 0.0
    assert reposts.title_similarity("", "") == 0.0
    assert reposts.title_similarity(None, None) == 0.0


def test_reposts_solis1f_ists_piemers():
    # 2. paraugā pāris 21 (Opel Vivaro), ko tu novērtēji ar "jā"
    a = "Продаю машину 2.5Cdti, виньета не требуется, новые диски, резина+зимняя рези"
    b = "Продаю Opel vivaro 2.5Cdti, винету не надо, длинная база, в комплекте 4колес"
    assert reposts.title_similarity(a, b) == pytest.approx(0.434, abs=0.001)


# ---------------------------------------------------------------- 2. solis: krāsas un akumulators virsrakstā
def test_reposts_solis2_krasa():
    assert reposts.colors("Apple iPhone 15 Pro Max 256Gb – Natural Titanium") == {"natural"}
    assert reposts.colors("iPhone 11 Pro - 64 GB Midnight Green . Jauns") == {"midnight", "green"}


def test_reposts_solis2b_krasa_lielie_burti_un_gray():
    assert reposts.colors("IPHONE 13 BLACK") == {"black"}
    assert reposts.colors("Space Gray") == {"grey"}  # gray un grey ir viena krāsa
    assert reposts.colors("Space Grey") == {"grey"}


def test_reposts_solis2c_krasa_tikai_veseli_vardi():
    # "redzams" satur "red", "Blackberry" satur "black", bet tās nav krāsas
    assert reposts.colors("Skrāpējumi nav redzami, kā Blackberry") == set()


def test_reposts_solis2d_krasas_nav():
    assert reposts.colors("Pārdodu iPhone 13 ar 128Gb atmiņu") == set()
    assert reposts.colors(None) == set()


def test_reposts_solis2e_akumulators():
    assert reposts.battery("IPhone 14 Pro Max, 256Gb, Battery - 100%") == {100}
    assert reposts.battery("Батарея 85%. Как новый") == {85}
    assert reposts.battery("akumulators 91 %") == {91}  # ar atstarpi pirms %


def test_reposts_solis2f_akumulators_tikai_50_lidz_100():
    # 20% nevar būt akumulatora veselība, tā drīzāk ir atlaide
    assert reposts.battery("Atlaide 20% līdz piektdienai") == set()


def test_reposts_solis2g_akumulatora_nav():
    assert reposts.battery("Pārdodu iPhone 13") == set()
    assert reposts.battery(None) == set()


# ---------------------------------------------------------------- 3. solis: pretruna starp telefonu virsrakstiem
def test_reposts_solis3_dazadas_krasas_ir_pretruna():
    a = "Продаю мобильный телефон Apple iPhone SE 2020 - 64 GB Red . Оригинальный. Можно проверить"
    b = "Продаю мобильный телефон Apple iPhone SE 2020 - 64 GB Black . Оригинальный. Можно проверить"
    assert reposts.phone_conflict(a, b) is True


def test_reposts_solis3b_vienada_krasa_nav_pretruna():
    assert reposts.phone_conflict("iPhone 15 Natural Titanium", "iPhone 15 Pro natural titanium") is False


def test_reposts_solis3c_krasa_tikai_viena_nav_pretruna():
    assert reposts.phone_conflict("iPhone SE Black", "iPhone SE 2020 64 GB") is False


def test_reposts_solis3d_akumulators_atskiras():
    a = "Pārdodu iPhone 14 128Gb ar 100% battery health. Ļoti labā stāvoklī"
    b = "Pārdodu iPhone 14 128Gb ar 83% battery health. Ļoti labā stāvoklī"
    assert reposts.phone_conflict(a, b) is True


def test_reposts_solis3e_akumulators_par_1_nav_pretruna():
    # dažās dienās akumulatora veselība var samazināties par 1 %
    assert reposts.phone_conflict("Battery 90%", "Baterija 89%") is False


def test_reposts_solis3f_nekas_nav_zinams():
    assert reposts.phone_conflict("Pārdodu iPhone", "Pārdodu iPhone 13") is False


# ---------------------------------------------------------------- 4. un 5. solis: kandidāti no datubāzes
@pytest.fixture
def conn():
    """Datubāze, kurā jaunākā diena ir 2026-10-25. Katram gadījumam savs modelis, lai tie nesajauktos."""
    c = db.connect(":memory:")
    audi = db.add_section(c, "auto", "Vieglie Auto", "audi", AUDI_URL)
    bmw = db.add_section(c, "auto", "Vieglie Auto", "bmw", BMW_URL)
    apple = db.add_section(c, "iphone", "Apple iPhone", "apple", APPLE_URL)

    # --- auto, kas jāatrod
    _redzets(c, audi, _auto(101, "Audi A6 vecais", model="A6"), 17, 20)
    _redzets(c, audi, _auto(102, "Audi A6 jaunais", model="A6", mileage="201 tūkst."), 21, 25)
    _redzets(c, audi, _auto(125, "Q3 vecais", model="Q3", mileage="200 tūkst."), 17, 20)
    _redzets(c, audi, _auto(126, "Q3 jaunais", model="Q3", mileage="202 tūkst."), 21, 25)   # starpība tieši 2000 km
    _redzets(c, audi, _auto(145, "Q7 vecais", model="Q7"), 17, 20)
    _redzets(c, audi, _auto(146, "Q7 jaunais", model="Q7"), 23, 25)                        # pēc 3 dienām
    _redzets(c, audi, _auto(147, "A1 vecais", model="A1"), 17, 20)
    _redzets(c, audi, _auto(148, "A1 jaunais", model="A1"), 20, 25)                        # tajā pašā dienā
    # --- auto, kas nav jāatrod
    _redzets(c, audi, _auto(111, "A4 2015", model="A4", year="2015"), 17, 20)
    _redzets(c, audi, _auto(112, "A4 2016", model="A4", year="2016"), 21, 25)              # cits gads
    _redzets(c, audi, _auto(121, "A3 200", model="A3", mileage="200 tūkst."), 17, 20)
    _redzets(c, audi, _auto(122, "A3 203", model="A3", mileage="203 tūkst."), 21, 25)      # 3000 km starpība
    _redzets(c, audi, _auto(131, "A5 2.0", model="A5", engine="2.0D"), 17, 20)
    _redzets(c, audi, _auto(132, "A5 3.0", model="A5", engine="3.0D"), 21, 25)             # cits dzinējs
    _redzets(c, audi, _auto(133, "A5 benzīns", model="S5", engine="2.0"), 17, 20)
    _redzets(c, audi, _auto(134, "A5 dīzelis", model="S5", engine="2.0D"), 21, 25)         # cita degviela
    _redzets(c, audi, _auto(141, "Q5 vecais", model="Q5"), 17, 20)
    _redzets(c, audi, _auto(142, "Q5 jaunais", model="Q5"), 24, 25)                        # pēc 4 dienām
    _redzets(c, audi, _auto(151, "A7 vecais", model="A7"), 17, 24)                         # pazudis tikai 1 dienu
    _redzets(c, audi, _auto(152, "A7 jaunais", model="A7"), 25, 25)
    _redzets(c, audi, _auto(161, "A8 pērku", model="A8", price="pērku"), 17, 20)          # izslēgts (buy)
    _redzets(c, audi, _auto(162, "A8 pārdodu", model="A8"), 21, 25)
    _redzets(c, audi, _auto(171, "TT jauns", model="TT", mileage="500"), 17, 20)          # jauni auto < 1000 km
    _redzets(c, audi, _auto(172, "TT jauns", model="TT", mileage="600"), 21, 25)
    _redzets(c, bmw, _auto(181, "A6 BMW sadaļā", model="A6", marka="bmw"), 21, 25)        # cita sadaļa nekā 101
    _redzets(c, audi, _auto(191, "S4 vienu dienu", model="S4"), 20, 20)                    # nedrīkst sapāroties ar sevi
    _redzets(c, audi, _auto(194, "RS4 vecais", model="RS4"), 20, 20)
    _redzets(c, audi, _auto(195, "RS4 jaunais", model="RS4"), 20, 25)                      # parādījās tajā pašā dienā kā vecais

    # --- telefoni, kas jāatrod
    _redzets(c, apple, _tel(301, "13 vecais", model="iPhone 13"), 17, 20)
    _redzets(c, apple, _tel(302, "13 jaunais", model="iPhone 13"), 21, 25)
    _redzets(c, apple, _tel(331, "14 Rīgā", model="iPhone 14", region="Rīga"), 17, 20)
    _redzets(c, apple, _tel(332, "14 Jelgavā", model="iPhone 14", region="Jelgava un raj."), 21, 25)  # reģionu nesalīdzina
    _redzets(c, apple, _tel(341, "15 bez atmiņas", model="iPhone 15", memory="-"), 17, 20)
    _redzets(c, apple, _tel(342, "15 bez atmiņas", model="iPhone 15", memory="-"), 21, 25)            # abiem NULL
    # --- telefoni, kas nav jāatrod
    _redzets(c, apple, _tel(311, "12 64", model="iPhone 12", memory="64"), 17, 20)
    _redzets(c, apple, _tel(312, "12 128", model="iPhone 12", memory="128"), 21, 25)      # cita atmiņa
    _redzets(c, apple, _tel(321, "11 lietota", model="iPhone 11", condition="lietota"), 17, 20)
    _redzets(c, apple, _tel(322, "11 jauns", model="iPhone 11", condition="jaun."), 21, 25)  # cits stāvoklis
    _redzets(c, apple, _tel(351, "16 pērku", model="iPhone 16", price="pērku"), 17, 20)   # izslēgts (buy)
    _redzets(c, apple, _tel(352, "16 pārdodu", model="iPhone 16"), 21, 25)
    _redzets(c, apple, _tel(361, "SE vecais", model="iPhone SE"), 17, 20)
    _redzets(c, apple, _tel(362, "SE jaunais", model="iPhone SE"), 24, 25)                # pēc 4 dienām
    _redzets(c, apple, _tel(371, "17 vecais", model="iPhone 17"), 20, 20)
    _redzets(c, apple, _tel(372, "17 jaunais", model="iPhone 17"), 20, 25)                # parādījās tajā pašā dienā kā vecais

    clean.process(c)
    yield c
    c.close()


def test_reposts_solis4_auto_kandidati(conn):
    assert _pari(reposts.car_candidates(conn)) == {(101, 102), (125, 126), (145, 146), (147, 148)}


def test_reposts_solis4b_auto_kandidats_ar_virsrakstiem(conn):
    # katrs kandidāts ir (vecais ad_id, jaunais ad_id, vecais virsraksts, jaunais virsraksts)
    assert (101, 102, "Audi A6 vecais", "Audi A6 jaunais") in reposts.car_candidates(conn)


def test_reposts_solis4c_tuksa_datubaze():
    c = db.connect(":memory:")
    assert reposts.car_candidates(c) == []
    assert reposts.phone_candidates(c) == []


def test_reposts_solis5_telefonu_kandidati(conn):
    assert _pari(reposts.phone_candidates(conn)) == {(301, 302), (331, 332), (341, 342)}


def test_reposts_solis5b_telefona_kandidats_ar_virsrakstiem(conn):
    assert (301, 302, "13 vecais", "13 jaunais") in reposts.phone_candidates(conn)


# ---------------------------------------------------------------- 6. solis: līdzība un pretrunas
def test_reposts_solis6_similar_pairs():
    kandidati = [(1, 2, "BMW 320d Touring", "BMW 320d Touring"), (3, 4, "abc", "xyz")]
    assert reposts.similar_pairs(kandidati, 0.5) == [(1, 2, 1.0)]  # atgriež (old, new, līdzība)


def test_reposts_solis6b_robeza_ieskaitot():
    # līdzība tieši 0,75 un robeža 0,75 -> pāris paliek ("vismaz")
    assert reposts.similar_pairs([(1, 2, "abcd", "abce")], 0.75) == [(1, 2, pytest.approx(0.75))]


def test_reposts_solis6c_remove_conflicts():
    kandidati = [(1, 2, "iPhone 13 Gold", "iPhone 13 Green"), (3, 4, "iPhone 13 Gold", "iPhone 13 gold")]
    assert reposts.remove_conflicts(kandidati) == [(3, 4, "iPhone 13 Gold", "iPhone 13 gold")]


# ---------------------------------------------------------------- 7. solis: ja kandidāti ir vairāki
def test_reposts_solis7_choose_best_viens_paris():
    assert set(reposts.choose_best([(1, 2, 0.8)])) == {(1, 2, 0.8)}


def test_reposts_solis7b_choose_best_vecajam_divi_jaunie():
    # vecajam 1 ir divi kandidāti, paliek vislīdzīgākais
    assert set(reposts.choose_best([(1, 2, 0.7), (1, 3, 0.9)])) == {(1, 3, 0.9)}


def test_reposts_solis7c_choose_best_jaunajam_divi_vecie():
    assert set(reposts.choose_best([(1, 3, 0.6), (2, 3, 0.95)])) == {(2, 3, 0.95)}


def test_reposts_solis7d_choose_best_kede_paliek():
    # 2 ir jaunais pirmajā pārī un vecais otrajā, tas nav konflikts
    assert set(reposts.choose_best([(1, 2, 0.9), (2, 3, 0.9)])) == {(1, 2, 0.9), (2, 3, 0.9)}


def test_reposts_solis7e_choose_best_aizstatais_atbrivo_vietu():
    # (1,2) ir labākais. Tāpēc (1,3) neder, un 3 paliek brīvs pārim (4,3).
    pari = [(1, 2, 0.95), (1, 3, 0.9), (4, 3, 0.6)]
    assert set(reposts.choose_best(pari)) == {(1, 2, 0.95), (4, 3, 0.6)}


def test_reposts_solis7f_drop_ambiguous():
    # telefoniem: ja vecajam vai jaunajam ir vairāki kandidāti, neviens no tiem netiek izmantots
    pari = [(1, 2, 1.0), (1, 3, 1.0), (4, 5, 0.95), (6, 7, 0.9), (8, 7, 0.92)]
    assert set(reposts.drop_ambiguous(pari)) == {(4, 5, 0.95)}


def test_reposts_solis7g_drop_ambiguous_kede_paliek():
    assert set(reposts.drop_ambiguous([(1, 2, 0.9), (2, 3, 0.9)])) == {(1, 2, 0.9), (2, 3, 0.9)}


# ---------------------------------------------------------------- 8. solis: viss kopā
def test_reposts_solis8_robezas():
    assert reposts.CAR_MIN_SIMILARITY == 0.50
    assert reposts.PHONE_MIN_SIMILARITY == 0.90


@pytest.fixture
def pilna():
    c = db.connect(":memory:")
    audi = db.add_section(c, "auto", "Vieglie Auto", "audi", AUDI_URL)
    apple = db.add_section(c, "iphone", "Apple iPhone", "apple", APPLE_URL)
    # auto pārpublicēts (vienāds teksts)
    _redzets(c, audi, _auto(401, "Pārdodu Audi A6 2.0 TDI, kopts", model="A6", price="10,000 €"), 17, 20)
    _redzets(c, audi, _auto(402, "Pārdodu Audi A6 2.0 TDI, kopts", model="A6", price="9,500 €"), 21, 25)
    # auto ar tiem pašiem laukiem, bet pilnīgi citu tekstu (līdzība 0,23)
    _redzets(c, audi, _auto(411, "Audi A4 ļoti labā stāvoklī, jauna TA", model="A4"), 17, 20)
    _redzets(c, audi, _auto(412, "Pārdošanā sports quattro ar svaigu apskati", model="A4"), 21, 25)
    # auto ķēde: 601 -> 602 -> 603
    _redzets(c, audi, _auto(601, "Q5 quattro, 2 atslēgas", model="Q5", price="8,000 €"), 17, 19)
    _redzets(c, audi, _auto(602, "Q5 quattro, 2 atslēgas", model="Q5", price="7,500 €"), 20, 22)
    _redzets(c, audi, _auto(603, "Q5 quattro, 2 atslēgas", model="Q5", price="7,000 €"), 23, 25)
    # telefons pārpublicēts
    _redzets(c, apple, _tel(501, "Pārdodu iPhone 13 128Gb ar 90% battery health", model="iPhone 13"), 17, 20)
    _redzets(c, apple, _tel(502, "Pārdodu iPhone 13 128Gb ar 90% battery health", model="iPhone 13"), 21, 25)
    # tirgotāja veidne ar citu krāsu (līdzība 0,94, bet krāsa pretrunā)
    _redzets(c, apple, _tel(511, "Продаю iPhone SE 2020 - 64 GB Red . Оригинальный. Можно проверить",
                            model="iPhone SE", memory="64"), 17, 20)
    _redzets(c, apple, _tel(512, "Продаю iPhone SE 2020 - 64 GB Black . Оригинальный. Можно проверить",
                            model="iPhone SE", memory="64"), 21, 25)
    # tirgotājs ar vairākiem vienādiem sludinājumiem (neviennozīmīgi)
    _redzets(c, apple, _tel(521, "Pārdodu iPhone X ar 64 gb lielu atmiņu", model="iPhone X", memory="64"), 17, 20)
    _redzets(c, apple, _tel(522, "Pārdodu iPhone X ar 64 gb lielu atmiņu", model="iPhone X", memory="64"), 21, 25)
    _redzets(c, apple, _tel(523, "Pārdodu iPhone X ar 64 gb lielu atmiņu", model="iPhone X", memory="64"), 21, 25)
    # telefons ar līdzību 0,62, kas ir zem 0,90
    _redzets(c, apple, _tel(531, "Pārdodu iPhone 12 ar 64gb atmiņu, lieliskā stāvoklī. Ekrāns vesels",
                            model="iPhone 12", memory="64"), 17, 20)
    _redzets(c, apple, _tel(532, "Pārdodu iPhone 12 64 GB, labā stāvoklī, ir kaste un lādētājs",
                            model="iPhone 12", memory="64"), 21, 25)
    clean.process(c)
    yield c
    c.close()


def _tabula(c):
    return {(r[0], r[1]) for r in c.execute("SELECT old_ad_id, new_ad_id FROM reposts").fetchall()}


def test_reposts_solis8b_find_reposts(pilna):
    assert reposts.find_reposts(pilna) == 4  # atgriež saglabāto pāru skaitu
    assert _tabula(pilna) == {(401, 402), (601, 602), (602, 603), (501, 502)}


def test_reposts_solis8c_lidziba_saglabata(pilna):
    reposts.find_reposts(pilna)
    assert pilna.execute("SELECT similarity FROM reposts WHERE old_ad_id = 401").fetchone() == (1.0,)


def test_reposts_solis8d_otra_reize_tas_pats(pilna):
    # pārus katru dienu aprēķina no jauna, rezultāts nedrīkst mainīties
    reposts.find_reposts(pilna)
    assert reposts.find_reposts(pilna) == 4
    assert _tabula(pilna) == {(401, 402), (601, 602), (602, 603), (501, 502)}


def test_reposts_solis8e_cenu_kede(pilna):
    # no tabulas reposts un listings var nolasīt visu cenu vēsturi: 8000 -> 7500 -> 7000
    reposts.find_reposts(pilna)
    rindas = pilna.execute(
        "SELECT vecais.price_eur, jaunais.price_eur FROM reposts "
        "JOIN listings AS vecais ON vecais.ad_id = reposts.old_ad_id "
        "JOIN listings AS jaunais ON jaunais.ad_id = reposts.new_ad_id "
        "WHERE reposts.old_ad_id IN (601, 602) ORDER BY reposts.old_ad_id"
    ).fetchall()
    assert rindas == [(8000, 7500), (7500, 7000)]
