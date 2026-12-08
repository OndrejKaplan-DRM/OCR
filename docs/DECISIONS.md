# Rozhodnutí

Formát: D-číslo, datum, rozhodnutí, proč, alternativy. Průběh a slepé uličky: `.std/journal.jsonl` (výtah `.std/digest.md`).

- **D-001 (2026-12-08) Stack:** Python 3.12 + PySide6 6.12 + PyMuPDF 1.28.2 + OpenCV + tesserocr 2.13 + onnxruntime. Stejný základ jako
  PDF-boy a PicsViewer (PyInstaller onedir, CI na Windows). tesserocr má wheel `win_amd64` s přibaleným Tesseractem 5.5.4 a dává znaky
  s polohou, jistotou a alternativami. Alternativy: pytesseract (exe, jen TSV), MuPDF pdfocr (bez jistoty slov).
- **D-002 Dva nezávislé motory:** A = Tesseract 5.5 LSTM `tessdata_best` ces (slovník), B = PP-OCRv5 latin mobile (ONNX, CTC bez slovníku),
  detekce řádků PP-OCRv5 mobile det. Chyby leží jinde (ověřeno: A kazí °, ±, §, Ú; B kazí ď, ť, mezery). Třetí hlas (OnnxTR, OCR
  z Windows) až podle měření.
- **D-003 Cíl 99,9 % = tichá chybovost ≤ 0,1 %** (neoznačené chyby / všechny znaky), vedle automatické přesnosti a míry označení ≤ 5 %.
- **D-004 Jádro bez Qt, příkazová řádka s `--json` a verzí schématu**; okno pouští jádro jako proces (jako PDF-boy své OCR).
- **D-005 Modely mimo git** (`packaging/get_models.py`, otisky SHA-256); slovník češtiny vytažený z `ces.traineddata` je v repu
  (`src/ocrboy/data/ces_words.txt.gz`, 0,9 MB) – tesserocr nemá IsValidWord a nástroje na vytažení nejsou ve Windows.
- **D-006 Oba motory čtou týž výřez řádku z detektoru** (PP těsný, Tesseract s bílým okrajem 10 px): zarovnání je pak po znacích
  v jednom řádku, ne po stránce. Detektor najde i osamocené „0“ ve formulářích, které Tesseract psm 4/11 ztrácí.
- **D-007 Hlasování:** shoda = OK; neshoda = vážené důkazy (váhy po třídách znaků) + naučené dvojice neshod (≥ 12× a ≥ 97 % → rozhodnuto)
  + slovník (právě jedna varianta platná). Číslice se nikdy nerozhodují potichu. Znak, který viděl jen motor B, se nevkládá, ale soused
  se označí.
- **D-008 Razítko přes text:** barevný inkoust se z obrazu pro čtení vyjme (černý tisk pod ním zůstane), linky se hledají až potom
  a uvnitř razítka se nepočítají (oblouk razítka vypadal jako vodorovná linka).
- **D-009 Otočení o 90/180/270° jen po zkoušce čtením** (pás ~6 řádků oříznutý v mezerách, Tesseract psm 6, jistota × podíl slov
  ze slovníku): OSD se na vybledlé stránce spletlo o 180° s jistotou nad prahem.
- **D-010 Sklon ≥ 1° se rovná vždy, 0,15–1° jen když zkouška čtením nezhorší** (zadání: „pokud by to nevedlo k horšímu rozpoznání“).
  Zkouška na pásu řezaném přes řádky zamítla správné narovnání 6° (slepá ulička v deníku).
- **D-011 Počet znaků z obrazu označí řádek jen se „svědkem“:** když obrazu dá za pravdu aspoň jeden z motorů. Samotný odhad se na
  fotkách mýlí o 5–20 %, na zrnité kopii nesmyslně (pak se nekontroluje vůbec, −1).
- **D-012 Neproporcionální písmo a čísla:** mezeru za desetinnou čárkou mezi číslicemi, kterou vidí jen jeden motor, nevkládat;
  mezera mezi číslicemi (tisíce) jen při jasné mezeře v obraze, jinak číslice označit. Čárku mezi číslicemi, kterou vidí jen PP,
  vložit a označit.
- **D-013 Naučené dvojice neshod** (`data/pairs.json`, `tests/bench.py --kalibrace`): učí se na písmech DejaVu a Liberation Mono,
  měří na Liberation Sans a Serif. 247 dvojic, rozhoduje 17 (≥ 12× a ≥ 97 %), např. `*|°` → °, `+|±` → ±, `8|§` → §, `x|×` → ×.
- **D-014 Okno:** nahoře záložky (Domů, Ověřit, Export, Zobrazení, Nápověda) s jednou řadou tlačítek s popisky; vlevo úzký pruh
  ikon (Ke kontrole, Stránky, Struktura, Informace); uprostřed zdroj | výstup se společným posunem a zoomem, slovo pod myší zvýrazněné
  na obou stranách; plocha výstupu lehce šedá („pracovní kopie“, jak chtěl Ondřej u PDF-boy). Tab/Enter/F2 jako ABBYY Ověření.
