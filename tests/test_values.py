"""Testi src/sludinajumi/processing/values.py"""
import pytest

from sludinajumi.processing.values import parse_engine, parse_mileage, parse_price


# ---------------------------------------------------------------- 1. solis: cena
@pytest.mark.parametrize("teksts, sagaidams", [
    ("11,900 €", (11900, None, False)),        # 13 302 sludinājumi šādā formā
    ("450 €", (450, None, False)),
    ("123,456 €", (123456, None, False)),
    ("pērku", (None, None, True)),             # 937 sludinājumi
    ("Pērku", (None, None, True)),
    ("-", (None, None, False)),
    ("", (None, None, False)),
    (None, (None, None, False)),
    ("300 € maiņai", (300, "maiņai", False)),  # ar atstarpi
])
def test_values_solis1_cena_jau_strada(teksts, sagaidams):
    assert parse_price(teksts) == sagaidams


@pytest.mark.parametrize("teksts, sagaidams", [
    ("5,990 €maiņai", (5990, "maiņai", False)),     # JAUNS: ss.lv atstarpi neliek; 1 086 sludinājumi
    ("12,990 €maiņai", (12990, "maiņai", False)),   # JAUNS
])
def test_values_solis1b_cena_mainai_bez_atstarpes(teksts, sagaidams):
    assert parse_price(teksts) == sagaidams


# ---------------------------------------------------------------- 2. solis: dzinējs
@pytest.mark.parametrize("teksts, sagaidams", [
    ("2.0D", (2.0, "diesel")),     # 16 747 sludinājumi šādā formā
    ("1,6D", (1.6, "diesel")),
    ("1.6", (1.6, "petrol")),
    ("1.8H", (1.8, "hybrid")),
    ("-", (None, None)),
    ("", (None, None)),
    (None, (None, None)),
])
def test_values_solis2_dzinejs_jau_strada(teksts, sagaidams):
    assert parse_engine(teksts) == sagaidams


def test_values_solis2b_elektroauto():
    # JAUNS: ss.lv elektroauto tilpuma vietā raksta "E" (417 sludinājumi).
    # Tilpuma elektroauto nav, bet degvielas veids ir zināms.
    assert parse_engine("E") == (None, "electric")


# ---------------------------------------------------------------- 3. solis: nobraukums
@pytest.mark.parametrize("teksts, sagaidams", [
    ("210 tūkst.", 210000),    # 18 253 sludinājumi šādā formā
    ("15 tūkst.", 15000),
    ("1000 tūkst.", 1000000),
    ("85", 85),                # mazs nobraukums bez "tūkst."
    ("-", None),
    ("", None),
    (None, None),
])
def test_values_solis3_nobraukums_jau_strada(teksts, sagaidams):
    assert parse_mileage(teksts) == sagaidams


@pytest.mark.parametrize("teksts, sagaidams", [
    ("9.5 tūkst.", 9500),      # JAUNS: decimāldaļa tūkstošos (73 sludinājumi)
    ("7.4 tūkst.", 7400),      # JAUNS
    ("1,000", 1000),           # JAUNS: komats ir tūkstošu atdalītājs, kā cenā (8 sludinājumi)
    ("2,500", 2500),           # JAUNS
])
def test_values_solis3b_nobraukums_decimalskaitlis_un_komats(teksts, sagaidams):
    assert parse_mileage(teksts) == sagaidams


def test_values_solis3c_nobraukums_vienmer_vesels_skaitlis():
    # Kilometri ir vesels skaitlis, arī ja tekstā bija decimāldaļa.
    assert isinstance(parse_mileage("9.5 tūkst."), int)
