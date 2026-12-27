## Darba žurnāls

### 2026-12-27 Cenu vēstures paātrināšana

- Ko izdarīju
  - Paātrināju car_price_history un phone_price_history. Tagad tās vispirms atlasa pieprasītā segmenta sludinājumus un tikai tad katrai vākšanas dienai atrod aktīvos, nevis katrā dienā grupē segmentos visus sludinājumus (D32).


### 2026-12-25 Komentāri un koda pielikumi

- Ko izdarīju
  - Pievienoju komentārus grūtākajām rindām, piemēram, regulārajām izteiksmēm un SQL vaicājumiem.
  - Garos komentārus un docstring sadalīju vairākās rindās, lai neviena rinda nebūtu garāka par 75 zīmēm un kods darba pielikumos nepārlūztu.
  - Programmas darbība nav mainīta.


### 2026-12-17 Vākšanas un analīzes moduļa testi

- Ko izdarīju
  - Uzrakstīju vienībtestus vākšanas modulim un analīzes modulim. Vākšanas testi izmanto saglabātas ss.lv lapas, tāpēc pieprasījumi uz ss.lv netiek sūtīti.
  - crawl_section tagad var saņemt lapas ielādes funkciju kā parametru, lai testi varētu iedot savu pēc nepieciešamības.


### 2026-12-16 Vienībtesti un cenas atjaunošana

- Ko izdarīju
  - Uzrakstīju vienībtestus apstrādes modulim un saglabāšanas modulim. Testi ar datubāzi izmanto datubāzi atmiņā, tāpēc īstā datubāze netiek mainīta.
  - db.save_listings atkārtotam sludinājumam tagad atjauno arī price_raw (D31).


### 2026-11-29 Cenu vēstures lapa

- Ko izdarīju
  - Izveidoju lapu /vesture, kas rāda viena segmenta sludinājumu skaitu un mediānu katrā vākšanas dienā un mediānas izmaiņu procentos.
  - Segmentu lapā katrs segments ir saite uz tā cenu vēsturi.
  - Palaidu saskarni PythonAnywhere kā tīmekļa lietotni ar paroli (D30).


### 2026-11-27 Izdevīguma lapa

- Ko izdarīju
  - Izveidoju lapu /izdevigie, kas rāda sludinājumu skaitu pēc izdevīguma un 100 izdevīgākos auto un iPhone sludinājumus (D29).
  - Katrā lapā norādīju, no kuras vākšanas dienas ir dati.


### 2026-11-27 Segmentu cenu lapa

- Ko izdarīju
  - Izveidoju lapu /segmenti, kas rāda funkcijas segment_prices rezultātu jaunākajā dienā.
  - Lapā ir divas tabulas, iPhone un auto. Katram segmentam redzams sludinājumu skaits, pirmā kvartile, mediāna un trešā kvartile.
  - Tabulas sakārtotas pēc segmenta, tāpēc auto markas un modeļi ir alfabēta secībā.


### 2026-11-25 Kopējā veidne un ķēžu lapa

- Ko izdarīju
  - Izveidoju kopējo veidni base.html, ko manto visas saskarnes lapas (D27). Tajā ir navigācija ar saitēm uz sākumlapu, vākšanas pārskatu un ķēžu lapu.
  - Navigācijai pievienoju stilu ar atstarpēm, līniju zem joslas un pasvītrojumu, kad virs saites ir pele.
  - Izveidoju lapu /kedes, kas rāda pārpublicēšanas ķēdes no funkcijas repost_chains. Tabulā ir virsraksts ar saiti uz ss.lv, kategorija, cenas, izmaiņa procentos un dienas pārdošanā.
  - Funkcijai repost_chains pievienoju parametru only_active, un ķēžu lapā rādu tikai ķēdes ar cenas maiņu, kas vēl ir pārdošanā (D28).


### 2026-11-18 Flask saskarne

