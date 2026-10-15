"""Datu struktūras, kas ceļo starp moduļiem"""

from dataclasses import dataclass, field
from typing import Optional

@dataclass(frozen=True)
class RawListing:                               # viena sludinājuma rinda
    ad_id: int
    url: str
    title: str
    region: Optional[str]
    fields: dict = field(default_factory=dict)  # lauki (modelis, nobraukums, gads utt.)


@dataclass(frozen=True)
class ListPage:                                 # visa lapa ar visām sludinājuma rindām
    listings: tuple                             # Rawlistings
    current_page: int
    next_url: Optional[str]
    skipped_rows: int = 0
