"""Datu apstrāde. Aprēķina skaitļus no ss.lv teksta, atzīmē nederīgos sludinājumus un nolasa analīzei derīgos."""

from sludinajumi.common.models import CarListing, PhoneListing
from sludinajumi.processing.values import parse_engine, parse_mileage, parse_price

def load_cars(conn):
    """Nolasa no datubāzes apstrādātos auto sludinājumus, kas der analīzei, un atgriež tos kā CarListing sarakstu."""
    rez = []
    rindas = conn.execute("""
        SELECT listings.ad_id, sections.name, car_details.model, car_details.year,
            car_details.mileage_km, car_details.engine_l, car_details.fuel,
            listings.price_eur, listings.price_note,
            listings.first_seen, listings.last_seen, listings.url
        FROM listings
        JOIN sections ON sections.id = listings.section_id
        JOIN car_details ON car_details.ad_id = listings.ad_id
        WHERE listings.exclude_reason IS NULL AND listings.price_eur IS NOT NULL
    """).fetchall()

    for (ad_id, brand, model, year, mileage_km, engine_l, fuel,
         price_eur, price_note, first_seen, last_seen, url) in rindas:
        
        rez.append(CarListing(
            ad_id=ad_id,
            brand=brand,
            model=model,
            year=year,
            mileage_km=mileage_km,
            engine_l=engine_l,
            fuel=fuel,
            price_eur=price_eur,
            price_note=price_note,
            first_seen=first_seen,
            last_seen=last_seen,
            url=url
        ))
    
    return rez

def load_phones(conn):
    """Tas pats kas load_cars, tikai iPhone sludinājumiem. Atgriež PhoneListing sarakstu."""
    rez = []
    rindas = conn.execute("""
        SELECT listings.ad_id, phone_details.model, phone_details.memory_gb, phone_details.condition,
            listings.price_eur, listings.price_note,
            listings.first_seen, listings.last_seen, listings.url
        FROM listings
        JOIN phone_details ON phone_details.ad_id = listings.ad_id
        WHERE listings.exclude_reason IS NULL AND listings.price_eur IS NOT NULL
    """).fetchall()

    for (ad_id, model, memory_gb, condition, price_eur, price_note,
         first_seen, last_seen, url) in rindas:

        rez.append(PhoneListing(
            ad_id=ad_id,
            model=model,
            memory_gb=memory_gb,
            condition=condition,
            price_eur=price_eur,
            price_note=price_note,
            first_seen=first_seen,
            last_seen=last_seen,
            url=url
        ))
    
    return rez

def process(conn):
    """Visiem sludinājumiem aprēķina skaitļus no teksta, ieraksta tos datubāzē un atzīmē izslēgšanas iemeslu. Atgriež (kopā, izslēgti)."""
    rindas = conn.execute("""
    SELECT listings.ad_id, sections.name, listings.url, listings.price_raw
    FROM listings
    JOIN sections ON sections.id = listings.section_id
    """).fetchall()
    kopa = 0
    izslegti = 0
    for (ad_id, brand, url, price_raw) in rindas:
        summa, piezime, vai_perk = parse_price(price_raw)
        if vai_perk:
            iemesls = "buy"
        elif summa is None:
            iemesls = "no_price"
        elif f"/{brand}/" not in url:   # citu marku reklāmas atpazīst pēc adreses
            iemesls = "other_brand"
        else:
            iemesls = None
        conn.execute(
            "UPDATE listings SET price_eur = ?, price_note = ?, exclude_reason = ? WHERE ad_id = ?",
            (summa, piezime, iemesls, ad_id),
        )
        kopa += 1
        if iemesls is not None:
            izslegti += 1


    auto_rindas = conn.execute("SELECT ad_id, year_raw, engine_raw, mileage_raw FROM car_details").fetchall()
    for (ad_id, year_raw, engine_raw, mileage_raw) in auto_rindas:
        try:
            gads = int(year_raw)
        except (ValueError, TypeError): # TypeError, ja gada nav, ValueError, ja tas nav skaitlis
            gads = None

        tilpums, degviela = parse_engine(engine_raw)
        nobraukums = parse_mileage(mileage_raw)

        conn.execute(
            "UPDATE car_details SET year = ?, engine_l = ?, fuel = ?, mileage_km = ? WHERE ad_id = ?",
            (gads, tilpums, degviela, nobraukums, ad_id),
        )


    telefonu_rindas = conn.execute("SELECT ad_id, memory_raw, condition_raw FROM phone_details").fetchall()
    for (ad_id, memory_raw, condition_raw) in telefonu_rindas:
        try:
            memory_gb = int(memory_raw)
        except (ValueError, TypeError):
            memory_gb = None

        if condition_raw == "-":
            condition = None
        else:
            condition = condition_raw

        conn.execute(
            "UPDATE phone_details SET memory_gb = ?, condition = ? WHERE ad_id = ?",
            (memory_gb, condition, ad_id)
        )

    
    conn.commit()
    return kopa, izslegti