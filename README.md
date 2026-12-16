# Sludinājumu cenu analīze (ss.lv)

Sludinājumu cenu analīzes sistēma (LU kvalifikācijas darba ietvaros) katru dienu apkopo sludinājumu cenas no ss.lv kategorijām Vieglie auto un Apple iPhone, glabā sludinājumu vēsturi un aprēķina cenu rādītājus un to izmaiņas laikā. Katrs sludinājums tiek glabāts vienreiz ar first_seen un last_seen datumiem un jaunāko redzēto cenu. Preces cenas izmaiņas starp vairākiem sludinājumiem redzamas caur pārpublicēšanu.

## Struktūra

```
src/sludinajumi/
  collector/    M1  Datu vākšana (ss.lv lapu parsēšana)
  storage/      M2  Glabāšana (SQLite)
  processing/   M3  Datu apstrāde (teksta pārvēršana skaitļos, nederīgu sludinājumu atmešana)
  analysis/     M4  Cenu analīze (pārpublicēšana, segmentu cenas, cenu izmaiņas laikā, izdevīgie sludinājumi)
  web/              Saskarne (Flask lapas)
  common/           Kopīgās datu struktūras
  config/           Kategoriju profili (kolonnas, adreses)
tests/              Automātiskie testi un saglabāti ss.lv lapu paraugi (tests/fixtures)
scripts/            savakt.py (ikdienas vākšanai)
docs/piezimes.md    Darba žurnāls
```

## Datu ētika

- Tiek lasītas tikai publiskās kategoriju saraksta lapas, pa vienam pieprasījumam ar pauzi starp tiem.
- Netiek glabāts pārdevēja vārds, tālrunis, e-pasts, auto VIN vai numura zīme.
- Pieprasījumi tiek sūtīti ar User-Agent, kas nosauc projektu.
- Vākšanā starp lapām ir 2 sekunžu pauze.

## Kā palaist

- Vides izveide ar `python -m venv .venv`, tās aktivizēšana un `pip install -r requirements.txt`
- Datu vākšanu palaiž no projekta galvenās mapes ar `$env:PYTHONPATH="src"; python scripts/savakt.py`. Jāpalaiž no projekta galvenās mapes. `cd ...\sludinajumu-cenu-analize`
- Testus palaiž no projekta galvenās mapes ar `python -m pytest`.

## Servera darbība

- Ikdienas vākšana notiek PythonAnywhere (eu.pythonanywhere.com) kā ieplānots uzdevums katru dienu 04:00 UTC.
- Datubāze data/sludinajumi.db atrodas serverī un netiek glabāta repozitorijā.

## Datubāze

- Datubāzē ir septiņas tabulas (categories, sections, listings, car_details, phone_details, crawl_runs, reposts).
- Kolonnās ar galotni _raw glabājas teksts no lapas, blakus esošās kolonnas aizpilda processing/, bet tabulu reposts aizpilda analysis/.