"""Pārpublicēšanas noteikšana. Atrod sludinājumus, kurus pārdevējs
ir izdzēsis un publicējis no jauna, un saglabā tos tabulā reposts."""
import difflib
import re
from sludinajumi.storage import db

# mazākā virsrakstu līdzība, ar kuru pāri pieņem
# (izvēlēta pēc manuāli novērtētiem pāriem)
CAR_MIN_SIMILARITY = 0.50
PHONE_MIN_SIMILARITY = 0.90  # tālruņiem, izvēlēta tāpat

# krāsu vārdi angliski. gray un grey ir viena krāsa, tāpēc abi dod grey
KRASAS = {
    "black": "black",
    "white": "white",
    "red": "red",
    "blue": "blue",
    "green": "green",
    "gold": "gold",
    "silver": "silver",
    "grey": "grey",
    "gray": "grey",
    "purple": "purple",
    "pink": "pink",
    "yellow": "yellow",
    "orange": "orange",
    "coral": "coral",
    "midnight": "midnight",
    "starlight": "starlight",
    "graphite": "graphite",
    "natural": "natural",
    "desert": "desert",
    "teal": "teal",
    "ultramarine": "ultramarine",
    "lavender": "lavender",
    "sage": "sage",
    "glacier": "glacier",
    "burgundy": "burgundy",
}

def title_similarity(a,b):
    """Atgriež divu virsrakstu līdzību no 0 līdz 1.
    Tukšam virsrakstam līdzība ir 0."""
    if not a or not b:
        # difflib divus tukšus tekstus uzskata par vienādiem,
        # bet tas nenozīmē, ka tas ir tas pats sludinājums
        return 0.0
    
    a = a.lower()   # lielie un mazie burti līdzību neietekmē
    b = b.lower()

    # None nozīmē, ka neviena rakstzīme netiek izlaista.
    # ratio() aprēķina 2 · M / T
    return difflib.SequenceMatcher(None, a, b).ratio()

def colors(text):
    """Atgriež virsrakstā atrastās krāsas. Meklē tikai
    veselus angliskus vārdus no vārdnīcas KRASAS."""
    if not text:
        return set()

    text = text.lower()
    # [a-z] ir viens burts no a līdz z, + nozīmē vienu vai vairākus burtus
    # pēc kārtas, piemēram, „iphone 13 pro black, 85%”
    # dod ["iphone", "pro", "black"]
    vardi = re.findall(r"[a-z]+", text)
    krasas = set()

    for vards in vardi:
        if vards in KRASAS:
            krasas.add(KRASAS[vards])
    return krasas

def battery(text):
    """Atgriež virsrakstā atrastos procentus no 50 līdz 100, ko uzskata
    par akumulatora veselību."""
    if not text:
        return set()
    
    rez = set()
    # skaitlis, aiz kura var būt atstarpes un tad %, iekavas atgriež
    # tikai skaitli, piemēram, „87 % un 90%” dod 87 un 90
    skaitli = re.findall(r"(\d+)\s*%", text)
    for skaitlis in skaitli:
        skaitlis = int(skaitlis)
    # aizsardzība pret iespējamām atlaidēm virsrakstā, piem. 20% atlaide
        if 100 >= skaitlis >= 50:
            rez.add(skaitlis)
    return rez

def phone_conflict(a, b):
    """Atgriež True, ja divu telefonu virsrakstos ir pretrunīga
    krāsa vai akumulatora %, tātad tie ir dažādi telefoni."""
    krasas_a = colors(a)
    krasas_b = colors(b)

    # & atrod kopīgās krāsas. Ja abos ir krāsa,
    # bet kopīgas nav, telefoni ir dažādi
    if krasas_a and krasas_b and not (krasas_a & krasas_b):
        return True

    battery_a = battery(a)
    battery_b = battery(b)
    atrasts = False
    # salīdzina tikai tad, ja % ir abos virsrakstos
    if battery_a and battery_b:
        for x in battery_a:
            for y in battery_b:
                # 90 un 89 der, 100 un 83 neder
                if abs(x - y) <= 1:
                    atrasts = True
        if not atrasts:
            return True

    return False