- Ko izdarīju
  - Uzstādīju Flask un izveidoju saskarnes sākumlapu.
  - Pievienoju db.latest_runs, kas katrai sadaļai atgriež pēdējo vākšanas reizi.
  - Izveidoju vākšanas pārskata lapu, kurā administrators redz, vai visas sadaļas savāktas pilnībā.


### 2026-11-13 Pārpublicēšanas ķēdes

- Ko izdarīju
  - Izveidoju analysis/chains.py, kas no tabulas reposts saliek pārpublicēšanas ķēdes.
  - Katrai ķēdei aprēķina cenas pēc kārtas, cenas izmaiņu procentos un dienas pārdošanā.
  - Ķēdes var sakārtot pēc lielākā krituma un atlasīt tikai tās, kurām cena mainījusies.


### 2026-11-04 Izdevīgie un neizdevīgie sludinājumi

- Ko izdarīju
  - Uzrakstīju moduli analysis/deals.py. Tas katra dienā aktīvā sludinājuma cenu salīdzina ar sava segmenta kvartilēm un piešķir atzīmi (D26).
  - Uz 2.11 datiem 210 auto un 14 iPhone atzīmēti kā aizdomīgi lēti. Lētākais iPhone izņēmums ir telefons rezerves daļām.
  - Izdevīgākajiem auto bieži ir ļoti liels nobraukums, tāpēc atzīme jāskatās kopā ar nobraukumu.


### 2026-11-03 Segmentu cenas

- Ko izdarīju
  - Izlēmu, kā veidot segmentus (D25).
  - Uzrakstīju moduli analysis/prices.py. Tas sagrupē dienā aktīvos sludinājumus segmentos un katram aprēķina skaitu, 1. kvartili, mediānu un 3. kvartili.
  - Pievienoju cenu izmaiņas laikā. Katrai vākšanas dienai aprēķina segmenta mediānu un tās izmaiņu procentos no pirmās līdz pēdējai dienai.
  - Uz 2.11 datiem ir 1 193 auto un 65 iPhone segmenti. No 183 lielākajiem auto segmentiem 86 mediāna kritās un 80 pieauga, tāpēc vispārēja cenu krituma 17 dienās nav.


### 2026-11-02 Pārpublicēšanas precizitāte un dokumentācija

- Ko izdarīju
  - Pārbaudīju servera datus. Visas dienas līdz 2.11 savāktas pilnībā, un ss.lv izmaiņa 30.10 vākšanu neietekmēja. Tabulā reposts ir 512 pāri.
  - Konceptuālajā, loģiskajā un fiziskajā modelī pievienoju tabulu reposts. Konceptuālajā modelī ir divas saites "ir vecais" un "ir jaunais", jo sludinājums pārpublicēšanā var būt divās lomās.
  - 0. un 1. līmeņa DPD žurnāls tagad iet uz administratoru, un 1. līmenī vākšanas modulis palaiž pārpublicēšanas noteikšanu.
  - Dokumentācijā papildināju 2.1, 3.1.1 un 3.1.2 nodaļu un uzrakstīju 1.4 nodaļu.


### 2026-10-30 Pārpublicēšanas noteikšana

- Ko izdarīju
  - Izmantoju difflib, lai noteiktu virsrakstu līdzību.
  - db.py pievienoju tabulu reposts un funkciju save_reposts (D24).
  - Uzrakstīju moduli analysis/reposts.py ar tam nepieciešamajām funkcijām.
  - savakt.py pēc apstrādes izsauc find_reposts.


### 2026-10-29 Dokumentācija

- Ko izdarīju
  - Uzzīmēju loģisko datu bāzes modeli un uzrakstīju aprakstus konceptuālajam, loģiskajam un fiziskajam modelim.
  - Pārskatīju ievadu un literatūras sarakstu.
  - Pārlasīju ss.lv lietošanas noteikumus un robots.txt. Noteikumi attiecas uz tiem, kas ievieto sludinājumus, un sistēmas izmantotās saraksta lapas robots.txt nav aizliegtas.
  - Uzrakstīju 1.2, 1.3, 1.5 un 1.6 nodaļu. Iespējams nāksies labot.


