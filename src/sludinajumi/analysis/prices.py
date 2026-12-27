"""Segmentu cenas. Sagrupē dienā aktīvos sludinājumus segmentos un katram
aprēķina sludinājumu skaitu, kvartiles un mediānu."""

import statistics
from sludinajumi.processing.clean import load_cars, load_phones

# mazākais sludinājumu skaits segmentā, no kura vēl ir jēga rēķināt mediānu
MIN_LISTINGS = 5

def quartiles(prices):
    """Atgriež cenu 1. kvartili, mediānu un 3. kvartili."""
    # n=4 sadala cenas četrās daļās, inclusive
    # aprēķina kvartiles tikai no esošajām cenām
    q = statistics.quantiles(prices, n=4, method="inclusive")
    return (q[0], q[1], q[2])

def active_on(listings, day):
    """Atgriež sludinājumus, kas bija aktīvi dotajā dienā
    (first_seen <= diena <= last_seen)."""
    rez = []
    for listing in listings:
        # ISO datumus var salīdzināt kā tekstu,
        # jo 2026-12-01 ir mazāks par 2026-12-15
        if listing.first_seen <= day <= listing.last_seen:
            rez.append(listing)
    return rez

def car_segments(cars):
    """Sagrupē auto cenas pēc segmenta (marka, modelis, gads).
    Auto bez modeļa vai gada izlaiž."""
    segmenti = {}
    for car in cars:
        if not car.model or not car.year:
            continue
        atslega = (car.brand, car.model, car.year)
        # jaunam segmentam izveido tukšu cenu sarakstu
        if atslega not in segmenti:
            segmenti[atslega] = []
        segmenti[atslega].append(car.price_eur)
    return segmenti

def phone_segments(phones):
    """Sagrupē telefonu cenas pēc segmenta (modelis, atmiņa, stāvoklis).
    Telefonus, kuriem kāds no tiem nav zināms, izlaiž."""
    segmenti = {}
    for phone in phones:
        if not phone.model or not phone.memory_gb or not phone.condition:
            continue
        atslega = (phone.model, phone.memory_gb, phone.condition)
        # jaunam segmentam izveido tukšu cenu sarakstu
        if atslega not in segmenti:
            segmenti[atslega] = []
        segmenti[atslega].append(phone.price_eur)
    return segmenti

def segment_stats(segments, min_listings=MIN_LISTINGS):
    """Katram segmentam ar vismaz min_listings sludinājumiem
    aprēķina (skaits, Q1, mediāna, Q3)."""
    rez = {}
    for atslega, cenas in segments.items():
        # no mazāk nekā 5 cenām kvartiles nav ticamas
        if len(cenas) >= min_listings:
            q1, mediana, q3 = quartiles(cenas)
            rez[atslega] = (len(cenas), q1, mediana, q3)
    return rez

def latest_day(conn):
    """Atgriež jaunāko dienu datubāzē vai None, ja datubāze ir tukša."""
    return conn.execute("""
            SELECT MAX(last_seen) FROM listings
            """).fetchone()[0]

def segment_prices(conn, day=None):
    """Aprēķina auto un telefonu segmentu cenas dotajā dienā
    vai jaunākajā dienā, ja diena nav norādīta."""
    if day is None:
        day = latest_day(conn)
    cars = load_cars(conn)
    c_active = active_on(cars, day)
    c_segments = car_segments(c_active)
    c_stats = segment_stats(c_segments)

    phones = load_phones(conn)
    p_active = active_on(phones, day)
    p_segments = phone_segments(p_active)
    p_stats = segment_stats(p_segments)

    return c_stats, p_stats


def collection_days(conn):
    """Atgriež dienas, kurās notika vākšana, sakārtotas pēc kārtas."""
    rindas = conn.execute("""
            -- katrā dienā ir viena vākšanas reize
            -- katrai sadaļai, tāpēc DISTINCT
            SELECT DISTINCT run_date FROM crawl_runs
            ORDER BY run_date""").fetchall()
    dienas = []
    for rinda in rindas:
        dienas.append(rinda[0])
    return dienas

def car_price_history(conn, segment):
    """Atgriež auto segmenta sludinājumu skaitu un mediānu katrā
    vākšanas dienā, kurā sludinājumu bija vismaz MIN_LISTINGS."""
    cars = load_cars(conn)
    segmenta_auto = []
    # atlasa tikai pieprasītā segmenta auto, lai dienu ciklā nebūtu katru
    # reizi jāpārskata visi sludinājumi
    for car in cars:
        atslega = (car.brand, car.model, car.year)
        if atslega == segment:
            segmenta_auto.append(car)
            
    rez = []
    for day in collection_days(conn):
        active_cars = active_on(segmenta_auto, day)
        cenas = []
        for car in active_cars:
            cenas.append(car.price_eur)
        if len(cenas) >= MIN_LISTINGS:
            mediana = quartiles(cenas)[1]
            rez.append((day, len(cenas), mediana))
    return rez

def phone_price_history(conn, segment):
    """Atgriež telefona segmenta sludinājumu skaitu un mediānu
    katrā vākšanas dienā, kurā sludinājumu bija vismaz MIN_LISTINGS."""
    phones = load_phones(conn)
    segmenta_phones = []
    # atlasa tikai pieprasītā segmenta tālruņus, lai dienu ciklā nebūtu
    # katru reizi jāpārskata visi sludinājumi
    for phone in phones:
        atslega = (phone.model, phone.memory_gb, phone.condition)
        if atslega == segment:
            segmenta_phones.append(phone)
    
    rez = []
    for day in collection_days(conn):
        active_phones = active_on(segmenta_phones, day)
        cenas = []
        for phone in active_phones:
            cenas.append(phone.price_eur)
        if len(cenas) >= MIN_LISTINGS:
            mediana = quartiles(cenas)[1]
            rez.append((day, len(cenas), mediana))
    return rez

def price_change(history):
    """Atgriež mediānas izmaiņu procentos no pirmās līdz pēdējai
    dienai vai None, ja dienu ir mazāk par divām."""
    if len(history)<2:
        return None
    pirmas_dienas_mediana = history[0][2]
    pedejas_dienas_mediana = history[-1][2]

    return (pedejas_dienas_mediana - pirmas_dienas_mediana) / pirmas_dienas_mediana * 100