def car_candidates(conn):
    """Atrod auto pārus, kur viens sludinājums pazudis un tajā pašā
    sadaļā drīz parādījies līdzīgs auto. Virsrakstus vēl nesalīdzina."""
    return conn.execute("""
            SELECT vecais.ad_id, jaunais.ad_id, vecais.title, jaunais.title
            FROM listings AS vecais
            JOIN car_details AS v_auto ON v_auto.ad_id = vecais.ad_id
            -- jaunais no tās pašas sadaļas
            JOIN listings AS jaunais
                ON jaunais.section_id = vecais.section_id
            JOIN car_details AS j_auto ON j_auto.ad_id = jaunais.ad_id
            -- sludinājumu nesalīdzina pašu ar sevi
            WHERE vecais.ad_id <> jaunais.ad_id
              AND vecais.exclude_reason IS NULL
              -- tikai analīzei derīgie sludinājumi
              AND jaunais.exclude_reason IS NULL
              -- jaunākā diena datubāzē mīnus 2 dienas,
              -- tātad vecais nav redzēts vismaz 2 dienas
              AND vecais.last_seen 
                  <= date((SELECT MAX(last_seen) FROM listings), '-2 day')
              -- jaunais publicēts vēlāk nekā vecais
              AND jaunais.first_seen > vecais.first_seen
              -- julianday pārvērš datumu dienas numurā,
              -- tāpēc starpība ir dienu skaits
              AND julianday(jaunais.first_seen) -
                  julianday(vecais.last_seen) BETWEEN 0 AND 3
              AND v_auto.model = j_auto.model
              AND v_auto.year = j_auto.year
              -- IS nevis =, lai arī auto bez tilpuma,
              -- piemēram, elektroauto, tiktu salīdzināti
              AND v_auto.engine_l IS j_auto.engine_l
              AND v_auto.fuel = j_auto.fuel
              AND v_auto.mileage_km >= 1000  -- abiem norādīts nobraukums
              AND j_auto.mileage_km >= 1000
              -- nobraukums atšķiras ne vairāk kā par 2000 km
              AND ABS(v_auto.mileage_km - j_auto.mileage_km) <= 2000
        """).fetchall()

def phone_candidates(conn):
    """Atrod telefonu pārus, kur viens sludinājums pazudis un tajā pašā
    sadaļā drīz parādījies telefons ar tādu pašu
    modeli, atmiņu un stāvokli."""
    return conn.execute("""
            SELECT vecais.ad_id, jaunais.ad_id, vecais.title, jaunais.title
            FROM listings AS vecais
            JOIN phone_details AS v_telefons
                ON v_telefons.ad_id = vecais.ad_id
            JOIN listings AS jaunais
                ON jaunais.section_id = vecais.section_id
            JOIN phone_details AS j_telefons
                ON j_telefons.ad_id = jaunais.ad_id
            WHERE vecais.ad_id <> jaunais.ad_id
              AND vecais.exclude_reason IS NULL
              AND jaunais.exclude_reason IS NULL
              AND vecais.last_seen
                   <= date((SELECT MAX(last_seen) FROM listings), '-2 day')
              AND jaunais.first_seen > vecais.first_seen
              AND julianday(jaunais.first_seen) -
                  julianday(vecais.last_seen) BETWEEN 0 AND 3
              AND v_telefons.model = j_telefons.model
              -- IS nevis =, lai divi telefoni bez norādītas
              -- atmiņas (NULL) arī tiktu salīdzināti
              AND v_telefons.memory_gb IS j_telefons.memory_gb
              AND v_telefons.condition IS j_telefons.condition
        """).fetchall()