### 2026-10-27 Apstrādāto vērtību glabāšana

- Ko izdarīju
  - Pēc sarunas ar vadītāju nolēmu apstrādātās vērtības glabāt datubāzē (D21).
  - Konceptuālajā modelī pie Car_Details un Phone_Details tagad ir 0..1, jo sludinājumam ir tikai viena no detaļu tabulām.
  - Kolonnas ar tekstu no lapas pārsauktas ar galotni _raw, un blakus pievienotas apstrādātās kolonnas un exclude_reason.
  - Failā clean.py uzrakstīju funkciju process. Tā visiem sludinājumiem aprēķina vērtības un atzīmē izslēgšanas iemeslu (buy, no_price, other_brand). Funkcijas load_cars un load_phones tagad tikai nolasa gatavās vērtības.
  - savakt.py pēc vākšanas izsauc funkciju process.
  - Serverī kolonnas pārsauktas un pievienotas ar ALTER TABLE. Apstrādāti 28 204 sludinājumi, no tiem izslēgti 1 431.
  - Izdzēsu vienreizējos migrācijas failus.


### 2026-10-25 - Datu apstrādes modulis

- Ko izdarīju:
  - Pārbaudīju, ka ieplānotais uzdevums (PythonAnywhere) ar jauno datubāzi strādā.
  - Izlēmu, ka apstrādātos datus neglabāju datubāzē, bet katru reizi aprēķinu no teksta (D19).
  - models.py jaunas struktūras CarListing un PhoneListing (tīri dati analīzei).
  - processing/clean.py: load_cars un load_phones - nolasa sludinājumus ar JOIN, izmet "pērku", bez cenas un citu marku sludinājumus, pārvērš vērtības skaitļos ar values.py.
- Cik stundu aptuveni: 3


### 2026-10-23 - Piezīmes par migrāciju, values.py labojumiem

- Ko izdarīju:
  - migrate.py + migret.py Vecā datubāze pārnesta uz jauno struktūru. Uz servera pārnesti 25 502 sludinājumi un 84 vākšanas reizes, skaiti sakrīt, datumi nemainījās. Vecais fails saglabāts kā sludinajumi_v1.db.
  - values.py bija problēma ar cenu + "maiņai" bez atstarpes (piem. 5400€maiņai), elektroauto ("E") dzinējs, nobraukums ar decimāldaļu un komatu. Visas kļūdas izlabotas.
  - 1. un 0. līmeņa datu plūsmas diagrammu skices, ganjau, ka mainīsies.
- Atklāts jautājums. ~300 sludinājumu (~1,2 %) atrodas citas markas sadaļā (iespējams ss.lv reklamētie sludinājumi). Analīzē jāfiltrē pēc adreses. Vēlviens jautājums. Vai apstrādātos datus glabāt datubāzē vai nodot analīzei tieši.
- Cik stundu aptuveni: 4


### 2026-10-21 / 22 - Datu modelis un jauna datubāzes struktūra

- Ko izdarīju:
  - Katrai funkcijai pierakstīju, ko tā saņem un ko atdod; no tā sastādīju datu plūsmu starp moduļiem.
  - Uzzīmēju datubāzes konceptuālo modeli: 6 entītijas (Categories, Sections, Listings, Car_Details, Phone_Details, Crawl_Runs) ar saitēm.
  - Pārrakstīju db.py pēc jaunā modeļa: 6 tabulas ar ārējām atslēgām (REFERENCES), jauna funkcija add_section, save_listings raksta kopīgos laukus listings tabulā un detaļas car_details vai phone_details.
  - savakt.py tagad vispirms izsauc add_section un padod section_id.
- Kāpēc: vecajā tabulā auto un telefonu lauki bija vienā tabulā, daudzi lauki palika tukši (NULL), un jaunu kategoriju ar citiem laukiem nevarēja pievienot, nemainot tabulu.
- Kas nebija skaidrs: bija jāatkārto kā strādā REFERENCES
- Cik stundu aptuveni: 5


