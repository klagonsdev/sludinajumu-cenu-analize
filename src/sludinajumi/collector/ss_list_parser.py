"""ss.lv saraksta lapas nolasīšana: no HTML izveido sludinājumu rindas (RawListing) un lapas rezultātu (ListPage)."""

from sludinajumi.common.models import RawListing
from sludinajumi.common.models import ListPage
from sludinajumi.config.categories import BASE_URL
from bs4 import BeautifulSoup

def clean_text(text):
    """Noņem liekās atstarpes un rindu pārnesumus, atstājot vienu atstarpi starp vārdiem."""
    dalas = text.split()
    result = " ".join(dalas)
    return result


def page_number(url):
    """No adreses izvelk lapas numuru (.../page3.html -> 3); pirmajai lapai bez numura atgriež 1."""
    if "/page" not in url:
        return 1
    else:
        page = url.split("/page")[-1]
        page = page.replace(".html", "")
        return int(page)


def column_fields(soup, profile):
    """Nolasa tabulas galveni un atgriež lauku nosaukumus kolonnu secībā; nezināmām kolonnām None."""
    rinda = soup.find("tr", id="head_line")
    if rinda is None:
        raise ValueError("Nav atrasts head_line")   # ja ss.lv lapa izskatās citādi, apstāsies ar kļūdu
    sunas = rinda.find_all("td", class_="msg_column_td")

    rezultats = []
    for suna in sunas:
        teksts = clean_text(suna.get_text())
        rezultats.append(profile.columns.get(teksts))
    return rezultats


def parse_row(row, fields, base_url):
    """No vienas sludinājuma rindas izveido RawListing; ja rindu nevar droši nolasīt, atgriež None."""
    ad_id = row.get("id")
    ad_id = ad_id.split("tr_")[-1]  # tr_57381234 kļūst par 57381234
    ad_id = int(ad_id)

    saite = row.find("a", class_="am")
    if saite is None:
        return None
    adrese = base_url + saite.get("href")  # saitē ir tikai ceļš bez ss.lv adreses sākuma
    
    title = clean_text(saite.get_text())

    region = row.find("div", class_="ads_region")
    if region is None:
        region = None
    else:
        region = clean_text(region.get_text())

    sunas = row.find_all("td", class_=["msga2-o", "msga2-r"])   # cenas šūnai klase ir msga2-r, pārējām msga2-o
    if len(sunas) != len(fields):
        return None
    data = {}
    for lauks, suna in zip (fields, sunas):         # saliek pārī 1. lauku ar 1. šūnu, 2. ar 2. utt.
        if lauks is not None:                       # pārbauda lauku, nevis šūnas datus. ja None, tad kolonnu neglabājam
            data[lauks] = clean_text(suna.get_text())

    return RawListing(ad_id=ad_id, url=adrese, title=title, region=region, fields=data)


def next_page_url(soup, current_page, base_url):
    """Atrod saiti "Nākamie" un atgriež nākamās lapas adresi; ja nākamās lapas nav, atgriež None."""
    pogas = soup.find_all("a", class_= "navi")
    for poga in pogas:
        if clean_text(poga.get_text()) == "Nākamie":
            adrese = base_url + poga.get("href")
            if page_number(adrese) > current_page:  # pēdējā lapā poga Nākamie ved atpakaļ uz 1. lapu, tāpēc der tikai lielāks lapas numurs
                return adrese
            else :
                return None
    return None

def parse_list_page(html, profile, base_url=BASE_URL):
    """Nolasa visu ss.lv saraksta lapu. Visus sludinājumus, lapas numuru un nākamās lapas adresi, atgriež ListPage."""
    soup = BeautifulSoup(html, "html.parser")   # html ir teksts no fetch_page; "html.parser" ir lasītāja nosaukums
    fields = column_fields(soup, profile)

    current_page = soup.find("button", class_="navia")  # pašreizējās lapas numurs ir poga navia. Ja tās nav, lapa ir tikai viena
    if current_page is None:
        current_page = 1
    else:
        current_page = int(clean_text(current_page.get_text()))

    sar = []
    skipped = 0
    rindas = soup.find_all("tr")
    for rinda in rindas:
        id = rinda.get("id")
        if id is None or not id.startswith("tr_") or not id[3:].isdigit():  # reklāmu rindām id ir, piemēram, tr_bnr_712, tāpēc pārbauda, vai aiz tr_ ir tikai cipari
            continue            # nav sludinājums
        result = parse_row(rinda, fields, base_url)
        if result is None:
            skipped += 1        #nenolasāma rinda
        else: 
            sar.append(result)

    next = next_page_url(soup, current_page, base_url)
    return ListPage(listings=tuple(sar), current_page=current_page, next_url=next, skipped_rows=skipped)