# OCR-boy (pracovní název)

Přenosný nástroj pro Windows na rozpoznání textu ve skenech, fotkách a PDF – **dva nezávislé motory, které se navzájem
kontrolují**, a kontroly, které písmena nečtou vůbec (počet znaků v obraze, slovník, tvar čísel, smysl tabulek).
Výstup je redukcionistický obraz stránky: odstavce, tabulky, razítka a podpisy jako obrázky, zarovnání, tučné a kurzíva –
k úpravě ve Wordu a Excelu. Co si nástroj není jistý, ukáže vedle zdroje.

- Zadání doslova: `docs/ZADANI.md` · plán: `docs/PLAN.md` · research: `docs/RESEARCH.md` · měření: `docs/MERENI.md`
- Stav a kde pokračovat: `docs/STAV.md` · rozhodnutí: `docs/DECISIONS.md`

## Jak to funguje (zkráceně)

1. Předúprava: fotka → najít list a narovnat perspektivu; otočení o 90/180/270°; vyrovnání světla; zvětšení písma na ~32 bodů;
   sklon se narovná, jen když zkouška čtení ukáže, že to nezhorší rozpoznání.
2. Barevná razítka a podpisy se oddělí (obrázky), linky tabulek se vyjmou z textu a použijí pro mřížku.
3. Detektor PP-OCRv5 najde řádky; každý řádek čtou **Tesseract 5.5** (LSTM se slovníkem) a **PP-OCRv5** (CTC bez slovníku).
4. Zarovnání po znacích a hlasování: shoda = jisté; neshoda = rozhodne silný důkaz (varianty druhého motoru, slovník,
   naučené dvojice), jinak **označeno**. Číslice se nikdy nerozhodují potichu.
5. Kontrola počtu znaků na řádku z obrazu; nepřečtený inkoust; rozvržení: odstavce, sloupce, tabulky s linkami i bez.

## Spuštění

- Windows: z [Releases](https://github.com/OndrejKaplan-DRM/OCR/releases/latest) stáhnout `OCRboy-win64.zip`, rozbalit kamkoli,
  spustit `OCRboy.exe` (nic se neinstaluje). Soubor otevřít (Ctrl+O) nebo přetáhnout do okna; Tab = další místo ke kontrole,
  Enter = potvrdit, F2 = opravit, Ctrl+W = Word, Ctrl+E = Excel.
- Příkazová řádka: `OCRboy-cli.exe prevod sken.pdf --docx --xlsx` (výstupy vedle originálu jako „sken (ocr).docx“).
- Ze zdrojů: `python spustit.py [soubor]`, `python spustit.py --cli prevod soubor --docx`.

## Vývoj

```text
pip install -r requirements.txt -r requirements-dev.txt
python packaging/get_models.py            # modely (Tesseract best, PP-OCRv5) do models/, ~50 MB, otisky SHA-256
python -m pytest tests -q
python tests/bench.py                     # měření → docs/MERENI.md
python -m ocrboy.cli prevod sken.pdf --docx --xlsx --json
python build.py                           # přenosná složka dist/OCRboy (PyInstaller); pro Windows ji staví CI
```

## Licence

AGPL-3.0-or-later (kvůli PyMuPDF). Modely: Apache-2.0 (Tesseract tessdata_best, PaddlePaddle PP-OCRv5) – `models/LICENCE.txt`.
Repo je veřejné: žádné skutečné dokumenty; zkušební stránky vyrábí `tests/gen_cases.py`.
