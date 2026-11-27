"""Kategoriju iestatījumi: no kurienes sākt vākšanu (entry_urls) un kā saukt ss.lv tabulas kolonnas (columns)."""

from dataclasses import dataclass

BASE_URL = "https://www.ss.lv"

@dataclass(frozen=True)
class CategoryProfile:
    """Vienas kategorijas iestatījumi, kur sākt vākšanu un kā saucas ss.lv kolonnas."""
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
    entry_urls=(
        BASE_URL + "/lv/transport/cars/audi/",
        BASE_URL + "/lv/transport/cars/bmw/",
        BASE_URL + "/lv/transport/cars/ford/",
        BASE_URL + "/lv/transport/cars/mercedes/",
        BASE_URL + "/lv/transport/cars/nissan/",
        BASE_URL + "/lv/transport/cars/opel/",
        BASE_URL + "/lv/transport/cars/porsche/",
        BASE_URL + "/lv/transport/cars/skoda/",
        BASE_URL + "/lv/transport/cars/toyota/",
        BASE_URL + "/lv/transport/cars/volkswagen/",
        BASE_URL + "/lv/transport/cars/volvo/",
    )
)