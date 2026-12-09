# Zadání (doslova)

## Ondřej, 2026-12-08 21:07 – založení repa

> https://github.com/OndrejKaplan-DRM/OCR
>
> Kristíno, dávám ti plnou kontrolu nad tímto repem.
>
> Hele, chtěl bych udělat pro soukromou potřebu opravdu kvalitní OCR detektor, který funguje opravdu 99.9%+ a má set testovacích kontrol pro ověření přesnosti a kontextu.
>
> Chci to jako externí nezávislý portable Tool, jehož jádro budeš ale moct případně používat také.
>
> Něco takovéhu už děláme v rámci PDF-Boy, tady to má být ale OCR na steroidech
>
> Hezké a jednoduché UI - designem něco jako náš PDF-Boy
>
> Udělej si ale vlastní research, projdi knihovny a GitHub, ať zde neobjevujeme kolo.
>
> Nejlépe by bylo projít znaky více nezávislými OCR principy a sledovat shodu.
>
> Chtělo by to ošetřit výjimky a nejistoty.
>
> UI, by mělo panel nahoře se záložkama a levý úzký panel s ikonkami
>
> Hlavní pracovní plocha by byla rozdělena: Vlevo zdroj (před konverzí), Vpravo výstup (po konverzi) s tím, že by ses snažila trefit i zarovnání a pozice a tabulky, tak, aby bylo možné snadno zkontrolovat zadání a výsledek.
>
> Kontrovala bys také počty znaků na řádku
> Text bys před samotnou izolací zkusila správně natočit, aby řádky byly rovně - pokud by to nevedlo k horšímu rozpoznání.
>
> Zkusila by ses zamyslet na větším množství UseCasů a dotáhneme to k dokonalosti.
>
> Podívej se, jak fungují podobné nástroje u Apple apod. Podívej se na GitHub a na různá rozšíření do Chrome apod. Podívej se, na co si uživatele často stěžují a co naopak vítají....
>
> Cíl není editovatelný duplikát, ale primitivními metodami dozažitelný redukcionistický obraz s minimem formátování (písma, rozteče řádků, speciální znaky, kódová sada, kurzíva, bold, tabulky, linie, zarovnání, odstavce, buňky)
>
> Udělej kontroly...
>
> V jiné sešně - pozor je to nepatrně odlišné zadání je toto - můžeš tedy něco převzít:"
> Kristíno, už se mi to začíná líbit. Super...
> Víš, co by byla superfunkce?
> Hele, umožnit otevřít špatně ofocený scan *.pdf nebo *.jpg a udělat z něj *.docx -> prostě ho konvertovat a být připraven na nejčastější prvky: tabulky, automatické tvary, razítka, podpisy...
> Tohle by bylo fakt super. Většina programů to nějak podělá. Word to umí tak nějak napůl, stejně tak LibreOffice...
> *.docx nebo další formáty by byly super mezičlánek. Nemuselo by to být dokonalé, ale funkční. Stačilo by se zaměřit na to, v čem tradiční software chybuje. Bývají to často tabulky a velké množství nepřesných znaků. Na tabulky a jednoduché automatické tvary by se dalo připravit předem. Vykašlat se na složitější formátování a zaměřit se na správné rozložení sloupců a řádků, správné odstazení (počet tabelátorů) a možnost kompatibiní úpravy následně ve Wordu tak, aby se tam nevyskytovaly nějaké invalidní znaky, s kterými Word nebo případně Excel bojuje. Udělat takovou primitivní dokonalost....
> Představ si - vyfotím si tabulku a ty mi jí hodíš z obrázku nebo PDFka s možností exportu do Wordu a Excelu.
> PDF-boy by měl speciální okno, u které ho by bylo zřejmé, že se jedná o jakési "provizórium", jakože je to taková speciální funkce, která není fundamentální funkcí PDFboye, ale nadstavbou... Jiné pozadí, třeba lehce šedé, okno s výrazně odlišným layoutem než jiná okna - aby bylo jasné pozor, toto není klasické PDF, teď pracujeme v jiném módu. Bylo by umožněno základní formátování, pár druhů písma, zarovnání a prace s tabulkami. Bylo by jasné, kde je text a kde už začíná nějaká tabulka...
> Proběhla by automatická kontrola (například, pokud by system detekoval 30 tabulek na jedná stránce, asi je něco špatně; pokud by sloupce a řádky nedávaly žádný smysl v kontextu systému - možná se nejedná o tabulku ale jen oddělení dvou paragrafů textů vodorovnou linií.
> Obsahuje text sloupečky? Jak by interpretoval vědecký článek?
> Konverze textu z PDF do Docx časno naráží třeba na to, že cancoury textu končí znakem "enter" a ruší spojitý text... Prostě by se nad tím dalo zamyslet a udělat vynikající aplikaci
> A PDFboy by měl umět zobrazovat také strom souborů a náhledy všech (s filtrem PDF), podobně jako to máme u PicsViewer.  Tato funkce by měla ikonku v hlavním panelu.... Byl by to takový "Průzkumník" - funkci můžeš hodně okopírovat z PicsVieweru....
> Snaž se ale držet ten čistý design, který máš teď. Ten se mi líbí,
> Prosím o hlubší zamyšlení a tvůj důvtip
> #ExpertiKonzilium #5Why #FAQ #MentalModels #ParetovoPravidlo #5Why #ELI20
> "
>
> Projdi si prosím i naše zbylá repa a pak si udělej plán co a jak
>
> Prosím o hlubší zamyšlení a tvůj důvtip
> #ExpertiKonzilium #5Why #FAQ #MentalModels #ParetovoPravidlo #5Why #ELI20
>
> Dodrž standardy a koukej do logů ať neopakuješ slepé uličky, zapisuj a loguj
> Udělej si v repu paměť
>
> /ocr-skeny /sw-standardy

## Upřesnění 2026-12-09 13:25 – dvě varianty (doslova)

> Vyvíjíme sofistikovaný OCR detektor s atraktivním a názorným UI, který budeme moct použít v našich dalších projektech ve dvou
> variantách: 1/ Plné (precizní a názorné OCR, více motorů a nezávislých kontrol; atraktivní; dává uživateli pocit kontroly nad
> transformací grafiky na text; snaha o subperfekcionismus) 2/ Redukované a rychlé (rychlé načítání, možnost použití v jiných
> nástrojích jako jejich součást; praktický a užitečný nástroj - snaha zachovat 95% kvality (1/), ale výrazně rychlejší
> a možnost integrovat do UI našich dalších aplikací

Rychlé volby téhož dne: rychlou variantu začít hned po měření na skutečných dokumentech; **aspoň 3× rychlejší** než plná
při kvalitě aspoň 95 % plné. Pravdu pro skutečné dokumenty přepisuje Kristína sama (Ondřejovy anglické verze dokumentů
slouží jen jako kontrola čísel) a ukládá ji do soukromého `OCR-testdata`.

## Trvalé zásady převzaté z PDF-boy a PicsVieweru (Ondřejovy, platí i tady)

- Přenosnost: jedna složka, žádná instalace, žádná admin práva; nastavení ve složce aplikace.
- Offline: žádná síť, telemetrie ani aktualizace; dokumenty neopouštějí počítač.
- Originál je svatý: výstupy vždy jako nové soubory, nic se nepřepisuje.
- Cílový stroj: Lenovo T460 (i5-6200U, 8 GB, 1920 × 1080 při 125 %), Windows.
- Repo je veřejné: žádné skutečné dokumenty, jména ani údaje třetích osob; zkušební dokumenty vyrábí program.
- Česky, tyká; rozhodnutí nabízet jako rychlé volby s doporučením; nepochlebovat; ptát se na to, co vidí, ne na technické parametry.
- Vzhled jako PDF-boy (moderní, hustý, bez podbízení); důležité na ráně, zbytek na 2–3 kliknutí.
