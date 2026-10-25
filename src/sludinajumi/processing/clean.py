"""Datu apstrāde. Nolasa sludinājumus no datubāzes, izmet nederīgos un pārvērš vērtības skaitļos analīzei."""

from sludinajumi.common.models import CarListing, PhoneListing
from sludinajumi.processing.values import parse_engine, parse_mileage, parse_price

def load_cars(conn):
    """Nolasa auto sludinājumus no datubāzes, izmet "pērku" sludinājumus, bez cenas un citu marku sludinājumus; pārējos atgriež kā CarListing sarakstu ar skaitļiem."""
    rez = []
    rindas = conn.execute("""
        SELECT listings.ad_id, sections.name, listings.url, listings.price,
               listings.first_seen, listings.last_seen,
               car_details.model, car_details.year, car_details.engine, car_details.mileage
        FROM listings
        JOIN sections ON sections.id = listings.section_id
        JOIN car_details ON car_details.ad_id = listings.ad_id
    """).fetchall()                         # otrais JOIN atstāj tikai šīs kategorijas sludinājumus (citiem nav detaļu rindas)

    for (ad_id, brand, url, price, first_seen, last_seen,
         model, year, engine, mileage) in rindas:

        if f"/{brand}/" not in url: # ss.lv marku sarakstos ievieto arī citu marku reklāmas, tās atpazīst pēc adreses
            continue
        
        summa, piezime, vai_perk = parse_price(price)
        if vai_perk or summa is None:
            continue

        tilpums, degviela = parse_engine(engine)
        nobraukums = parse_mileage(mileage)
        try:
            gads = int(year)
        except (ValueError, TypeError):
            gads = None

        rez.append(CarListing(
            ad_id=ad_id,
            brand=brand,
            model=model,
            year=gads,
            mileage_km=nobraukums,
            engine_l=tilpums,
            fuel=degviela,
            price_eur=summa,
            price_note=piezime,
            first_seen=first_seen,
            last_seen=last_seen,
            url=url
        ))
    
    return rez

def load_phones(conn):
    """Tas pats kas load_cars, tikai iPhone sludinājumiem. Atgriež PhoneListing sarakstu."""
    rez = []
    rindas = conn.execute("""
        SELECT listings.ad_id, sections.name, listings.url, listings.price,
               listings.first_seen, listings.last_seen,
               phone_details.model, phone_details.memory_gb, phone_details.condition
        FROM listings
        JOIN sections ON sections.id = listings.section_id
        JOIN phone_details ON phone_details.ad_id = listings.ad_id
    """).fetchall()                         # otrais JOIN atstāj tikai šīs kategorijas sludinājumus (citiem nav detaļu rindas)

    for (ad_id, brand, url, price, first_seen, last_seen,
         model, memory_gb, condition) in rindas:

        if f"/{brand}/" not in url: # ss.lv marku sarakstos ievieto arī citu marku reklāmas, tās atpazīst pēc adreses
            continue
        
        summa, piezime, vai_perk = parse_price(price)
        if vai_perk or summa is None:
            continue

        try:
            memory_gb = int(memory_gb)
        except (ValueError, TypeError):
            memory_gb = None

        if condition == "-":
            stavoklis = None
        else:
            stavoklis = condition

        rez.append(PhoneListing(
            ad_id=ad_id,
            model=model,
            memory_gb=memory_gb,
            condition=stavoklis,
            price_eur=summa,
            price_note=piezime,
            first_seen=first_seen,
            last_seen=last_seen,
            url=url
        ))
    
    return rez