"""Izdevīgie un neizdevīgie sludinājumi. Salīdzina katra sludinājuma cenu ar sava segmenta cenām tajā pašā dienā."""

from sludinajumi.processing.clean import load_cars, load_phones
from sludinajumi.analysis.prices import active_on, car_segments, phone_segments, segment_stats, latest_day

def deviation(price, median):
    """Atgriež, par cik procentiem cena atšķiras no segmenta mediānas. Negatīvs skaitlis nozīmē lētāk."""
    return (price - median) / median * 100

def classify(price, stats):
    """Salīdzina cenu ar segmenta kvartilēm un atgriež izdevīgumu Aizdomīgi lēts, Izdevīgs, Parasts, Neizdevīgs vai Aizdomīgi dārgs."""
    _, q1, mediana, q3 = stats              # skaitu šeit nevajag, tāpēc _
    iqr = q3 - q1
    if price < q1 - 1.5 * iqr:              # cenas apakšējā robeža
        return "Aizdomīgi lēts"
    elif price > q3 + 1.5 * iqr:            # cenas augšējā robeža. Vērtība, kas ir vairāk nekā 1,5 IQR attālumā ārpus Q1 vai Q3, ir izņēmums.
        return "Aizdomīgi dārgs"
    elif price < q1:                        # lētāks par trim ceturtdaļām līdzīgo
        return "Izdevīgs"
    elif price > q3:                        # dārgāks par trim ceturtdaļām līdzīgo
        return "Neizdevīgs"
    else:
        return "Parasts"

def car_deals(conn, day=None):
    """Novērtē visus dienā aktīvos auto pret sava segmenta cenām. Atgriež (ad_id, cena, mediāna, novirze, izdevīgums, car), sakārtotus no izdevīgākā."""
    if day is None:
        day = latest_day(conn)
    cars = active_on(load_cars(conn), day)
    stats = segment_stats(car_segments(cars))

    rez = []
    for car in cars:
        atslega = (car.brand, car.model, car.year)
        if atslega not in stats:
            continue
        st = stats[atslega]
        mediana = st[2]
        novirze = deviation(car.price_eur, mediana)
        izdevigums = classify(car.price_eur, st)
        rez.append((car.ad_id, car.price_eur, mediana, novirze, izdevigums, car))
    
    rez = sorted(rez, key=lambda r: r[3])   # r[3] ir novirze, no mazākās (izdevīgākā) uz lielāko
    return rez

def phone_deals(conn, day=None):
    """Novērtē visus dienā aktīvos telefonus pret sava segmenta cenām. Atgriež (ad_id, cena, mediāna, novirze, izdevīgums, phone), sakārtotus no izdevīgākā."""
    if day is None:
        day = latest_day(conn)
    phones = active_on(load_phones(conn), day)
    stats = segment_stats(phone_segments(phones))

    rez = []
    for phone in phones:
        atslega = (phone.model, phone.memory_gb, phone.condition)
        if atslega not in stats:
            continue
        st = stats[atslega]
        mediana = st[2]
        novirze = deviation(phone.price_eur, mediana)
        izdevigums = classify(phone.price_eur, st)
        rez.append((phone.ad_id, phone.price_eur, mediana, novirze, izdevigums, phone))
    
    rez = sorted(rez, key=lambda r: r[3])   # r[3] ir novirze, no mazākās (izdevīgākā) uz lielāko
    return rez

def count_labels(deals):
    """Saskaita sludinājumus pēc izdevīguma."""
    rez = {}
    for deal in deals:
        izdevigums = deal[4]
        rez[izdevigums] = rez.get(izdevigums, 0) + 1   # ja izdevīgums vēl nav, sāk no 0
    return rez