### 2026-10-20 - Automātiska ikdienas vākšana PythonAnywhere

- Ko izdarīju:
  - Izveidoju PythonAnywhere kontu un paaugstināju uz Developer plānu, jo bezmaksas plānā nav ieplānotu uzdevumu un ss.lv nav atļauto lapu sarakstā.
  - GitHub izveidoju tokenu tikai šim repo, ar tiesībām tikai lasīt, un ar git clone lejupielādēju kodu uz servera.
  - Uz servera izveidoju .venv, instalēju requirements.txt; visi 42 testi zaļi arī tur.
  - Pārbaudīju ar vaksanas_tests.py, ka ss.lv atbild serverim.
  - Augšupielādēju esošo datubāzi (17.–19.10), lai vēsture turpinās.
  - Izveidoju ieplānoto uzdevumu: katru dienu 04:00 UTC palaiž savakt.py.
  - Šodienas vākšanu palaidu ar roku uz servera - visas 12 sadaļas done, ~36 minūtes.
- No šī brīža savakt.py palaižu tikai uz servera, ne savā datorā, lai nebūtu divas atšķirīgas datubāzes.
- Cik stundu aptuveni: 1,5


### 2026-10-17 - SQLite datubāze un ikdienas vākšana

- Ko izdarīju:
  - storage/db.py: SQLite datubāze ar divām tabulām. listings - katrs sludinājums vienreiz ar first_seen un last_seen; crawl_runs - vākšanas dienasgrāmata. Funkcijas connect, save_listings, save_crawl_run.
  - scripts/savakt.py: ikdienas vākšana skripts. katrai kategorijai un markai apiet visas lapas un saglabā datubāzē.
  - Auto tikai populārākās markas (11), Alfa Romeo izņemts.
- pirmā īstā vākšana 17.10 - dati saglabāti datubāzē; otrajā palaišanā visi sludinājumi "atkārtoti", tātad first_seen/last_seen strādā.
- Nākošreiz jāizveido automātiska palaišana katru dienu (serveris vai PythonAnywhere).
- Cik stundu aptuveni: 4


### 2026-10-16 - papildinājums: parsers pabeigts, crawler

- Ko izdarīju: parse_list_page - 6. funkcija, kas savieno visas pārējās: no HTML izveido soup, nolasa galveni, katru sludinājuma rindu, lapas numuru un nākamo lapu, atgriež ListPage.
- crawler.py sākot no vienas adreses, ielādē lapu pēc lapas, līdz saraksts beidzas.
Šis modulis ved procesu (ielādēt -> nolasīt -> iet tālāk). Pašu ielādi dara fetcher.py, lapas nolasīšanu ss_list_parser.py.
- Īsts tests ar ss.lv (vaksanas_tests.py), apvieno katru līdz šim uzrakstīto funkciju. Viss strādā.
- Cik stundu aptuveni: 2,5


### 2026-10-16 - ss_list_parser (ne līdz galam pabeigts)

- Ko izdarīju: ss_list_parser.py - ss.lv saraksta lapas nolasīšana ar BeautifulSoup. Uzrakstītas 5 no 6 funkcijām:
  - clean_text - notīra liekās atstarpes;
  - page_number - iegūst lapas numuru no adreses;
  - column_fields - iegūst lauku nosaukumus no tabulas galvenes;
  - parse_row - viena sludinājuma rindu pārvērš par RawListing;
  - next_page_url - iegūst saiti pogai "Nākamie" vai None.
- Kas nebija skaidrs: kā strādā BeautifulSoup; find, find_all, get_text, get. Tās ir BeautifulSoup metodes, izņemot vārdnīcas get.
- Cik stundu aptuveni: 3

### 2026-10-15 - fetcher.py, models.py, categories.py

