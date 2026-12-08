# Research (2026-12-08)

Co existuje, co z toho převzít a na co si lidé stěžují. Zdroje dole. Hodnocení spolehlivosti zdroje ★1–5.

## 1. Motory OCR, které jdou spustit offline na T460 bez GPU

| Motor | Princip | Čeština | Velikost | Licence | Verdikt |
|---|---|---|---|---|---|
| **Tesseract 5.5 LSTM** (`tessdata_best`, přes `tesserocr` 2.13) | vlastní rozvržení stránky + obousměrná LSTM po řádcích + slovník jazyka | ano, model `ces` se slovníkem | ces 10,9 MB; knihovna ve wheelu pro Windows (23 MB, Tesseract 5.5.4 přibalený) | Apache-2.0 | **motor A.** Dává znaky s polohou, jistotou **a alternativami** (`lstm_choice_mode`). PDF-boy ho už používá (přes MuPDF, sada _fast) |
| **PP-OCRv5 latin mobile** (PaddleOCR, ONNX) | detektor DB (segmentace pixelů) + rozpoznávač SVTR s CTC, bez slovníku | ano (32 latinkových jazyků vč. cs, sk, pl) | rec 8 MB, det mobile 4,8 MB | Apache-2.0, oficiální ONNX od PaddlePaddle na Hugging Face | **motor B.** Jiná architektura, jiná trénovací data, jiný detektor → chyby nezávislé na A. Vlastní dekódování CTC dá pravděpodobnost a polohu každého znaku |
| docTR / OnnxTR (parseq multilingual) | detektor + transformer s autoregresním dekodérem | „multilingual“ vocab, trénováno jen na syntetických datech | ~90 MB | Apache-2.0 | kandidát na **třetí hlas** až podle měření (E2+) |
| OCR z Windows (`Windows.Media.Ocr`) | Microsoft, uzavřený | jen s nainstalovaným jazykovým balíčkem | v systému | součást Windows | volitelný hlas na Ondřejově stroji; v CI česky neověřitelný (zkušenost PDF-boy) |
| EasyOCR, Surya, TrOCR, VLM (olmOCR, Qwen-VL…) | PyTorch / velké modely | různě | 0,5–10 GB | různé (Surya omezující) | **ne**: velikost, rychlost na i5-6200U, u VLM halucinace textu, který na stránce není |
| Apple Vision `RecognizeDocumentsRequest` | uzavřený, iOS/macOS 26 | — | — | — | jen inspirace (viz 3) |

Ověřeno v sandboxu 2026-12-08: řádek s „Příliš žluťoučký kůň úpěl ďábelské ódy, č. j. 0123/2026, cena 1 390,50 Kč“
(Liberation Serif) – Tesseract best bez chyby; PP-OCRv5 latin „žlutoučký“, „d'ábelské“ (ť, ď v patkovém písmu). **Chyby
jsou na jiných místech** – přesně to, co hlasování potřebuje. PP navíc vyžaduje těsný výřez řádku (s okrajem 30 px ztratil
polovinu znaků; s okrajem 0–3 px čte celý řádek) → výřezy dělat z poloh znaků.

## 2. Hlasování více motorů (neobjevovat kolo)

- Rice a kol. (1996): hlasování pěti komerčních motorů po zarovnání nejdelším společným podřetězcem snížilo chybovost znaků
  z 1,17–9,9 % na 0,85 %; obchodní dopisy z 90,1–98,8 % na 99,15 % přesnosti. ★4
- Al Azawi a kol. (2015): LSTM jako „volič“ nad dvěma zarovnanými motory – chybovost ~0,4 % proti ~2 % u klasického hlasování. ★4
- ABBYY FineReader hlasuje uvnitř mezi vlastními klasifikátory. ★3
- Ocromore (Tesseract + Ocropus + ABBYY): zarovnání řádek → slovo podle obdélníků, pak znaky; potřebuje polohy slov a jistotu znaků. ★3
- **Slabina všech:** stejná chyba ve všech motorech projde (korelované chyby – typicky ztracená diakritika na nízkém rozlišení).
  Proto vedle hlasování **nezávislé kontroly bez rozpoznávání** (počet znaků z obrazu, slovník, tvar čísel, součty).
- Praxe u čísel: zarovnat zprava a hlasovat po číslicích (bilance). ★3

## 3. Jak to dělají jinde

| Nástroj | Co převzít | Co ne |
|---|---|---|
| Apple Vision (iOS 26): dokument jako strom – odstavce, **tabulky s buňkami přes víc řádků/sloupců**, seznamy, čárové kódy | stejný stromový model výstupu (stránka → blok → řádek → slovo → znak; tabulka → buňka s rozsahem) | — |
| ABBYY FineReader: okno **Ověření** – skáče po slovech s nejistými znaky, nabízí varianty, „Přeskočit“, „Do slovníku“; uživatelé chválí „chytré označování nejistých znaků“ | režim **Ověřit** (Tab = další nejisté, Enter = potvrdit, varianty z obou motorů) | předplatné, složité UI |
| PowerToys Text Extractor / Text Grab (Windows OCR) | rychlé „vyber oblast → text“, zvětšení obrazu 1,5× | závislost na jazykovém balíčku Windows |
| img2table (MIT): tabulky s linkami morfologií (vodorovná a svislá jádra), tabulky bez linek z rozvržení textu; sloučené buňky; export XLSX po listech | algoritmus mřížky z linek a sloučených buněk – vlastní implementace podle téhož principu (knihovnu netáhnout: pandas, polars) | — |
| OCRmyPDF | vrstva textu pod obrazem, `--redo-ocr`, vyrovnání sklonu | — |
| PDF-boy 0.5 (náš) | fotka: najít list, narovnat perspektivu, matice umístění obrázku v PDF; semafor; kontrolní čtení jiným rozvržením (psm 11 odhalí 26 z 27 chybných čísel); vrstva od mobilní aplikace není pravda | jen jeden motor, sada _fast |
| skill `ocr-skeny` (náš) | tessdata_best +4 body; znaky zvětšit na ~32 px; psm 6 na formuláře; ces bez eng (eng bere háčky); kontaktní arch nejistých slov | — |

