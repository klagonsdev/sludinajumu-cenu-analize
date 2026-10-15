"""ss.lv saraksta lapas nolasīšana: no HTML izveido sludinājumu rindas (RawListing) un lapas rezultātu (ListPage)."""

from sludinajumi.common.models import RawListing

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
    ad_id = ad_id.split("tr_")[-1]
    ad_id = int(ad_id)

    saite = row.find("a", class_="am")
    if saite is None:
        return None
    adrese = base_url + saite.get("href")
    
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
            if page_number(adrese) > current_page:
                return adrese
            else :
                return None