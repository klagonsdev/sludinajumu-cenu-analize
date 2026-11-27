"""Datu struktūras, kas ceļo starp moduļiem"""

from dataclasses import dataclass, field
from typing import Optional

@dataclass(frozen=True)
class RawListing:
    """Viena sludinājuma rinda no saraksta lapas, kā tā nolasīta."""
    ad_id: int
    url: str
    title: str
    region: Optional[str]
    fields: dict = field(default_factory=dict)  # lauki (modelis, nobraukums, gads utt.)


@dataclass(frozen=True)
class ListPage:
    """Viena nolasīta saraksta lapa ar tās sludinājumiem un nākamās lapas adresi."""
    listings: tuple                             # Rawlistings
    current_page: int
    next_url: Optional[str]
    skipped_rows: int = 0

@dataclass(frozen=True)
class CarListing:
    """Apstrādāts auto sludinājums analīzei, ko izveido clean.load_cars."""
    ad_id: int
    brand: str
    model: Optional[str]
    year: Optional[int]
    mileage_km: Optional[int]
    engine_l: Optional[float]
    fuel: Optional[str]
    price_eur: int
    price_note: Optional[str]   # maiņai vai None
    first_seen: str
    last_seen: str
    url: str

@dataclass(frozen=True)
class PhoneListing:
    """Apstrādāts iPhone sludinājums analīzei, ko izveido clean.load_phones."""
    ad_id: int
    model: Optional[str]
    memory_gb: Optional[int]
    condition: Optional[str]
    price_eur: int
    price_note: Optional[str]
    first_seen: str
    last_seen: str
    url: str