## 4. Na co si lidé stěžují (a co chválí)

Stížnosti (Adobe Community, WPS, Smallpdf, recenze rozšíření Chrome/Firefox, Capterra):
1. **Tabulky** se rozpadnou: textová pole místo tabulky, buňky jako obrázek, posunuté sloupce. Nejčastější stížnost.
2. **Tvrdé konce řádků** – každý řádek odstavce končí Enterem, text nejde upravovat ani přetéct.
3. Překrývající se text a textová pole s pevnou polohou (Word „přesný vzhled“) – nejde editovat.
4. Chybí podpisy, razítka, ručně psané poznámky.
5. Chybí mezery po vložení, nebo naopak mezery navíc; podivné odsazení a tabulátory.
6. **Tiché chyby** v číslech (0/O, 1/l/I, 5/S, desetinná čárka jako tečka) – „8 January 29O5“ projde bez povšimnutí.
7. Malé písmo a malé obrázky se nepřečtou (Copyfish); závislost na online API (soukromí).
8. Diakritika (háčky, čárky) se ztratí – u češtiny typické.

Chvála: přesnost na kvalitním skenu, **označení nejistých znaků**, jednoduché „vyber → zkopíruj“, offline zpracování, rychlost.

**Závěr:** lidi nevadí, že OCR udělá chybu; vadí jim, že **neví kde**, a že výstup nejde upravit (struktura je ztracená).
To jsou dva hlavní cíle tohoto nástroje: kalibrovaná nejistota a čistá struktura.

## 5. Knihovny pro výstup

- `python-docx` (MIT) – odstavce, skutečné tabulky Wordu se sloučenými buňkami, obrázky, tabulátory, styly. Pozor: XML 1.0
  zakazuje řídicí znaky 0x00–0x1F kromě TAB/LF/CR → filtr znaků před zápisem (příčina „Word našel nečitelný obsah“).
- `openpyxl` (MIT) – čísla jako čísla, text s nulou na začátku jako text, stejný filtr znaků; Excel neunese buňku nad 32 767 znaků.
- PyMuPDF 1.28.2 (AGPL) – čtení PDF, obrázky stran s maticí, prohledávatelné PDF (vrstva pod obrazem). 2.x táhne onnxruntime,
  pandas… (lekce PDF-boy) → připnout 1.28.2.

## Zdroje

- PP-OCRv5 vícejazyčné modely, latinka 84,7 % (vlastní sada PaddleOCR): https://paddlepaddle.github.io/PaddleOCR/main/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html ★4
- ONNX modely PaddlePaddle (Apache-2.0): https://huggingface.co/PaddlePaddle/latin_PP-OCRv5_mobile_rec_onnx, https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det_onnx ★5
- tesserocr wheel pro Windows s přibaleným Tesseractem: https://pypi.org/project/tesserocr/ (2.13.0, ověřeno stažením `win_amd64` 2026-12-08) ★5
- OnnxTR: https://github.com/felixdittrich92/OnnxTR ★4
- img2table: https://github.com/xavctn/img2table ★4
- Apple Vision RecognizeDocumentsRequest (WWDC25 „Read documents using the Vision framework“): https://developer.apple.com/videos/play/wwdc2025/272/ ★5
- ABBYY FineReader – ověření textu: https://help.abbyy.com/en-us/finereader/16/user_guide/checkingtext ★5
- PowerToys Text Extractor: https://learn.microsoft.com/windows/powertoys/text-extractor ★5; Text Grab: https://github.com/TheJoeFin/Text-Grab ★4
- Hlasování OCR: Reul a kol., „Improving OCR Accuracy on Early Printed Books using Deep Convolutional Networks“ (přehled Rice 1996, Al Azawi 2015) https://arxiv.org/pdf/1802.10033 ★4; https://arxiv.org/pdf/1711.09670 ★4; LV-ROVER https://arxiv.org/pdf/1707.07432 ★4; Ocromore https://zenodo.org/records/1493860 ★3; bilance a hlasování číslic https://arxiv.org/pdf/2204.00052 ★3
- Stížnosti PDF → Word: https://community.adobe.com/questions-27/text-converted-ocr-d-from-a-pdf-to-editable-word-doc-is-near-impossible-to-edit-617520 ★3, https://smallpdf.com/blog/common-issues-in-pdf-to-word-conversion-and-how-to-fix-them ★2, https://www.wps.com/office-quick-solution/pdf-troubleshooting/fix-adobe-acrobat-export-to-word-not-creating-editable-tables/ ★2
- Recenze Copyfish: https://addons.mozilla.org/en-GB/firefox/addon/copyfish-ocr-software/reviews/ ★2
- Tiché chyby v číslech: https://smartdev.com/de/beyond-ocr-how-to-eliminate-errors-in-document-processing/ ★2, https://planergy.com/blog/ocr-accuracy ★2
- Frekvenční seznamy ČNK (CC BY 4.0): https://wiki.korpus.cz/doku.php/en:manualy:lists ★5 (stažení ze sandboxu neověřeno; slovník lze vzít i z `ces.traineddata`)
