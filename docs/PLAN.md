# Plán OCR-boy (pracovní název) – OCR na steroidech

Stav 2026-12-08, první sešna. Zadání doslova: `docs/ZADANI.md`. Research se zdroji: `docs/RESEARCH.md`. Rozhodnutí: `docs/DECISIONS.md`.

## 0. Cíl jednou větou

Ze skenu, fotky nebo PDF udělat **redukcionistický obraz stránky** (text, odstavce, tabulky, linky, razítka a podpisy jako obrázky,
zarovnání, tučné a kurzíva) tak, že **každý znak, který nástroj neoznačí, je správně s pravděpodobností aspoň 99,9 %** – a to,
čím si jistý není, ukáže na první pohled vedle zdroje.

### Co přesně znamená „99,9 %“ (měřitelně)

| Číslo | Definice | Cíl |
|---|---|---|
| **T – tichá chybovost** | chybné znaky, které nástroj **neoznačil**, / všechny znaky | **≤ 0,1 %** v každé třídě poškození kromě ručního písma; u čísel **0** na čistých skenech |
| A – automatická přesnost | 1 − CER bez ruční kontroly | ≥ 99,9 % čistý sken 300 DPI; ≥ 99 % fotka a horší |
| F – míra označení | označená slova / všechna slova | ≤ 3 % na skenech, ≤ 8 % na fotkách (víc = únava z poplachů) |
| S – struktura | buňky tabulek přesně, hranice odstavců, pořadí čtení | tabulky s linkami ≥ 98 % buněk, odstavce ≥ 95 % |