- Ko izdarīju: 
  - fetcher.py, jeb lapu ielādētājs no ss.lv. Ielādē vienu lapu un atgriež html saturu un statusa kodu.
  - common/models.py - datu struktūras:
    - RawListing - viena sludinājuma rinda tieši tāda, kā lapā (ad_id, url, title, region, fields).
    - ListPage - visa saraksta lapa (listings, current_page, next_url, skipped_rows).
  - config/categories.py - kategoriju iestatījumi: CategoryProfile (key, title, columns, entry_urls) un divi profili IPHONE un AUTO.
- Kāpēc tā: models.py un categories.py jāraksta pirms parsera un crawler, jo tos izmanto visi pārējie faili, bet paši tie neizmanto nevienu citu.
- Kļūdas, ko atradu:
  - tuple(RawListing) kā tipa norāde - apaļās iekavas izsauc funkciju, tāpēc fails neielādējās; pareizi ir vienkārši tuple.
  - ListPage trūka @dataclass, bez tā nevar izveidot objektu ar laukiem.
  - columns vārdnīca bija otrādi ("model": "Modelis"). Vārdnīcā meklē pēc atslēgas, tāpēc atslēgai jābūt tekstam no lapas ("Modelis": "model").
  - Vārdnīcā starp pāriem un starp argumentiem trūka komatu.
  - Tuple ar vienu elementu vajag komatu beigās: ("adrese",). Bez komata tas ir tikai teksts iekavās.
  - Lauka nosaukums "Price" ar lielo burtu - visās kategorijās jābūt vienādiem nosaukumiem ("price").
  - /lv/transport/cars/ nav sludinājumu saraksts, bet tikai marku saraksts; sākuma adresei jābūt konkrētai markai.
