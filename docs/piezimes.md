## Darba žurnāls

### 2026-10-14 - Sāku realizāciju
- Ko izdarīju: Izveidots projekta skelets, izveidota parse_mileage funkcija, kas saņemot tekstu pārvērš to par attiecīgu nobraukuma skaitli. Izveidota parse_engine funkcija, kas pārveido tekstu par dzinēja tilpumu un degvielas veidu. Pievienota funkcija parse_price kas pārveido cenu pareizās vērtībās (pieņem arī tekstu "pērku", vai "maiņai").

Ielādes tests
- Uzrakstīju scripts/ielades_tests.py, kas ar requests vienu reizi ielādēja ss.lv Audi saraksta lapu.
- Rezultāts bija statusa kods 200, 59554 rakstzīmes, tabulas galvene (id="head_line").
- Secināju, ka ss.lv publiskās saraksta lapas ir pieejamas ar programmu bez pieteikšanās.
- Jāpārbauda kā ss.lv reaģē uz biežiem pieprasījumiem (nepieciešamas pauzes).

- Kāpēc tā: nolēmu sākt ar strādājošu programmu un dokumentēt pēc tam, jo tad dokumentāciju varēs rakstīt no īsta koda un tas likās kā viegls sākuma solis.
- Kas nebija skaidrs: Nebija skaidrs kāpēc parse_engine funkcijā ir jāizmanto return None, None nevis tikai return None. Bija nepieciešams atkārtot kā try/except tiek izmantots lai noķertu kļūdas. Komats dzinējā un komats cenā nozīmē dažādas lietas. Dzinēja "1,6" ir decimālzīme, tāpēc to aizstāju ar punktu. Cenā "11,900" komats ir tūkstošu atdalītājs, un tas jāizmet. Nokopēju veco rindu, un tests nokrita ar ValueError. Domāju, ka ja int() neizdodas, tad tas ir "pērku". Izrādījās, ka int() neizdodas arī pie "-" un citiem tekstiem, tāpēc "pērku" jāpārbauda pēc paša teksta ar .lower(). Piezīmei ņēmu dalas[2], bet "300 €" ir tikai divas daļas (indeksi 0 un 1), tāpēc nosacījumam jābūt len(dalas) > 2.
- Ko darīt nākamreiz: pirms kopēju rindu no iepriekšējās funkcijas, pārbaudu, vai dati ir tāda paša veida.
- Cik stundu aptuveni: 3,5

## Lēmumi

| Nr. | Lēmums | Iemesls |
|---|---|---|
| D1 | Portāls: tikai ss.lv | Facebook Marketplace šķita juridiski problemātisks |
| D2 | Kategorijas: vieglie auto + Apple iPhone; dzīvokļi atmesti | dzīvokļi būtiski sarežģī datu modeli, bet nav obligāti |
| D3 | Datubāze: SQLite | nav jāuzstāda serviss, viens fails, apjoma pietiek; PostgreSQL tikai ja vajadzēs |
| D4 | Ikdienas vākšana no saraksta lapām, bez detaļlapām | cena/gads/nobraukums jau ir sarakstā; mazāk pieprasījumu ss.lv serverim |
| D5 | Parsēšana atdalīta no tīkla piekļuves | var testēt ar saglabātiem HTML paraugiem |
| D6 | Kolonnas pēc galvenes, ne pēc pozīcijas | elektroauto sarakstā nav kolonnas "Tilpums" |
| D7 | "Pērku" sludinājumi netiek glabāti kā cenas | tiem nav pārdošanas cenas |
| D8 | iPhone modeļa neatbilstība tiek atzīmēta, nevis labota | nevar zināt, kurš no diviem ir pareizs |