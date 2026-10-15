"""Lapu ielāde no ss.lv."""
from __future__ import annotations

from typing import Optional, Tuple

import requests

USER_AGENT = "sludinajumu-analize/0.1 (LU kvalifikacijas darbs)"
TIMEOUT_S = 15


def fetch_page(url: str) -> Tuple[Optional[int], Optional[str]]:
    """Ielādē vienu lapu. Atgriež (statusa kods, HTML teksts).
    Statusa kodu atgriež, lai crawler varētu atšķirt error (404) no pieprasījuma aizlieguma (403, 429), kad jāapstājas.
    """
    try:
        atbilde = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT_S)
    except requests.exceptions.RequestException:
        return None, None
    if atbilde.status_code == 200:
        return atbilde.status_code, atbilde.text
    else:
        return atbilde.status_code, None