def similar_pairs(candidates, min_similarity):
    """Aprēķina katram kandidātam virsrakstu līdzību un atstāj tikai tos,
    kuru līdzība ir vismaz min_similarity.
    Atgriež (vecais, jaunais, līdzība)."""
    rez = []
    for vecais, jaunais, v_virsraksts, j_virsraksts in candidates:
        similarity = title_similarity(v_virsraksts, j_virsraksts)
        if similarity >= min_similarity:
            rez.append((vecais, jaunais, similarity))
    return rez

def remove_conflicts(candidates):
    """Izmet telefonu kandidātus, kuru virsrakstos krāsa vai
    akumulatora % ir pretrunā."""
    rez = []
    for vecais, jaunais, v_virsraksts, j_virsraksts in candidates:
        if not phone_conflict(v_virsraksts, j_virsraksts):
            rez.append((vecais, jaunais, v_virsraksts, j_virsraksts))
    return rez

def choose_best(pairs):
    """No vairākiem kandidātiem izvēlas vislīdzīgāko. Katrs sludinājums
    var būt vecais tikai vienā pārī un jaunais tikai vienā pārī."""
    # vislīdzīgākie pāri pirmie, lai tie paņem
    # sludinājumus pirms mazāk līdzīgajiem
    sakartoti = sorted(pairs, key=lambda p: p[2], reverse=True)
    izmantoti_vecie = set()
    izmantoti_jaunie = set()

    rez = []
    for vecais, jaunais, lidziba in sakartoti:
    # vecajam jau atrasts pārpublicējums vai jaunais jau
    # ir cita pārpublicējums, tāpēc pāri izlaiž
        if vecais in izmantoti_vecie or jaunais in izmantoti_jaunie:
            continue
        else:
            rez.append((vecais, jaunais, lidziba))
            # atzīmē abus, lai vecais nesaņemtu
            # otru jauno un jaunais otru veco
            izmantoti_vecie.add(vecais)
            izmantoti_jaunie.add(jaunais)
    return rez

def drop_ambiguous(pairs):
    """Izmet visus pārus, kuros vecajam sludinājumam ir vairāki iespējami
    pārpublicējumi vai jaunais var būt vairāku sludinājumu pārpublicējums,
    jo tad nav zināms, kurš ir īstais."""
    vecie = {}
    jaunie = {}
    # vispirms saskaita, cik pāros katrs sludinājums
    # ir vecais un cik pāros jaunais
    for vecais, jaunais, lidziba in pairs:
        # get atgriež 0, ja sludinājums vēl nav saskaitīts
        vecie[vecais] = vecie.get(vecais, 0) + 1
        jaunie[jaunais] = jaunie.get(jaunais, 0) + 1

    rez = []
    # atstāj tikai pārus, kuros vecais ir vecais tikai
    # šajā pārī un jaunais ir jaunais tikai šajā pārī
    for vecais, jaunais, lidziba in pairs:
        if vecie[vecais] == 1 and jaunie[jaunais] == 1:
            rez.append((vecais, jaunais, lidziba))
    return rez

def find_reposts(conn):
    """Atrod visus auto un telefonu pārpublicēšanas pārus un
    saglabā tos tabulā reposts. Atgriež atrasto pāru skaitu."""
    # auto
    cars = car_candidates(conn)
    similar_car_pairs = similar_pairs(cars, CAR_MIN_SIMILARITY)
    car_pairs = choose_best(similar_car_pairs)

    # telefoniem
    phones = phone_candidates(conn)
    valid_phones = remove_conflicts(phones)
    similar_phone_pairs = similar_pairs(valid_phones, PHONE_MIN_SIMILARITY)
    phone_pairs = drop_ambiguous(similar_phone_pairs)

    # abus sarakstus apvieno, lai saglabātu vienā reizē
    visi_pari = car_pairs + phone_pairs
    return db.save_reposts(conn, visi_pari)