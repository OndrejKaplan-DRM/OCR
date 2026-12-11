# Smlouva OCR-boy → PDF-boy (verze 1)

Schváleno u PDF-boy 2026-12-11 00:06 („1a“: OCR-boy napojit hned v rychlém profilu). Kód: `src/ocrboy/core/contract.py`,
geometrie `src/ocrboy/core/geom.py`, testy `tests/test_contract.py`, `tests/test_geom.py`. Druhá strana: PDF-boy `docs/SYNC_OCR.md`.

## Volání

```text
OCRboy-cli prevod SOUBOR [--strany 1-3] --proces MODEL.json --profil rychly
```

- Průběh jde po řádcích JSON na stdout (`{"krok": …, "t": …, "strana": …}`), stejně jako pro okno OCR-boy; poslední je
  `{"krok": "hotovo"}` nebo `{"krok": "chyba", "zprava": …}` (návratový kód 1).
- `MODEL.json` vznikne atomicky (zápis do `.part`, pak přejmenování). Vedle něj `strana_N.png`, `strana_N.json`, `prubeh.jsonl`.
- Totéž dává `prevod SOUBOR --json` (soubor `SOUBOR (OCR).json`).

## Co je v MODEL.json

Kořen je model dokumentu OCR-boy (okno ho čte `model.from_dict`) a navíc:

| Klíč | Význam |
|---|---|
| `smlouva` | hlavní verze smlouvy, teď `1`. PDF-boy neznámou verzi odmítne hláškou, ne pádem. |
| `pdf` | model pro PDF-boy (níže) – **jen tohle PDF-boy čte** |

`pdf`:

| Klíč | Význam |
|---|---|
| `nastroj`, `verze`, `profil` | „OCR-boy“, verze balíčku, `plny` / `rychly` |
| `jednotky` | body stránky PDF (1/72 palce), počátek vlevo nahoře (jako PyMuPDF `Rect`) |
| `strany[]` | po stránkách (níže) |

`strany[]`:

| Klíč | Význam |
|---|---|
| `strana` | číslo strany od 1 |
| `rozmer` | `[šířka, výška]` stránky v bodech |
| `zdroj` | `ocr` (čteno z obrazu) nebo `vrstva` (digitální strana, text z textové vrstvy PDF, D-026) |
| `otoceni` | o kolik byla stránka otočená (0/90/180/270), když ji předúprava otočila |
| `semafor` | `zelena` / `zluta` / `cervena` – jak moc stránku kontrolovat |
| `radky[]` | `{box, velikost (bod písma), slova[], priznaky?}` v pořadí čtení |
| `radky[].slova[]` | `{text, box, stav, jistota, tucne?, proc?}` |
| `bloky[]` | `{druh: para/heading/rule/image, box, zarovnani, text}` |
| `tabulky[]` | `{box, radku, sloupcu, linky, bunky[{r, c, rs, cs, box, text}]}` |
| `znacky[]` | `{box, druh: stamp/signature}` – razítka a podpisy (text uvnitř se nečte) |
| `kontroly[]` | kontroly bez čtení písmen (součty, IČO, účet, IBAN, data): `{druh, ok, text, slova}` |
| `kroky[]` | co předúprava udělala (lidsky, pro okno a ladění) |

`stav` slova: `ok` (motory se shodly nebo rozhodl silný důkaz), `nejiste` (ukázat ke kontrole), `rukou` (rukopis ve
formuláři – nečitelný, do vrstvy ho PDF-boy může dát, ale ne jako jistý text; krok 2a), `opraveno` (opravil uživatel v okně).

`proc[]` (stopy „proč“): krátké české věty, co o slově rozhodlo – neshoda motorů („„2“: motory 2 / Z“), znak jen od
jednoho motoru, oprava kontrolou (čárka nad i podle četnosti slov, číslice místo písmene), výsledek součtu.

## Rámečky

Motory čtou upravenou stránku (narovnaná fotka, zvětšení, otočení o 90°, narovnání prohnutých řádků a sklonu). Každý
krok se zapíše do `prep.geom` a `geom.box_to_points` ho obrací: obal čtyř rohů rámečku → body stránky. U skenu (obrázek
vložený do PDF, i posunutý) je chyba pod 1 bod (test). U fotky listu je rámeček obalem zkoseného čtyřúhelníku, tedy
o něco větší.

## Změny smlouvy

- Přidat pole smí OCR-boy kdykoli (PDF-boy neznámá pole přeskočí).
- Přejmenovat, odebrat nebo změnit význam pole jen se zvednutím `smlouva` a záznamem sem a do PDF-boy `docs/SYNC_OCR.md`.
