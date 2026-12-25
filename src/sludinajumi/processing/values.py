"""Vērtību pārveide: ss.lv teksts -> skaitļi.

Katrai funkcijai ir tests mapē tests/.
"""
from __future__ import annotations

from typing import Optional, Tuple


def parse_mileage(text: Optional[str]) -> Optional[int]:
    """Pārvērš nobraukuma tekstu veselā skaitlī (kilometros)."""
    if text is None or text == "-" or text == "":
        return None
    text = text.replace(",", "") # "1,000" -> "1000"; nobraukumā komats ir tūkstošu atdalītājs
    dalas = text.split()
    try:
        skaitlis = float(dalas[0]) # float, jo var būt decimāldaļa ("9.5 tūkst.")
    except ValueError:
        return None
    try:    # ja vārda tūkst. nav, otrās daļas nav un skaitlis paliek kā ir
        if dalas[1] == "tūkst.":
            skaitlis = skaitlis * 1000
    except IndexError:
        pass
    return round(skaitlis) # kilometri ir vesels skaitlis


def parse_engine(text: Optional[str]) -> Tuple[Optional[float], Optional[str]]:
    """Sadala dzinēja tekstu tilpumā (litros) un degvielas veidā."""
    if text is None or text == "-" or text == "":
        return None, None
    tilpums = None
    degviela = None
    text = text.replace(",", ".")
    if text == "E": # elektroauto. tilpuma nav, bet "degvielas" veids ir zināms
        return None, "electric"
    elif text[-1] == "D":   # pēdējais burts norāda degvielu, piemēram, 2.0D ir dīzelis
        degviela = "diesel"
        try:
            tilpums = float(text[:-1]) # text[:-1] ir tilpums bez burta
        except ValueError:
            return None, None
    elif text[-1] == "H":
        degviela = "hybrid"
        try:
            tilpums = float(text[:-1])
        except ValueError:
            return None, None
    else:
        degviela = "petrol"
        try:
            tilpums = float(text)
        except ValueError:
            return None, None
    return tilpums, degviela


def parse_price(text: Optional[str]) -> Tuple[Optional[int], Optional[str], bool]:
    """Sadala cenas tekstu trīs daļās: (summa eiro, piezīme, vai_pērk)."""
    summa = None
    piezime = None
    vai_perk = False
    if text is None or text == "-" or text == "":
        return None, None, False
    text = text.replace(",", "")
    if text.lower() == "pērku":
        vai_perk = True
    text = text.replace("€", " € ") # ss.lv raksta "5,990 €maiņai" bez atstarpes; atstarpes ap € ļauj split() atdalīt piezīmi
    dalas = text.split()
    try:
        summa = int(dalas[0])
    except ValueError:
        return None, None, vai_perk
    if len(dalas) > 2:  # pēc split() ir summa, € un piezīme, tāpēc piezīme ir trešā daļa
        piezime = dalas[2]

    return summa, piezime, vai_perk
