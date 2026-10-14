# Sludinājumu cenu analīze (ss.lv)

Kvalifikācijas darba projekts: sistēma, kas katru dienu apkopo sludinājumu cenas no ss.lv
kategorijām Vieglie auto** un Apple iPhone, glabā cenu vēsturi un aprēķina cenu rādītājus un to izmaiņas laikā.

## Struktūra

```
src/sludinajumi/
  collector/    M1  Datu vākšana (ss.lv lapu parsēšana)
  processing/   M2  Datu apstrāde (teksta pārvēršana skaitļos, nederīgu sludinājumu atmešana)
  storage/      M2  Glabāšana (SQLite) - vēl nav
  analysis/     M3  Cenu analīze - vēl nav
  interface/    M4  Atskaites un saskarne - vēl nav
  common/           Kopīgās datu struktūras
  config/           Kategoriju profili (kolonnas, adreses)
tests/              Automātiskie testi; tests/fixtures - saglabāti ss.lv lapu paraugi
docs/piezimes.md    Darba žurnāls
```

## Datu ētika

- Tiek lasītas tikai publiskās kategoriju saraksta lapas, pa vienam pieprasījumam ar pauzi starp tiem.
- Netiek glabāts pārdevēja vārds, tālrunis, e-pasts, auto VIN vai numura zīme.
- Pirms vākšanas pārbaudīti aktuālie ss.lv lietošanas noteikumi.