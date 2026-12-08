# Změny

## 0.1.0 – rozpracováno (2026-12-08)

- Repo, zadání, research, plán (`docs/`).
- Generátor vymyšlených stránek se známou pravdou (6 druhů × 4 písma × 10 poškození) a měření (`tests/bench.py`).
- Jádro: načtení PDF a obrázků, předúprava (fotka, otočení, světlo, zvětšení, sklon se zkouškou čtení), barevná razítka a podpisy,
  linky, detekce řádků PP-OCRv5, dva motory (Tesseract 5.5 best, PP-OCRv5 latin), hlasování po znacích se slovníkem, kontrola počtu
  znaků na řádku, rozvržení (tabulky s linkami i bez, sloupce, odstavce).