Proč T, ne jen A: chyba, o které víš, stojí vteřinu; chyba, o které nevíš, stojí kontrolu celého dokumentu. Pravidlo tří:
0 chyb v *n* znacích znamená s 95% jistotou chybovost pod 3/*n* → **prokázat 0,1 % chce aspoň 3 000 znaků bez tiché chyby na třídu**;
zkušební sada má proto ~1 500 znaků na stranu a ≥ 20 stran na třídu.

## 1. #5Why – proč OCR programy „to podělají“

**Problém A: chybné znaky.**
1. Proč vadí? Uživatel musí zkontrolovat všechno, takže OCR práci neušetří.
2. Proč všechno? Program neříká, kde se spletl (nebo označuje nesmyslně).
3. Proč to neví? Posuzuje se sám sebou – jistotou jednoho modelu.
4. Proč to nestačí? Jistota ≠ správnost: v PDF-boy jistota stránky s přesností skoro nesouvisela (r 0,16–0,46) a nastavení
   s nejvyšší jistotou (psm 11) mělo nejhorší čísla. Jeden model se mýlí systematicky a sebevědomě.
5. Proč? **Chybí nezávislý svědek.** → Kořen: ověření nezávislým principem (jiný motor, jiná předúprava, kontrola bez rozpoznávání).

**Problém B: rozbitá struktura (tabulky jako textová pole, Enter na konci každého řádku).**
1. Proč se tabulka rozpadne? Převodník ukládá polohu každého kousku textu, ne buňky.
2. Proč? Jeho cílem je, aby to **vypadalo** stejně (Word „přesný vzhled“).
3. Proč je to špatně? Vzhled se v editoru neudrží a upravit to nejde.
4. Proč nemá model odstavce a tabulky? Chybí mu pravidla rozvržení (odsazení, mezery, linky, zarovnání sloupců) a kontroly smyslu.
5. Proč? **Špatně zvolený cíl.** → Kořen: cíl je struktura s minimem formátování (Ondřejův „redukcionistický obraz“), ne duplikát.

**Problém C: znaky, se kterými Word/Excel bojuje.** Řídicí znaky z OCR (0x0B, 0x0C, U+FFFE…) jsou v XML 1.0 zakázané →
„nečitelný obsah“. Kořen: chybí filtr kódové sady na výstupu. → Jeden čisticí krok pro všechny exporty + test.

## 2. #ExpertiKonzilium – pět pohledů

| Expert | Doporučení | Varování |
|---|---|---|
| **OCR inženýr** (Tesseract, ABBYY) | Dva motory s **odlišnou architekturou i daty** (Tesseract LSTM se slovníkem × PP-OCRv5 CTC bez slovníku), hlasovat po znacích po zarovnání. Předúprava rozhoduje víc než motor: výška znaků ~32 px, narovnání listu, světlo. Sklon narovnat jen když to na výřezu zlepší čtení. | Stejná chyba v obou motorech projde (diakritika při nízkém rozlišení). PP potřebuje těsný výřez řádku. |
| **Statistik kvality dat** | Měřit tichou chybovost, ne „přesnost“. Kalibrovat prahy na syntetické sadě se známou pravdou, pak na Ondřejových dokumentech **lokálně** (pravda ručně, nic do repa). Váhy motorů podle třídy znaků (diakritika, číslice, interpunkce) z měření. | Bez ≥ 3 000 znaků na třídu je „99,9 %“ jen tvrzení. Syntetika nenahrazuje skutečné skeny – říct to nahlas. |
| **Typograf a rozvržení** | Odstavce z geometrie: odsazení první řádky, větší mezera, krátký poslední řádek, konec věty. Dělení slov: spojovník na konci + malé písmeno dál → slít (pozor „česko-“). Sloupce z prázdných svislých pruhů. Tabulka: linky → mřížka; bez linek jen při zarovnání ≥ 3 řádků ve ≥ 2 sloupcích. | Kontroly smyslu: 30 tabulek na stránce, tabulka 1 × N, sloupec bez textu, linka mezi odstavci ≠ tabulka. |
| **Inženýr formátů Office** | DOCX bez textových polí: odstavce, skutečné tabulky (`w:tbl`, sloučené buňky), razítko a podpis jako obrázek v řádku, odsazení jako odsazení odstavce nebo tabulátory s pevnými zarážkami. XLSX: čísla jako čísla (český formát), nuly na začátku a dlouhé kódy jako text, každá tabulka list. | XML 1.0 zakázané znaky, buňka Excelu max 32 767 znaků, nezlomitelné mezery v číslech (1 390) převést rozumně. |
| **UX ověřování** (jako ABBYY Ověření) | Plocha zdroj ↔ výstup se stejným posunem a zoomem; najetí myší zvýrazní totéž slovo na obou stranách; nejisté znaky podbarvit; **Tab = další nejisté**, Enter potvrdit, varianty z obou motorů; u řádku malý ukazatel „znaků v obraze / ve výstupu“. | Žádné podbízení a dlaždice; víc než ~5 % označených slov = lidé přestanou číst označení. |

**Shoda:** dva nezávislé motory + kontroly bez rozpoznávání + ověřovací režim. **Spor:** OCR inženýr chce třetí motor hned,
statistik až když změřeně sníží tichou chybovost (stojí +90 MB a čas). **Rozhodnutí:** dva motory teď, třetí (OnnxTR parseq,
nebo OCR z Windows na Ondřejově stroji) až podle měření.

## 3. #MentalModels

- **Occamova břitva:** nejlevnější cesta ke spolehlivosti není větší model, ale druhý svědek a poctivé označení neshody.
- **První principy:** OCR je odhad. Spolehlivost = nezávislost chyb. Chyby jsou nezávislé, když se liší (1) vstup (předúprava,
  měřítko), (2) model (architektura, data, slovník), (3) kontrola (fyzika obrazu: kolik tahů je na řádku, jak široké je slovo).
- **Inverze – jak udělat nejhorší OCR:** jeden motor; tvrdit 99 % a nic neoznačit; z každého řádku odstavec; tabulky jako textová pole;
  výstup s neplatnými znaky; posílat dokumenty na server; ztratit razítko. → Každý bod je zákaz v tomto projektu (test na každý).
- **Druhý řád důsledků:** (1) Když označím moc, uživatel přestane kontrolovat → tichá chybovost v praxi roste: hlídat F stejně jako T.
  (2) Když bude jádro dobré, PDF-boy ho převezme → stabilní rozhraní (příkazová řádka s `--json` a verzí schématu), žádné Qt v jádře.
  (3) Když motory spolu „souhlasí“ jen proto, že čtou stejně zkažený obraz, shoda klame → pro kontrolní čtení jiná předúprava.

## 4. #ParetovoPravidlo – 20 % práce, 80 % užitku

| Pořadí | Co | Proč (důkaz) |
|---|---|---|
| 1 | Předúprava: list a perspektiva, světlo, sklon s A/B zkouškou, výška znaků ~32 px | největší naměřené skoky (fotky 71 → 94 %, skill +9 bodů) |
| 2 | Druhý nezávislý motor + zarovnání + neshoda = označení | jediná cesta k tiché chybovosti; chyby motorů leží jinde (ověřeno) |
| 3 | Čísla: hlasování po číslicích, kontrolní čtení výřezu ve dvou měřítkách, tvar (datum, částka) | čísla jsou to, na čem záleží; 26 z 27 chyb odhalilo kontrolní čtení |
| 4 | Tabulky s linkami → mřížka → DOCX/XLSX | stížnost č. 1 u všech převodníků |
| 5 | Odstavce (slučování řádků, dělení slov) | stížnost č. 2 |
| 6 | Ověřovací plocha zdroj ↔ výstup s Tab na další nejisté | z „OCR“ dělá „ověřený text“ |

**Odloženo (80 % práce, 20 % užitku):** přesná písma a velikosti, obtékání obrázků, poznámky pod čarou, ruční písmo (jen označit),
složité automatické tvary (kromě linek a rámečků), barvy textu, rovnice.

## 5. Jak to funguje (architektura)

```
vstup PDF / JPG / PNG / TIFF / BMP / WEBP
 └ stránky jako obraz: PDF obrázek i s maticí umístění (fotka pootočená o 93°), jinak vykreslení 300 DPI; text v PDF → nabídnout porovnání
 └ druh stránky: sken / fotka / snímek obrazovky / PDF s textem
 └ PŘEDÚPRAVA: list a perspektiva (fotka) → otočení 90/180/270 (OSD + zkouška čtením) → světlo a barva papíru
               → sklon (jen když zkouška na výřezu nezhorší čtení) → zvětšení na výšku znaků ~32 px
 └ OBJEKTY BEZ TEXTU: linky vodorovné a svislé, rámečky, barevná razítka (oddělit barvu), podpisy (nepravidelné tahy), obrázky, QR
 └ MOTOR A  Tesseract 5.5 best ces: bloky, řádky, slova, znaky s polohou, jistotou a alternativami
 └ MOTOR B  PP-OCRv5: (1) detektor najde oblasti textu → kontrola pokrytí (co A minul, se dočte)
                      (2) rozpoznávač přečte každý řádek z těsného výřezu → znaky s pravděpodobností a polohou
 └ ZAROVNÁNÍ A × B po řádcích (Levenshtein s cenou podle podobnosti tvarů: 0/O, 1/l/I, rn/m…) → HLASOVÁNÍ po znacích
     shoda → ✔ │ neshoda → rozhodne silnější důkaz (alternativy druhého motoru, slovník, tvar čísla) → ✔ rozhodnuto nebo ? nejisté
 └ KONTROLY (nezávislé na rozpoznávání):
     · počet znaků na řádku z obrazu (spojité tahy + šířka znaku) × ve výstupu → chybí / přebývá
     · inkoust bez textu (nepřečtená plocha), text mimo inkoust (halucinace)
     · slovník (čeština z Tesseractu), tvar čísel (datum, částka, desetinná čárka), součty v tabulkách
     · smysl struktury: počet tabulek, prázdné sloupce, tabulka 1 × N, linka mezi odstavci
 └ ROZVRŽENÍ: řádky → odstavce (dělení slov) → sloupce → tabulky (mřížka z linek / zarovnání) → razítka a podpisy jako obrázky
 └ MODEL DOKUMENTU (JSON se schématem a verzí): stránka → blok (odstavec, tabulka, obrázek, linka) → řádek → slovo → znak + stav
 └ VÝSTUPY: okno (vpravo) · DOCX · XLSX · TXT · Markdown · HTML · PDF s textovou vrstvou · JSON pro PDF-boy
```

Stav znaku: **✔ shoda** (oba motory) · **✔ rozhodnuto** (neshoda vyřešená silným důkazem) · **? nejisté** (ukázat) ·
**✎ opraveno** (uživatel) · **∅ chybí** (kontrola počtu znaků našla mezeru, kterou nic nepřečetlo).

### Moduly

| Modul | Co |
|---|---|
| `ocrboy/core/load.py` | soubory → stránky (obraz, DPI, převod souřadnic) |
| `core/prep.py`, `core/photo.py` | předúprava; fotka (převzato z PDF-boy `ocr_photo.py`, D-040) |
| `core/eng_tess.py`, `core/eng_pp.py` | motory A a B (B: vlastní CTC dekódování v ONNX Runtime, žádný Paddle) |
| `core/vote.py` | zarovnání a hlasování |
| `core/checks.py` | kontroly bez rozpoznávání |
| `core/layout.py`, `core/tables.py`, `core/marks.py` | odstavce a sloupce; tabulky; linky, razítka, podpisy |
| `core/model.py` | datový model, JSON, verze schématu |
| `core/pipeline.py` | celý běh stránky, časy kroků |
| `export/*.py` | DOCX, XLSX, text, PDF, čištění znaků |
| `cli.py` | `OCRboy-cli prevod soubor --json --docx --xlsx` (rozhraní pro PDF-boy) |
| `ui/*.py` | okno (Qt) – jádro se do okna nenačítá, běží v procesu na pozadí jako u PDF-boy |

## 6. Okno

```
┌ OCR-boy ─────────────────────────────────────────────────────────────────────────────┐
│ Soubor  Rozpoznat  Ověřit  Tabulky  Export  Nastavení          ← záložky (jedna řada)  │
│ [Otevřít] [Rozpoznat ▶] [Narovnat ✓] [Jazyk ces] │ [Další nejisté ⇥] │ [DOCX] [XLSX]  │
├──┬──────────────────────────────────┬──────────────────────────────────────────────────┤
│▤ │ ZDROJ                             │ VÝSTUP – redukcionistický obraz                  │
│✓ │ sken/fotka po narovnání           │ bílý papír, text na stejných místech,            │
│▦ │ rámečky slov při najetí myší      │ tabulky mřížkou, razítko a podpis jako obrázek,  │
│¶ │ nejisté žlutě, chybějící červeně  │ nejisté znaky podbarvené;  │ 42/42 │ ← znaky    │
│⚙ │ (stejný zoom a posun vpravo)      │ najetí myší = totéž slovo vlevo                  │
├──┴──────────────────────────────────┴──────────────────────────────────────────────────┤
│ strana 1/3 · 412 slov · shoda motorů 98,7 % · ke kontrole 9 · ● zelená · 6,1 s          │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

Levý úzký pruh ikon: Stránky (miniatury) · Ke kontrole (seznam nejistých s výřezy) · Tabulky · Struktura (strom bloků) ·
Nastavení. Vzhled a barvy z PDF-boy (`theme.py`, čárové ikony kódem); vpravo nikdy nic, co se podbízí.

## 7. Use casy (48)

**Vstupy:** 1 čistý sken 300 DPI · 2 sken z mobilní aplikace s vlastní (nespolehlivou) textovou vrstvou · 3 fotka na stole
(perspektiva, stín, list přes okraj) · 4 fotka vložená do PDF pootočená · 5 snímek obrazovky (72–96 DPI, barevné pozadí) ·
6 fax / kopie kopie · 7 vybledlý tisk, zažloutlý papír · 8 100 DPI drobné písmo · 9 zvlněný list, hřbet knihy · 10 vícestránkový
TIFF/PDF (dávka) · 11 PDF s textem (jen struktura + porovnání) · 12 text + vložený sken razítka.

**Obsah:** 13 formulář s políčky · 14 tabulka s linkami · 15 tabulka bez linek · 16 sloučené a víceřádkové buňky ·
17 dvousloupcový vědecký článek (abstrakt přes šířku, popisky obrázků) · 18 dopis s hlavičkou, razítkem a podpisem ·
19 laboratorní výsledky (µmol/l, 10^9/l, ↑↓, hvězdičky) · 20 seznamy a víc úrovní odsazení · 21 nadpisy, tučné, kurzíva, podtržení ·
22 prostrkovaný text a kapitálky · 23 čísla: data, částky s mezerou tisíců, desetinná čárka, procenta, ± · 24 čeština + angličtina
+ latina · 25 znaky § € ° µ × – „ “ ’ © ® · 26 šikmé razítko přes text · 27 ruční poznámka a podpis (neopisovat, obrázek) ·
28 čárový kód a QR · 29 logo a obrázek · 30 vodorovná linka mezi odstavci (není tabulka) · 31 rámeček kolem odstavce ·
32 záhlaví, zápatí, číslo strany · 33 tabulka otočená na šířku · 34 bílý text na tmavém pruhu · 35 podtržení přes písmena.

**Výstupy:** 36 kopírovat text bez tvrdých zalomení · 37 DOCX k úpravě ve Wordu · 38 XLSX jen tabulky · 39 TXT / Markdown ·
40 prohledávatelné PDF · 41 JSON pro PDF-boy · 42 dávka ze složky.

**Kontrola:** 43 Tab na další nejisté, oprava, potvrzení · 44 zdroj a výstup vedle sebe, protějšek pod myší · 45 počty znaků na řádku ·
46 semafor stránky a co dělat · 47 „změř přesnost na mém dokumentu“ (dokument s textem: vykreslit → přečíst → porovnat) ·
48 odolnost: 300MB sken, fotka 8000 px, poškozené PDF, heslo, diakritika a dlouhé cesty.

## 8. Měření a kontroly (bez nich se nic neladí)

- `tests/gen_cases.py`: vymyšlené stránky se známou pravdou (text, polohy slov, řádky, odstavce, buňky tabulek, razítka, podpisy).
  Druhy: dopis s razítkem a podpisem, formulář, tabulka s linkami, tabulka bez linek, dvousloupcový článek, laboratorní výsledky.
  Písma: Liberation Sans, Liberation Serif, DejaVu Sans, Liberation Mono. Poškození: čistý 300 DPI, 150 DPI JPEG, sklon 2°
  a 7°, otočeno 90°, foto s perspektivou a stínem, vybledlé, kopie kopie, 100 DPI, zvlnění.
- `tests/bench.py` → `docs/MERENI.md`: A, T, F, čísla, tiché chyby v číslech, buňky, odstavce, čas; po druhu a po poškození.
- Brány: čistý sken T ≤ 0,05 %, 0 tichých chyb v číslech; každá třída kromě zvlnění T ≤ 0,1 %; F ≤ 5 %.
- Ondřejovy dokumenty: příkaz „Změřit přesnost“ s ručně opsanou pravdou – výsledek jen souhrnná čísla, dokumenty nikdy do repa.

## 9. Etapy

| Etapa | Obsah | Hotovo když |
|---|---|---|
| **E0** (tato sešna) | repo, plán, generátor a měření, jádro A + B + hlasování + kontroly, příkazová řádka, první okno se zdrojem a výstupem, DOCX/XLSX základ | měření běží a dává čísla A, T, F; okno ukazuje zdroj a výstup |
| E1 | rozvržení: odstavce, sloupce, tabulky s linkami, razítka a podpisy; exporty pořádně | brány struktury na syntetice |
| E2 | ověřovací režim (Tab), úpravy výstupu, tabulky bez linek, slovník, třetí motor podle měření | T ≤ 0,1 % ve všech třídách |
| E3 | sestavení pro Windows (CI, zip), kouřová zkouška okna na Windows, výkon na T460 | Ondřej rozbalí a spustí |
| E4 | napojení do PDF-boy (okno „Převod – pracovní kopie“ volá jádro) – po dohodě se sešnou PDF-boy | PDF-boy převede sken do DOCX/XLSX |
| E5 | ladění na Ondřejových dokumentech (lokálně, s jeho souhlasem) | čísla z jeho dokumentů v STAV.md |

## 10. Rizika

| Riziko | Dopad | Opatření |
|---|---|---|
| Oba motory se spletou stejně (diakritika, slité číslice) | tichá chyba | slovník, počet znaků z obrazu, kontrolní čtení v jiném měřítku; měřit korelaci chyb |
| PP-OCRv5 slabší na patkových ť ď a na češtině | víc neshod | váhy motorů po třídách znaků z měření |
| Velikost složky (Qt + OpenCV + onnxruntime + modely ~ 300 MB) | pomalé kopírování | opencv-headless, výjimky v PyInstalleru, hlídat v CI |
| Rychlost na T460 | čekání | motor B jen na řádky, detekce mobile, vlákna; cíl ≤ 10 s na stranu |
| Syntetika ≠ skutečné skeny | falešný pocit jistoty | říkat nahlas; měřit na jeho dokumentech lokálně |
| Licence PyMuPDF (AGPL) | celý nástroj AGPL | pro soukromé použití bez problému; zapsáno v README |

## 11. #FAQ

1. **Opravdu to bude 99,9 %?** Na čistém skenu automaticky ano (cíl A). Na špatné fotce ne – ale cíl je, aby z toho, co nástroj
   neoznačí, bylo špatně nejvýš 1 znak z 1 000 (T). Označené projdeš klávesou Tab.
2. **Proč dva motory a ne jeden lepší?** Lepší jeden motor pořád neví, kde se plete. Dva různé se pletou na různých místech –
   neshoda ukáže chybu, kterou by jistota jednoho modelu neprozradila.
3. **Proč ne AI jako ChatGPT na čtení?** Velké modely si umí text domyslet (halucinace) a jsou pro T460 moc velké. Tady se každý znak
   opírá o obraz.
4. **Pošle se dokument někam?** Ne. Vše běží v počítači, nástroj síť nepoužívá.
5. **Co ruční písmo?** Nečte se – podpis a poznámka se přenesou jako obrázek a označí.
6. **Bude výstup vypadat jako originál?** Ne úplně schválně: stejné rozložení, tabulky, odstavce, tučné a kurzíva, ale ne přesná písma.
   Ve Wordu se to dá upravit, protože to nejsou textová pole.
7. **Co tabulka z fotky?** Fotka se narovná, linky dají mřížku, buňky jdou do Wordu jako tabulka a do Excelu jako list s čísly jako čísly.
8. **Jak poznám, že je výsledek spolehlivý?** Semafor stránky, počet míst ke kontrole a u každého řádku „znaků v obraze / ve výstupu“.
9. **Jak to bude spolupracovat s PDF-boy?** Jádro má příkazovou řádku s výstupem JSON; PDF-boy ho může volat jako proces (stejně jako dnes své OCR).
10. **Co když se mi výsledek nelíbí?** Ukážeš mi, co vidíš (ne čísla z dialogů), a já přidám vymyšlený případ, který tu situaci napodobí,
    změřím, opravím a hlídám testem.

## 12. #ELI20 – vysvětlení pro vzdělaného laika

Počítač na obrázku nevidí písmena, jen tečky. OCR je odhad: „tenhle shluk teček nejspíš je ř“. Běžné programy mají jednoho odhadovače
a ten o sobě říká, jak moc si je jistý – jenže sebevědomý odhadovač se plete sebevědomě. My postavíme dva odhadovače, kteří se to učili
jinak (jeden čte celé řádky a zná české slovo, druhý jde po tvarech znaků bez slovníku), a k nim dva „úředníky“, kteří nečtou vůbec:
jeden spočítá, kolik znaků na řádku je vidět, druhý hlídá, že čísla vypadají jako čísla a tabulka jako tabulka. Kde se všichni shodnou,
je to skoro jistě správně. Kde se neshodnou, program to nerozhodne potichu, ale ukáže ti to – vlevo obrázek, vpravo přepis na stejném
místě. Druhá polovina úlohy je skládačka: z přečtených řádků poznat odstavce, sloupce a tabulky, aby se dokument dal dál upravovat ve
Wordu a Excelu, a nebyl to jen „obrázek textu“ rozsekaný do políček.
