# Stav a předávka

Poslední sešna: **2026-12-08 večer** (první, založení repa). Další sešna začne oddílem **„Kde začít příště“** dole, pak `TODO.md`.

## Verze 0.1.0 (E0) – co je hotové

- **Plán a research:** `docs/PLAN.md` (cíl, definice 99,9 %, konzilium, 5Why, mentální modely, Pareto, 48 use casů, FAQ, ELI20, etapy),
  `docs/RESEARCH.md` (motory, hlasování, Apple/ABBYY/Windows/Chrome, stížnosti uživatelů, zdroje).
- **Jádro** (`src/ocrboy/core/`, bez Qt): PDF i obrázky (obrázek z PDF s maticí umístění), fotka → list a perspektiva (z PDF-boy),
  otočení 90/180/270° a sklon se **zkouškou čtením**, měřítko písma bez teček šumu, barevná razítka a podpisy jako obrázky,
  linky tabulek, zaškrtávací políčka ☐/☒, detekce řádků PP-OCRv5, **dva motory** (Tesseract 5.5 best ces + PP-OCRv5 latin)
  na stejném výřezu, **hlasování po znacích** (zarovnání, váhy po třídách znaků, naučené dvojice, slovník), číslice nikdy potichu,
  **kontrola počtu znaků na řádku z obrazu** (se svědkem), tučné z tloušťky tahu, velikost písma z výšky malých písmen.
- **Rozvržení:** tabulky s linkami (mřížka, sloučené buňky) i bez linek (mezery), dva sloupce článku, odstavce bez tvrdých zalomení
  s dělením slov, nadpisy, adresní bloky se zalomením, zarovnání, odsazení.
- **Výstupy:** DOCX (skutečné tabulky Wordu, odstavce, razítka/podpisy jako obrázky, nejistá slova žlutě), XLSX (čísla jako čísla,
  nuly na začátku a vzorce jako text, sloučené buňky), TXT, Markdown, JSON (schéma 1).
- **Příkazová řádka:** `OCRboy-cli prevod soubor [--docx --xlsx --txt --md --json]`, `stav`; `--proces` pro okno (a PDF-boy).
- **Okno** (PySide6, vzhled PDF-boy): nahoře záložky Domů/Ověřit/Export/Zobrazení/Nápověda, vlevo úzký pruh ikon (Ke kontrole,
  Stránky, Struktura, Informace), uprostřed **zdroj | výstup** se společným posunem a zoomem, slovo pod myší zvýrazněné na obou
  stranách, počty znaků u řádků, Tab = další nejisté, Enter = potvrdit, F2 = opravit, Ctrl+W/Ctrl+E = Word/Excel.
  Start okna 0,9 s bez jádra (test hlídá), rozpoznávání běží jako proces.
- **Sestavení pro Windows** v CI (`.github/workflows/build.yml`): zip v Releases (`prubezne`), zkouška sestavené aplikace.

## Co bylo ověřeno a kde

| Co | Linux (sandbox) | Windows (GitHub Actions) | Ondřejův T460 |
|---|---|---|---|
| Testy (29: jádro, výstupy, okno, celý běh přes proces) | ✔ | ✔ 28 + 1 opraven po běhu (písmo v testu) – běh 48163044255 | — |
| Sestavená aplikace: jádro přečetlo 37/37 slov zkušební stránky, DOCX/XLSX/TXT/JSON, okno přes proces OCRboy-cli | — | ✔ selftest, snímek okna ve větvi `ci-results` | **neověřeno** |
| Příkazová řádka na fotce faktury z generátoru | ✔ | ✔ 3,9 s, 3 slova ke kontrole | — |
| Měření na 40 vymyšlených stranách | ✔ `docs/MERENI.md` | — | — |
| Ondřejovy skutečné dokumenty (7 PDF, 13 stran) | ✔ přečteny, tabulky nalezeny, fotky narovnány, 5–10 s na stranu; **přesnost nezměřena** (pravda nepřepsána) | — | — |

Velikost: zip 186 MB, složka 384 MB (OpenCV 86 MB, ICU z tesserocr 33 MB, ONNX Runtime 37 MB, MuPDF 39 MB) – k zeštíhlení.

## Naměřeno (vymyšlené stránky, `docs/MERENI.md`)

Měření 1 → 3: znaky 91,6 → 97,5 %, **tichá chybovost 7,4 → 1,6 %** (cíl ≤ 0,1 % **zatím nesplněn**), označeno slov 6,9 %.
Nejlepší: tabulky bez linek a články (~0,4 % tichých chyb, znaky 99,2–99,7 %); čisté skeny dopisů a faktur 99,9–100 %.
Nejhorší: laboratorní výsledky (µ, rozsahy, šipky ↑↓, krátké buňky), kopie kopie, zvlněný list (láme mřížku tabulky).
Rychlost: 5–9 s na stranu v sandboxu (2 jádra), 3–4 s na serveru CI.

## Známé slabiny

- Oba motory se občas spletou stejně (velká/malá písmena v neproporcionálním písmu, × jako x, ztracené „↑“) – tichá chyba.
- Zvlněný list a hřbet knihy: jen sklon, žádné rovnání řádků.
- Kurzíva se nepozná; písma se nerozlišují (výstup Calibri/Segoe UI).
- Šipky ↑↓ a hvězdičky v laboratorních tabulkách se nečtou.
- Počet znaků z obrazu na vybledlém tisku přepočítává (~12 %); příznak drží jen „svědek“.
- Velikost sestavení 384 MB.

## Kde začít příště

1. **Co Ondřej uvidí na T460** (zip z Releases → `OCRboy.exe`, otevřít jeho dokumenty): jestli výstup vpravo odpovídá, co ho štve,
   jak dlouho čeká. Neptat se na čísla.
2. **Ondřejovy dokumenty jako měřítko** (jsou jen v `/home/claude/ocr-private/` této sešny; v nové sešně je musí poslat znovu):
   přepsat pravdu z obrazu (skill `ocr-skeny`, krok 6), změřit tichou chybovost na nich, z typických vad udělat nové druhy
   ve `tests/gen_cases.py` (výplatní páska s fixou zvýrazněnými poli, notářský zápis s pomlčkovými výplněmi „- - -“, sken z Adobe Scan
   s vlastní vrstvou).
3. Tiché chyby, které hlasování nevidí (TODO → první body), pak lab a kopie.
4. Zeštíhlit sestavení (opencv-headless bez videa, ICU z tesserocr, PIL avif, lxml jen kvůli python-docx).

Startovní prompt další sešny: „Navazujeme na OCR-boy (repo OndrejKaplan-DRM/OCR). Přečti CLAUDE.md a pokračuj podle docs/STAV.md
→ Kde začít příště. /sw-standardy /ocr-skeny“ + co Ondřej viděl na svém stroji.
