# Data přibalená k jádru

| Soubor | Co | Původ a licence |
|---|---|---|
| `ces_words.txt.gz` | 290 431 slov (slovník češtiny z Tesseractu, obsahuje i šum z webu: slova bez diakritiky, slovenská, anglická) | vytaženo z `ces.traineddata` (tessdata_best 4.1.0, Apache-2.0): `combine_tessdata -u` + `dawg2wordlist ces.lstm-unicharset ces.lstm-word-dawg` (2026-12-08) |

Slovník rozhoduje jen tam, kde se motory neshodnou a právě jedna varianta je platné slovo. Protože obsahuje i tvary bez háčků
(„ovsem“ vedle „ovšem“), u takových dvojic nerozhodne a znak zůstane nejistý – to je záměr.
