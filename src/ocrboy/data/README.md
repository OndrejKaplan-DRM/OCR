# Data přibalená k jádru

| Soubor | Co | Původ a licence |
|---|---|---|
| `ces_freq_i.txt.gz` | 300 211 českých slov s i/í a jejich četnost (zipf, 1 desetinné místo) pro čárku nad i v drobném písmu (`core/accents.py`, D-032) | wordfreq 3.1.1 (Robyn Speer a kol., kód Apache-2.0, data **CC BY-SA 4.0**; zdroje: Wikipedie, titulky, web, …), `python packaging/make_freq.py` (2026-12-10). Odvozená data se šíří pod CC BY-SA 4.0 s uvedením původu. |
| `ces_words.txt.gz` | 290 431 slov (slovník češtiny z Tesseractu, obsahuje i šum z webu: slova bez diakritiky, slovenská, anglická) | vytaženo z `ces.traineddata` (tessdata_best 4.1.0, Apache-2.0): `combine_tessdata -u` + `dawg2wordlist ces.lstm-unicharset ces.lstm-word-dawg` (2026-12-08) |

Slovník rozhoduje jen tam, kde se motory neshodnou a právě jedna varianta je platné slovo. Protože obsahuje i tvary bez háčků
(„ovsem“ vedle „ovšem“), u takových dvojic nerozhodne a znak zůstane nejistý – to je záměr.
