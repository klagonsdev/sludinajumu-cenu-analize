"""Kategoriju iestatījumi: no kurienes sākt vākšanu (entry_urls) un kā saukt ss.lv tabulas kolonnas (columns)."""

from dataclasses import dataclass

BASE_URL = "https://www.ss.lv"

@dataclass(frozen=True)
class CategoryProfile:
    key: str                        # īss nosaukums programmai
    title: str                      # cilvēkam saprotams nosaukums
    columns: dict                   # sludinājuma kolonnas (modelis, gads, tilpums, cena, utt.) katrai preču kategorijai atšķirās
    entry_urls: tuple = ()          # adrese kur sāk meklēt crawleris, tuple jo adreses ir vairākas dažām kategorijām.

IPHONE = CategoryProfile(
    key="iphone",
    title="Apple iPhone",
    columns= {
        "Modelis": "model",
        "Apjoms, Gb": "memory_gb",
        "Stāv.": "condition",
        "Cena": "price"
        },
    entry_urls= (BASE_URL + "/lv/electronics/phones/mobile-phones/apple/",)
)

AUTO = CategoryProfile(
    key="auto",
    title="Vieglie Auto",
    columns={
        "Modelis": "model",
        "Gads": "year",
        "Tilpums": "engine",
        "Nobraukums": "mileage",
        "Cena": "price"
    },
    entry_urls= (BASE_URL + "/lv/transport/cars/alfa-romeo/",)
)