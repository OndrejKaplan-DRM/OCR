# Lekce projektu OCR-boy

Max 40 řádků. Formát: `- [rozsah] pravidlo. (důkaz, datum)`.

- [OCR více motory] Dva motory různé architektury dělají chyby na jiných místech: Tesseract kazí ° ± § Ú (čte % + $ U), PP-OCRv5 kazí ď ť (d'), mezery a čárky; shoda je silný důkaz, neshoda dobré označení. (ruční zkouška a měření 1–3, 2026-12-08)
- [PP-OCRv5 rozpoznávač] Chce těsný výřez řádku: s okrajem 30 px ztratil polovinu znaků. Vodorovný okraj nevadí, svislý ano; okraj omezit polovinou mezery k sousednímu kusu, jinak čte písmeno ze sousední buňky. (měření 3, 2026-12-08)
- [měřítko písma ze spojitých tahů] Prostý medián výšky tahů na zrnité kopii určí tečky šumu (4 body místo 17) a stránka se nepřečte; tečky menší než desetina typické plochy tahu vyřadit. (formular/serif/kopie 0 % → 91 %, 2026-12-08)
- [OSD Tesseractu] Otočení o 180° s jistotou nad prahem bylo na vybledlé stránce špatně; otočení přijmout jen po zkoušce čtením. Zkušební pás řezat v mezerách mezi řádky, jinak zamítne i správné narovnání sklonu. (tabulka/serif/vybledle −4,9 % → 99,4 %; sklon 6° zamítnut, 2026-12-08)
- [měření OCR párováním řádků] Krátký řádek pravdy („1“, „12“) najde částečné zarovnání uvnitř delšího slova a započítá falešné chyby; nejdřív hledat celé slovo. (tabulky 91,9 → 99,9 % beze změny OCR, 2026-12-08)
- [hlasování a čísla] Mezera nebo čárka, kterou vidí jen jeden motor, je v čísle tichá chyba: rozhodovat podle tvaru čísla (tisíce = 1–3 číslice, mezera, 3 číslice; za desetinnou čárkou mezera nikdy). (výplatní páska 18 → 8 slov ke kontrole, „39, 90“ v neproporcionálním písmu, 2026-12-08)

- **Obdélníky znaků a slov od motorů nejsou geometrie** (2026-12-08, Ondřejova výplatnice): Tesseract u nuly vrátil obdélník
  jen kolem otvoru. Účaří, výšku písma a polohu slov měřit ze spojitých tahů v obraze řádku (`core/typo.py`).
- **Barva inkoustu = barevnost max−min, ne sytost HSV** (2026-12-08, notářský zápis): tmavý namodralý text má S > 70.
  Razítko od zabarveného textu odliší sousedství s tmavými tahy a barevnost tmavých bodů, ne podíl barevných bodů.
- **Malá změna obrazu překlopí hraniční pravidlo hlasování** (2026-12-09): mezera za tečkou v datu závisela na tom, jestli ji
  viděly oba motory. Při regresi v měření nejdřív porovnat výstup starého a nového kódu řádek po řádku (git worktree), ne hádat.
- **Tesseract přes tesserocr: `lstm_choice_mode=2` (alternativy znaků) mění i hlavní čtení** (2026-12-09): s režimem 0
  skutečné dokumenty tichá chybovost 0,98 → 0,81 %, čísla 88 → 91 %; vymyšlené strany 1,53 → 1,50 %. Alternativy brát z druhého motoru.
- **Tichou chybovost na formulářích měřit po slovech, ne zarovnáním řádků** (2026-12-09): formulář na fotce se rozpadá na
  řádky jinak než pravda; zarovnání po řádcích dalo na skenu 11,5 % místo 0,34 % (sousední slova jako chyby). `tests/bench_real.py`.
- **Čárku od tečky měřit proti spodku sousedních číslic, ne proti účaří řádku** (2026-12-09): účaří na fotce kolísá ±0,2 výšky
  písma; hloubka pod číslicemi dělí čárky (0,13–0,22) od teček (−0,03–0,07). `core/digits.py`.
- **Prázdné čtení jednoho motoru nesmí zahodit jisté čtení druhého** (2026-12-09): pravidlo „znak jen u B nevkládat“ smazalo
  celé buňky čísel, které PP-OCR četl s jistotou 1,0. A ani slovník nesmí rozhodnout neshodu písmeno/číslice („l|1“).
- **Digitální PDF nečíst OCR: nejdřív viditelná textová vrstva** (2026-12-10, Ondřejovo PDF z účetního programu): OCR na
  stranách s přesným textem dávalo tichou chybovost 0,5–5,3 % a desítky nesmyslů ke kontrole; vrstva je přesná za 0,01 s.
  Neviditelná vrstva (režim vykreslení 3) je OCR skenovací aplikace a pravdou není. `core/textlayer.py`.
- **Formulář bez linek do Wordu jako řádky s tabulátory, ne tabulka** (2026-12-10): tabulka z rozvržení slévala popisky
  různých řad do buňky (Ondřej: „působí to amatérsky“); řady podle účaří a tabulátory na místech sloupců zdroje drží
  dvojice popisek → hodnota stejně jako text (Word 88,3 % = text). `export/form.py`.
- **Fotka listu přes celý záběr: narovnání listu jen s pojistkami** (2026-12-10, D-030): čtyřúhelník z okrajů podkladu
  zkosil text o 20–25° nebo uřízl spodek. Nalezený list se nebere, když mimo něj zůstane > 4 % textových komponent nebo
  zhorší sklon dlouhých řádků o > 2,5°; sklon z řádků, ne z projekce (ta u dopisu s razítkem ukázala 3°). 22 fotek: znaky
  66,8 → 98,7 %. Prohnutý list: parabola sklonu řádků + remap.
- **Čárka nad i: slovník bez četností nestačí, četnost jen u drobného písma** (2026-12-10, D-031/D-032): slovník z Tesseractu
  má tvary bez čárek („Misto“) a nemá platné tvary („poučeni“), takže opravuje správné. Četnost slov (wordfreq) rozhoduje
  jen tam, kde obraz rozhodnout nemůže (zdroj < 10,5 bodu); jinak vzácný správný tvar zkazí. Průchod až v pořadí čtení,
  jinak se „opraví“ kus rozděleného slova. Skeny 100 dpi: tiché diakritiky 38 → 18 slov.
- **Část listu vzhůru nohama se čte po řádcích a celá oblast se otočí kolem středu** (2026-12-10, D-031): otočení stránky
  rozhoduje pás uprostřed; jednotlivé otočené řádky bez skupiny by se přečetly v obráceném pořadí. Strana 22 → 64 %.