- Ko darīt nākamreiz: uzrakstīt ss_list_parser.py (BeautifulSoup); tas savienos fetcher, models un categories.
- Cik stundu aptuveni: 3,5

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
| D7 | "Pērku" sludinājumi netiek glabāti kā cenas | tiem nav pārdošanas cenas, glabāti kā teksts, analīzē izslēgti |
| D8 | iPhone modeļa neatbilstība tiek atzīmēta, nevis labota | nevar zināt, kurš no diviem ir pareizs |
| D9 | Auto sākuma adreses pa vienai katrai markai (entry_urls) | ss.lv auto ir atsevišķs saraksts katrai markai; viena saraksta "Nākamie" neved uz nākamo marku |
| D10 | Auto: tikai populārākās markas | lielākais sludinājumu skaits; mazāk pieprasījumu ss.lv; mazām markām pārāk maz datu |
| D11 | Katrs sludinājums datubāzē vienreiz ar first_seen un last_seen | ss.lv sludinājumā cenu mainīt nevar (tikai pārpublicējot ar jaunu id), tāpēc nav jāglabā katras dienas kopija |
| D12 | Vākšanas dienasgrāmata (tabula crawl_runs) | lai atšķirtu sludinājuma īstu pazušanu no datu nevākšanas tajā dienā |
| D13 | Vērtības glabātas kā teksts no lapas (piem. "1,290 €") | skaitļos pārvērš analīzē ar values.py |
| D14 | Sludinājums skaitās pazudis tikai, ja nav redzēts vairākas dienas pēc kārtas | vākšanas laikā saraksts pārbīdās (jauni/dzēsti sludinājumi), tāpēc viens sludinājums var tikt redzēts divreiz vai palaists garām |
| D15 | Lapu skaits nav precīzs sludinājumu skaita mērs | BMW un Toyota sarakstā ir 60 sludinājumi lapā, pārējām markām 30 |
| D16 | Ikdienas vākšana PythonAnywhere (EU serveris), katru dienu 04:00 UTC | dators nav vienmēr ieslēgts; serveris Eiropā; ss.lv serveri nebloķē (pārbaudīts) |
| D17 | Auto sludinājumiem reģions netiek glabāts | ss.lv auto saraksta lapā reģiona nav, tas ir tikai detaļlapā (skat. D4) |
| D18 | Datubāze sadalīta 6 tabulās | nav tukšu kolonnu; jaunai kategorijai pietiek ar jaunu detaļu tabulu; sadaļa un kategorija glabātas vienreiz |
| D19 | Apstrādātie dati netiek glabāti, apstrādes modulis tos katru reizi aprēķina no teksta un nodod analīzei (aizstāts ar D21)| viens datu avots (D13). Values.py uzlabojumi uzreiz attiecas uz visiem datiem. Ātrums pietiekams (~75 000 sludinājumu dažās sekundēs) |
| D20 | Analīzē neizmanto "pērku" sludinājumus, sludinājumus bez cenas un citu marku sludinājumus. Tie paliek datubāzē ar atzīmi exclude_reason (buy, no_price, other_brand). Ja gadā, atmiņā vai stāvoklī ir "-", vērtība ir tukša, bet sludinājums paliek. | Pērku sludinājumiem nav pārdošanas cenas (D7). Citas markas sabojātu marku statistiku. Atzīme ļauj saskaitīt, cik sludinājumu izslēgts un kāpēc. |
| D21 | Apstrādātās vērtības glabā datubāzē blakus tekstam no lapas (kolonnas ar galotni _raw). Aizstāj D19. | Skaidrāka datu plūsma, ko ieteica vadītāja. Teksts paliek kā avots, un process katru reizi pārrēķina visu, tāpēc vērtības vienmēr atbilst values.py. |
| D22 | "Maiņai" sludinājumi citas markas sarakstā netiek pārvietoti, tie izslēgti kā other_brand | Tikai ap 0,6 % sludinājumu |
| D23 | Pārpublicēšanu nosaka pēc sakrītošiem laukiem un virsrakstu līdzības (auto vismaz 0,50, iPhone vismaz 0,90) | Robežas izvēlētas pēc novērtētiem pāriem |
| D24 | Pārpublicēšanas pāri glabājas tabulā reposts, ko katru dienu pārrēķina | Saite starp diviem sludinājumiem, vēsture paliek tabulā listings |
| D25 | Segmenti. Auto marka, modelis, gads. iPhone modelis, atmiņa, stāvoklis. Vismaz 5 dienā aktīvi sludinājumi | Gads un stāvoklis visvairāk ietekmē cenu |
| D26 | Izdevīgumu nosaka pēc segmenta kvartilēm un John Tukey robežām (1,5 IQR) | standarta metode, pielāgojas katra segmenta cenu izkliedei |
| D27 | Saskarnes lapām ir kopīga veidne base.html ar navigāciju | Kopīgā daļa ir vienā vietā, un katra lapa satur tikai savu saturu |
| D28 | Ķēžu lapā rāda tikai ķēdes ar cenas maiņu, kuru jaunākais sludinājums redzēts pēdējā vākšanā | Administratoram svarīgas tās preces, kas vēl ir pārdošanā |
| D29 | Izdevīguma lapā rāda tikai sludinājumus ar izdevīgumu Izdevīgs | Pirmie pēc novirzes ir aizdomīgi lēti sludinājumi |
| D30 | Saskarne darbojas PythonAnywhere ar iebūvēto paroles aizsardzību | Lapās ir sludinājumu virsraksti un saites, ko nedrīkst publicēt, un paroli nav jāprogrammē |
| D31 | Atkārtotam sludinājumam atjauno price_raw ar jaunāko redzēto cenu. Aizstāj D11 cenas daļu. | ss.lv ļauj mainīt cenu esošā sludinājumā, un analīzei vajag pašreizējo cenu. Noņemtiem sludinājumiem paliek pēdējā zināmā cena. |
| D32 | Cenu vēsturē vispirms atlasa pieprasītā segmenta sludinājumus un tikai tad iet pa vākšanas dienām | Iepriekš katrā dienā grupēja visus sludinājumus, lai paņemtu vienu segmentu, un lapa ielādējās ap 12 sekundēm |