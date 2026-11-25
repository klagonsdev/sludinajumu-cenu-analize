"""Pārpublicēšanas ķēdes. No tabulas reposts saliek katra produkta sludinājumus pēc kārtas
un aprēķina, kā mainījusies cena un cik ilgi sludinājums bijis atkīvs."""

from datetime import date
from sludinajumi.analysis.prices import latest_day

def build_chains(pairs):
    """No pārpublicēšanas pāriem saliek ķēdes, piemēram, (1, 2) un (2, 3) kļūst par [1, 2, 3]."""
    nakamais = dict(pairs)      # {2: 3, 1: 2, 5: 6}
    jaunie = set(nakamais.values())     # {3, 2, 6}

    kedes = []
    for sakums in nakamais:     # pārbauda katru veco: 2, 1, 5
        if sakums in jaunie:    # 2 ir jaunais pārī (1, 2), tātad tas ir ķēdes vidus, nevis sākums
            continue
        kede = [sakums]
        pedejais = sakums
        while pedejais in nakamais:     # kamēr pēdējam ir nākamais sludinājums
            pedejais = nakamais[pedejais]       # pāriet uz nākamo
            kede.append(pedejais)
        kedes.append(kede)
    return kedes

def load_pairs(conn):
    """Nolasa visus pārpublicēšanas pārus (vecais, jaunais) no tabulas reposts."""
    return conn.execute("""SELECT old_ad_id, new_ad_id FROM reposts""").fetchall()

def chain_summary(conn, chain):
    """Vienai ķēdei atgriež vārdnīcu ar cenām, datumiem, cenas izmaiņu procentos un dienām pārdošanā."""
    cenas = []
    datumi = []

    for ad_id in chain:
        cena, pirma_diena, pedeja_diena, virsraksts, adrese, kategorija = conn.execute("""
                SELECT listings.price_eur, listings.first_seen, listings.last_seen,
                listings.title, listings.url, sections.category_key
                FROM listings
                JOIN sections ON sections.id = listings.section_id
                WHERE listings.ad_id = ?
        """, (ad_id,)).fetchone()
        # pēc cikla virsraksts, adrese, pedeja_diena un kategorija satur pēdējā (jaunākā) sludinājuma vērtības
        cenas.append(cena)
        datumi.append(pirma_diena)

    izmaina = (cenas[-1]-cenas[0])/cenas[0] * 100       # forumula procentuālu cenas izmaiņu aprēķināšanai
    dienas = (date.fromisoformat(pedeja_diena) - date.fromisoformat(datumi[0])).days    # datumu starpība ir timedelta, .days no tās paņem dienu skaitu

    return {
        "ads": chain,
        "prices": cenas,
        "dates": datumi,
        "change": izmaina,
        "days": dienas,
        "title": virsraksts,
        "url": adrese,
        "category": kategorija,
        "last_seen": pedeja_diena,
    }

def repost_chains(conn, only_changed=False, only_active=False):
    """Atgriež visu ķēžu kopsavilkumus, sakārtotus no lielākā cenas krituma līdz lielākajam pieaugumam.
    Ja only_changed ir True, ķēdes ar nemainītu cenu izlaiž.
    Ja only_active ir True, izlaiž ķēdes, kuru jaunākais sludinājums nav redzēts pēdējā vākšanā."""
    pairs = load_pairs(conn)
    chains = build_chains(pairs)
    jaunaka_diena = latest_day(conn)

    summaries = []
    for chain in chains:
        kopsavilkums = chain_summary(conn, chain)
        if only_changed and kopsavilkums["change"] == 0:
            continue
        if only_active and kopsavilkums["last_seen"] != jaunaka_diena:
            continue
        summaries.append(kopsavilkums)

    return sorted(summaries, key=lambda r: r["change"]) #sakārto pēc cenas krituma
    